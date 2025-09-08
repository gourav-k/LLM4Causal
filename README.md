# Silk Causal Discovery — MVP (Full Scaffold)

This repo is a **minimal, runnable scaffold** to start building a causal-discovery product for **silk fibroin hydrogels**.

## What you can do right away
1. **Fetch literature metadata** from OpenAlex.
2. **(Optionally) Resolve open-access links** via Unpaywall and **download PDFs** where allowed.
3. **Parse PDFs** (fallback: text extraction) and **split into sentences**.
4. **Extract entities & candidate causal relations** using rules + spaCy/SciSpaCy (optional but recommended).
5. **Build an evidence graph** and a simple **causal graph** (text-derived priors).

> Internet access is required for fetching metadata and PDFs (run locally). This scaffold avoids heavy infra (GROBID, Camelot) but includes hooks to add them later.

## Quickstart

### 0) Environment (Python ≥3.10)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Optional extras for PDF tables etc.
# pip install -r optional-requirements.txt
```

### 1) Configure
Copy the example config and edit:
```bash
cp configs/config.example.yaml configs/config.yaml
# put your email for Unpaywall; set query strings; adjust limits
```

### 2) Run end-to-end (metadata → PDFs → IE → graphs)
```bash
python scripts/run_pipeline.py --config configs/config.yaml
```

### 3) Outputs
- `data/metadata/openalex_silk.jsonl` — metadata records.
- `data/corpus/` — downloaded PDFs (when OA).
- `outputs/sentences.jsonl` — per-paper sentence chunks.
- `outputs/entities.jsonl` — extracted entities.
- `outputs/evidence_edges.jsonl` — (subject, relation, object, cue, polarity, conf, provenance).
- `outputs/causal_graph.graphml` — graph to open in Gephi/Cytoscape.
- `outputs/edge_list.csv` — edge list (for Neo4j import or NetworkX).

## Notes
- This is an MVP: **quality improves** when you add domain-specific rules, proper table parsing, and GROBID section-aware parsing.
- spaCy + SciSpaCy models are optional; if not installed the pipeline will fall back to rule-based extraction.
- For proper OA retrieval, set `unpaywall_email` in `configs/config.yaml`.
