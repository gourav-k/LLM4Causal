python scripts/extract_ie.py \
  --in_sentences outputs/sentences.jsonl \
  --out_entities outputs/entities.jsonl \
  --out_edges outputs/evidence_edges.jsonl

python scripts/build_causal_graph.py \
  --in_entities outputs/entities.jsonl \
  --in_edges outputs/evidence_edges.jsonl \
  --out_graphml outputs/causal_graph.graphml \
  --out_edges_csv outputs/edge_list.csv
