import argparse, yaml, subprocess, sys

def run(cmd):
    print(">>", " ".join(cmd))
    out = subprocess.run(cmd, check=False)
    if out.returncode != 0:
        print("Command failed (non-fatal in MVP):", " ".join(cmd))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    with open(args.config, "r") as f:
        cfg = yaml.safe_load(f)

    q = cfg["openalex"]["query"]
    maxr = str(cfg["openalex"]["max_results"])
    per = str(cfg["openalex"]["per_page"])
    mailto = cfg["openalex"].get("mailto") or ""
    run([sys.executable, "scripts/fetch_openalex.py", "--query", q, "--max_results", maxr, "--per_page", per, "--mailto", mailto, "--out", "data/metadata/openalex_silk.jsonl"])

    if cfg["unpaywall"].get("use_unpaywall", True):
        email = cfg["unpaywall"]["email"]
        run([sys.executable, "scripts/fetch_unpaywall.py", "--in", "data/metadata/openalex_silk.jsonl", "--email", email, "--out", "data/metadata/openalex_silk_oa.jsonl"])
        inp = "data/metadata/openalex_silk_oa.jsonl"
    else:
        inp = "data/metadata/openalex_silk.jsonl"

    out_dir = cfg["pdf"]["download_dir"]
    max_pdfs = str(cfg["pdf"]["max_pdfs"])
    run([sys.executable, "scripts/download_pdfs.py", "--in", inp, "--out_dir", out_dir, "--max_pdfs", max_pdfs])

    min_len = str(cfg["parse"]["sentence_min_len"])
    max_len = str(cfg["parse"]["sentence_max_len"])
    run([sys.executable, "scripts/parse_pdfs.py", "--pdf_dir", out_dir, "--out_sentences", "outputs/sentences.jsonl", "--min_len", min_len, "--max_len", max_len])

    run([sys.executable, "scripts/extract_ie.py", "--in_sentences", "outputs/sentences.jsonl", "--out_entities", "outputs/entities.jsonl", "--out_edges", "outputs/evidence_edges.jsonl"])

    gml = cfg["graph"]["output_graphml"]
    csv = cfg["graph"]["output_edges_csv"]
    run([sys.executable, "scripts/build_causal_graph.py", "--in_entities", "outputs/entities.jsonl", "--in_edges", "outputs/evidence_edges.jsonl", "--out_graphml", gml, "--out_edges_csv", csv])

    print("\nDone. Explore the graph with Gephi/Cytoscape, or load the CSV in Python for further causal analysis.")
