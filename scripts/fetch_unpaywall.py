import requests, argparse, time, sys
from utils import read_jsonl, write_jsonl

API = "https://api.unpaywall.org/v2/"

def resolve_unpaywall(doi: str, email: str):
    if not doi:
        return None
    try:
        r = requests.get(API + doi, params={"email": email}, timeout=30)
        if r.status_code != 200:
            return None
        data = r.json()
        best = data.get("best_oa_location") or {}
        oa_locations = data.get("oa_locations") or []
        # Collect candidate URLs (pdf and landing)
        candidates = []
        def add(url, kind, note=""):
            if url and url not in [c["url"] for c in candidates]:
                candidates.append({"url": url, "kind": kind, "note": note})
        # Best
        add(best.get("url_for_pdf"), "pdf", "best_oa_pdf")
        add(best.get("url"), "landing", "best_oa_landing")
        # All locations
        for loc in oa_locations:
            add(loc.get("url_for_pdf"), "pdf", "oa_pdf")
            add(loc.get("url"), "landing", "oa_landing")
        return {"candidates": candidates, "raw": data}
    except Exception as e:
        print("Unpaywall error:", e, file=sys.stderr)
        return None

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/metadata/openalex_silk.jsonl")
    ap.add_argument("--email", required=True)
    ap.add_argument("--out", default="data/metadata/openalex_silk_oa.jsonl")
    args = ap.parse_args()

    enriched = []
    for rec in read_jsonl(args.inp):
        doi = rec.get("doi")
        rec["oa_info"] = resolve_unpaywall(doi, args.email)
        # also surface OpenAlex candidates if present
        candidates = []
        pl = rec.get("primary_location") or {}
        if pl.get("pdf_url"): candidates.append({"url": pl["pdf_url"], "kind": "pdf", "note": "openalex_primary"})
        if pl.get("landing_page_url"): candidates.append({"url": pl["landing_page_url"], "kind": "landing", "note": "openalex_primary"})
        for loc in (rec.get("locations") or []):
            if loc.get("pdf_url"): candidates.append({"url": loc["pdf_url"], "kind": "pdf", "note": "openalex_locations"})
            if loc.get("landing_page_url"): candidates.append({"url": loc["landing_page_url"], "kind": "landing", "note": "openalex_locations"})
        # merge
        seen = set()
        rec["download_candidates"] = []
        for c in (rec.get("oa_info", {}) or {}).get("candidates", []) + candidates:
            u = c.get("url")
            if u and u not in seen:
                rec["download_candidates"].append(c)
                seen.add(u)
        enriched.append(rec)
        time.sleep(0.2)

    write_jsonl(args.out, enriched)
    print(f"Enriched {len(enriched)} records → {args.out}")
