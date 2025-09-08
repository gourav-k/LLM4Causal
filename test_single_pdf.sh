#!/bin/bash

# Exit on error
set -e

# Check if PDF file is provided
if [ $# -ne 1 ]; then
    echo "Usage: $0 <path-to-pdf>"
    echo "Example: $0 data/corpus/3D_bioprinted_silk_fibroin_hydrogels_for_tissue_engineering.pdf"
    exit 1
fi

PDF_PATH="$1"
PDF_NAME=$(basename "$PDF_PATH" .pdf)
TEST_DIR="test_output/${PDF_NAME}"

# Check if PDF exists
if [ ! -f "$PDF_PATH" ]; then
    echo "Error: PDF file not found at $PDF_PATH"
    exit 1
fi

# Check for OpenAI API key
if [ -z "$OPENAI_API_KEY" ]; then
    echo "Error: OPENAI_API_KEY environment variable is not set"
    echo "Please set it with: export OPENAI_API_KEY='your-api-key'"
    exit 1
fi

# Create test directory structure
mkdir -p "${TEST_DIR}/corpus"
mkdir -p "${TEST_DIR}/outputs"

# Copy PDF to test directory
cp "$PDF_PATH" "${TEST_DIR}/corpus/"

echo "Running pipeline on single PDF: $PDF_NAME"

# Process single PDF
echo "1. Parsing PDF and extracting sentences..."
python scripts/parse_pdfs.py \
    --pdf_dir "${TEST_DIR}/corpus" \
    --out_sentences "${TEST_DIR}/outputs/sentences.jsonl"

# Run LLM-enhanced information extraction
echo "2. Extracting entities and relationships..."
python scripts/llm_enhanced/extract_ie_llm.py \
    --in_sentences "${TEST_DIR}/outputs/sentences.jsonl" \
    --out_entities "${TEST_DIR}/outputs/entities.jsonl" \
    --out_edges "${TEST_DIR}/outputs/evidence_edges.jsonl" \
    --openai_api_key "$OPENAI_API_KEY"

# Build causal graph
echo "3. Building causal graph..."
python scripts/build_causal_graph.py \
    --in_entities "${TEST_DIR}/outputs/entities.jsonl" \
    --in_edges "${TEST_DIR}/outputs/evidence_edges.jsonl" \
    --out_graph "${TEST_DIR}/outputs/causal_graph.graphml" \
    --out_edges "${TEST_DIR}/outputs/edge_list.csv"

echo "Pipeline completed successfully!"
echo "Output files are in: $TEST_DIR/outputs/"
echo ""
echo "Generated files:"
echo "- Sentences: ${TEST_DIR}/outputs/sentences.jsonl"
echo "- Entities: ${TEST_DIR}/outputs/entities.jsonl"
echo "- Evidence Edges: ${TEST_DIR}/outputs/evidence_edges.jsonl"
echo "- Causal Graph: ${TEST_DIR}/outputs/causal_graph.graphml"
echo "- Edge List: ${TEST_DIR}/outputs/edge_list.csv"
