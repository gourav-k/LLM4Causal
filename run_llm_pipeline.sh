#!/bin/bash

# Exit on error
set -e

# Check for OpenAI API key
if [ -z "$OPENAI_API_KEY" ]; then
    echo "Error: OPENAI_API_KEY environment variable is not set"
    echo "Please set it with: export OPENAI_API_KEY='your-api-key'"
    exit 1
fi

# Install additional requirements
pip install -r scripts/llm_enhanced/requirements_llm.txt

# Run the original PDF parsing to get sentences
python scripts/parse_pdfs.py

# Run the LLM-enhanced information extraction
python scripts/llm_enhanced/extract_ie_llm.py --openai_api_key "$OPENAI_API_KEY"

# Build the causal graph using the extracted information
python scripts/build_causal_graph.py

echo "LLM-enhanced pipeline completed successfully!"
