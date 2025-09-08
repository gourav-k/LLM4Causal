import re, argparse, os, json, unicodedata, itertools, hashlib
from utils import read_jsonl, write_jsonl
from schema import EvidenceEdge, Provenance

# =========================
# Normalization helpers
# =========================
# unifies weird hyphens (– — −), primes (′ ’ ‘), beta symbol, multiple spaces
HYPHENS = r"[\u2010\u2011\u2012\u2013\u2014\u2015\u2212-]"
PRIMES  = r"[′’‘`´]"
def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("β", "beta")
    s = re.sub(HYPHENS, "-", s)
    s = re.sub(PRIMES, "'", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def canon_id(label: str) -> str:
    return re.sub(r"\s+", " ", label.lower()).strip()

# =========================
# Vocabulary (expanded)
# =========================
MATERIAL = [
    r"silk fibroin", r"fibroin", r"silk protein", r"silk hydrogel", r"bombyx mori",
]
STRUCTURE = [
    r"beta-?sheet(?: content| fraction| percentage)?",
    r"crystallinit(?:y|ies)", r"crystalline (?:domain|fraction|content|size)",
    r"pore size", r"fibril alignment", r"secondary structure",
    r"beta-?turns?", r"amorphous fraction", r"nanocrystal(?: size)?",
]
PROPERTY = [
    r"(?:young'?s )?modulus", r"young'?s modulus",
    r"storage modulus(?:\s*\(g['’]\))?", r"loss modulus(?:\s*\(g['’']{0,1}''\))?",
    r"g['’]?", r"g['’]'", r"g\*", r"stiffness",
    r"toughness", r"fracture (?:energy|toughness)", r"swelling(?: ratio)?",
    r"degradation rate", r"elastic modulus", r"tensile strength",
]
PROCESS = [
    r"shear(?: rate)?", r"shearing", r"ultrasonication", r"sonication",
    r"anneal(?:ing)?", r"ethanol treatment", r"methanol treatment", r"alcohol treatment",
    r"freeze-?dry(?:ing)?", r"casting", r"dehydration", r"rehydration",
    r"aging", r"drying", r"water anneal(?:ing)?",
]
CONDITION = [
    r"temperature", r"pH", r"humidity", r"ionic strength",
    r"salt concentration", r"water content", r"concentration",
]

ALL_TERMS = (
    [(re.compile(rf"\b{pat}\b", re.I), "material")  for pat in MATERIAL]   +
    [(re.compile(rf"\b{pat}\b", re.I), "structure") for pat in STRUCTURE]  +
    [(re.compile(rf"\b{pat}\b", re.I), "property")  for pat in PROPERTY]   +
    [(re.compile(rf"\b{pat}\b", re.I), "process")   for pat in PROCESS]    +
    [(re.compile(rf"\b{pat}\b", re.I), "condition") for pat in CONDITION]
)

def find_mentions(text):
    hits = []
    for rx, typ in ALL_TERMS:
        for m in rx.finditer(text):
            hits.append({"span": m.span(), "text": m.group(0), "type": typ})
    hits.sort(key=lambda h: h["span"][0])
    return hits

# Expanded cues
CUES = [
    (re.compile(r"\b(increase(?:s|d)?|higher|elevat(?:e|ed)|enhanc(?:e|ed|es)|rise|augment(?:ed|s)?)\b", re.I), "increases", +1),
    (re.compile(r"\b(decrease(?:s|d)?|lower|reduc(?:e|ed|es)|diminish(?:ed|es)?|drop|declin(?:e|ed|es))\b", re.I), "decreases", -1),
    (re.compile(r"\b(leads? to|results? in|causes?|due to|drives?|gives rise to|yields)\b", re.I), "causes", 0),
    (re.compile(r"\b(correlat(?:e|ed|es) with|associated with|depend(?:s|ed)? on|var(?:ies|ied) with)\b", re.I), "correlates_with", 0),
]
WEAK_COMP = re.compile(r"\b(increase|decrease|higher|lower|with increasing|with decreasing|dependent on|depends on|associated with|correlat)", re.I)

def type_priority_for_subj(t):
    return {"process":0, "condition":1, "structure":2, "material":3, "property":4}.get(t, 9)

def type_priority_for_obj(t):
    return {"property":0, "structure":1, "material":2, "process":3, "condition":4}.get(t, 9)

def best_pair_near(text, mentions, cue_pos=None, max_char_gap=120):
    # If cue present: prefer closest LHS for subject and RHS for object.
    if cue_pos is not None:
        left  = [m for m in mentions if m["span"][1] <= cue_pos]
        right = [m for m in mentions if m["span"][0] >= cue_pos]
        left.sort(key=lambda m: (type_priority_for_subj(m["type"]), abs(m["span"][1]-cue_pos)))
        right.sort(key=lambda m: (type_priority_for_obj(m["type"]), abs(m["span"][0]-cue_pos)))
        if left and right and left[0]["text"].lower()!=right[0]["text"].lower():
            return left[0], right[0]

    # Otherwise choose any pair within a window
    best = None
    for a,b in itertools.permutations(mentions, 2):
        if a["text"].lower()==b["text"].lower(): 
            continue
        gap = max(0, b["span"][0] - a["span"][1])
        if gap <= max_char_gap:
            cand = (type_priority_for_subj(a["type"]), type_priority_for_obj(b["type"]), gap)
            if (best is None) or (cand < best[0]):
                best = (cand, a, b)
    if best:
        return best[1], best[2]
    return None, None

def classify_sentence(text_norm):
    mentions = find_mentions(text_norm)
    if len(mentions) < 2:
        return None

    # Strong cue rules
    for rx, rel, pol in CUES:
        for m in rx.finditer(text_norm):
            cue = m.group(0).lower()
            subj, obj = best_pair_near(text_norm, mentions, cue_pos=m.start(), max_char_gap=160)
            if subj and obj:
                conf = 0.75 if rel in ("increases","decreases","causes") else 0.65
                return {"relation": rel, "polarity": pol, "cue": cue, "subj": subj, "obj": obj, "confidence": conf}

    # Pattern: "as X increases, Y ..." / "with increasing X, Y ..."
    patt = re.compile(r"\b(as|with)\s+(increasing|decreasing)\s+([a-z0-9\-\s]+?),\s+([a-z0-9\-\s]+?)\b", re.I)
    m = patt.search(text_norm)
    if m:
        pol = +1 if m.group(2).lower().startswith("increas") else -1
        subj, obj = best_pair_near(text_norm, mentions, cue_pos=m.start(), max_char_gap=180)
        if subj and obj:
            return {"relation": "correlates_with", "polarity": pol, "cue": f"{m.group(1)} {m.group(2)}", "subj": subj, "obj": obj, "confidence": 0.55}

    # Weak heuristic: co-occurrence + comparative word anywhere
    if WEAK_COMP.search(text_norm):
        subj, obj = best_pair_near(text_norm, mentions, cue_pos=None, max_char_gap=140)
        if subj and obj:
            return {"relation": "correlates_with", "polarity": 0, "cue": "weak_comparative", "subj": subj, "obj": obj, "confidence": 0.45}

    # Final fallback: any close pair → correlates_with (very weak)
    subj, obj = best_pair_near(text_norm, mentions, cue_pos=None, max_char_gap=80)
    if subj and obj:
        return {"relation": "correlates_with", "polarity": 0, "cue": "cooccurrence_window", "subj": subj, "obj": obj, "confidence": 0.35}

    return None

# ============ main ============
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_sentences", default="outputs/sentences.jsonl")
    ap.add_argument("--out_entities", default="outputs/entities.jsonl")
    ap.add_argument("--out_edges", default="outputs/evidence_edges.jsonl")
    ap.add_argument("--debug_out", default="outputs/ie_debug_samples.jsonl")
    args = ap.parse_args()

    entities = {}
    edges = []
    debug_samples = []

    total=0; has_mentions=0; has_cues=0; made_edges=0
    for rec in read_jsonl(args.in_sentences):
        total += 1
        raw = rec["text"]
        s = norm_text(raw)
        res = classify_sentence(s)

        # for debugging, also compute mentions & cues quickly
        ments = find_mentions(s)
        if ments: has_mentions += 1
        cue_hit = any(rx.search(s) for rx,_,_ in CUES)
        if cue_hit: has_cues += 1

        if not res:
            # store a few negatives that had mentions or cues
            if (len(debug_samples) < 100) and (ments or cue_hit):
                debug_samples.append({
                    "paper_id": rec.get("paper_id"),
                    "sentence_idx": rec.get("sentence_idx"),
                    "text": s,
                    "mentions": ments,
                    "cue_match": cue_hit,
                    "reason": "no_edge_after_rules"
                })
            continue

        # register entities
        for ent in [res["subj"], res["obj"]]:
            cid = canon_id(ent["text"])
            if cid not in entities:
                entities[cid] = {"id": cid, "label": ent["text"], "type": ent["type"], "aliases": []}

        prov = Provenance(
            source=rec.get("paper_id",""),
            sentence_idx=rec.get("sentence_idx"),
            paper_title=None, year=None, url=None, section=None
        )
        ee = EvidenceEdge(
            subj=canon_id(res["subj"]["text"]),
            obj=canon_id(res["obj"]["text"]),
            relation=res["relation"],
            polarity=res["polarity"],
            confidence=res["confidence"],
            cue=res["cue"],
            qualifiers={},
            provenance=prov
        )
        edges.append(ee.model_dump()); made_edges += 1

        # log a few positives
        if len(debug_samples) < 100:
            debug_samples.append({
                "paper_id": rec.get("paper_id"),
                "sentence_idx": rec.get("sentence_idx"),
                "text": s,
                "mentions": ments,
                "edge": {
                    "subj": ee.subj if hasattr(ee,'subj') else ee["subj"],
                    "obj": ee.obj if hasattr(ee,'obj') else ee["obj"],
                    "relation": ee.relation if hasattr(ee,'relation') else ee["relation"],
                    "cue": ee.cue if hasattr(ee,'cue') else ee["cue"],
                    "confidence": ee.confidence if hasattr(ee,'confidence') else ee["confidence"],
                }
            })

    write_jsonl(args.out_entities, entities.values())
    write_jsonl(args.out_edges, edges)
    write_jsonl(args.debug_out, debug_samples)

    print(f"Sentences: {total} | with_mentions: {has_mentions} | with_cues: {has_cues} | edges: {made_edges}")
    print(f"Entities: {len(entities)}  Edges: {len(edges)} → {args.out_edges}")
    print(f"Debug sample dump → {args.debug_out} (first {len(debug_samples)} examples)")
