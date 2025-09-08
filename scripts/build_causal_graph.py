import argparse, networkx as nx, pandas as pd
from utils import read_jsonl

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_entities", default="outputs/entities.jsonl")
    ap.add_argument("--in_edges", default="outputs/evidence_edges.jsonl")
    ap.add_argument("--out_graphml", default="outputs/causal_graph.graphml")
    ap.add_argument("--out_edges_csv", default="outputs/edge_list.csv")
    args = ap.parse_args()

    G = nx.DiGraph()

    for e in read_jsonl(args.in_entities):
        G.add_node(e["id"], label=e["label"], type=e["type"])

    rows = []
    for ee in read_jsonl(args.in_edges):
        s = ee["subj"]; o = ee["obj"]
        rel = ee["relation"]; conf = ee.get("confidence", 0.5)
        pol = ee.get("polarity", 0); cue = ee.get("cue", "")
        G.add_edge(s, o, relation=rel, confidence=conf, polarity=pol, cue=cue)
        rows.append({"source": s, "target": o, "relation": rel, "confidence": conf, "polarity": pol, "cue": cue})

    nx.write_graphml(G, args.out_graphml)
    pd.DataFrame(rows).to_csv(args.out_edges_csv, index=False)
    print(f"Graph: |V|={G.number_of_nodes()}  |E|={G.number_of_edges()} → {args.out_graphml}")
