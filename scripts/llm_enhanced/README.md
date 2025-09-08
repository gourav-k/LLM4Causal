# LLM-Enhanced Causal Discovery Pipeline

This directory contains an enhanced version of the silk causal discovery pipeline that leverages Large Language Models (LLMs) and advanced NLP models for more sophisticated entity recognition and relationship extraction.

## Overview

The LLM-enhanced pipeline replaces the rule-based approach with three major improvements:
1. Advanced sentence parsing using spaCy's scientific model
2. Entity recognition using SciBERT
3. Relationship extraction using GPT models (via OpenAI API)

```mermaid
graph TD
    A[PDF Documents] --> B[Text Extraction]
    B --> C[Enhanced Sentence Parsing]
    C --> D[SciBERT Entity Recognition]
    D --> E[LLM Relation Extraction]
    E --> F[Causal Graph Construction]
```

## Components

### 1. Models (`models.py`)

Contains three main classes:

#### a. `EnhancedSentenceParser`
- Uses spaCy's `en_core_sci_lg` model
- Provides better sentence boundary detection for scientific text
- Handles complex scientific notation and abbreviations

```python
parser = EnhancedSentenceParser()
sentences = parser.parse_sentences(text)
```

#### b. `SciBERTEntityRecognizer`
- Implements entity recognition using SciBERT
- Maps entities to domain-specific categories:
  - material
  - structure
  - property
  - process
  - condition
- Handles overlapping and nested entities

```python
recognizer = SciBERTEntityRecognizer()
entities = recognizer.extract_entities(sentence)
```

#### c. `LLMRelationExtractor`
- Uses OpenAI's GPT models for relationship extraction
- Identifies causal relationships between entities
- Provides confidence scores and supporting evidence
- Relationship types:
  - increases
  - decreases
  - causes
  - correlates_with

```python
extractor = LLMRelationExtractor()
relations = extractor.extract_relations(sentence, entities)
```

### 2. Information Extraction (`extract_ie_llm.py`)

Orchestrates the entire extraction process:
1. Processes input sentences
2. Manages entity recognition
3. Coordinates relationship extraction
4. Generates standardized output

```python
extractor = EnhancedInformationExtractor(openai_api_key="your-key")
results = extractor.process_text(text, paper_id)
```

## Output Format

### Entities
```json
{
  "id": "entity_canonical_id",
  "label": "Original Entity Text",
  "type": "material|structure|property|process|condition",
  "aliases": []
}
```

### Relations
```json
{
  "subject": {"text": "Entity A", "type": "type_a"},
  "object": {"text": "Entity B", "type": "type_b"},
  "relation": "increases|decreases|causes|correlates_with",
  "polarity": 1|-1|0,
  "confidence": 0.0-1.0,
  "cue": "supporting text"
}
```

## Requirements

Listed in `requirements_llm.txt`:
- transformers>=4.30.0
- torch>=2.0.0
- spacy>=3.5.0
- en-core-sci-lg
- openai>=0.27.0
- scibert-scivocab-uncased

## Usage

1. **Environment Setup**:
```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt
pip install -r scripts/llm_enhanced/requirements_llm.txt

# Set OpenAI API key
export OPENAI_API_KEY='your-api-key-here'
```

2. **Run Pipeline**:
```bash
./run_llm_pipeline.sh
```

## Advantages Over Rule-Based Approach

1. **Better Entity Recognition**:
   - More flexible and adaptive
   - Handles variations in scientific terminology
   - Better at identifying novel entities

2. **Improved Relationship Extraction**:
   - Understands complex sentence structures
   - Captures implicit relationships
   - Higher recall of causal relationships

3. **Better Context Understanding**:
   - Considers broader sentence context
   - Better handling of scientific language
   - More nuanced relationship classification

## Limitations and Considerations

1. **Cost**:
   - OpenAI API usage incurs costs
   - Consider implementing caching for repeated queries

2. **Speed**:
   - Slower than rule-based approach
   - API rate limits may affect processing time

3. **API Dependency**:
   - Requires stable internet connection
   - Subject to API availability and rate limits

## Customization

1. **Entity Types**:
   - Modify `_map_entity_type()` in SciBERTEntityRecognizer
   - Add new entity categories as needed

2. **LLM Prompts**:
   - Adjust prompts in LLMRelationExtractor
   - Fine-tune relationship types and confidence thresholds

3. **Sentence Parsing**:
   - Configure spaCy model settings
   - Add domain-specific tokenization rules

## Best Practices

1. **API Usage**:
   - Implement rate limiting
   - Cache API responses
   - Handle API errors gracefully

2. **Performance Optimization**:
   - Batch process documents
   - Implement parallel processing for large datasets
   - Use appropriate chunk sizes for API calls

3. **Quality Control**:
   - Monitor confidence scores
   - Implement validation rules
   - Regular output sampling and verification

## Contributing

When adding features or making modifications:
1. Follow existing code structure
2. Add appropriate error handling
3. Update documentation
4. Add tests for new functionality

## Future Improvements

1. **Model Enhancements**:
   - Fine-tune SciBERT for materials science
   - Implement local LLM alternatives
   - Add support for more relationship types

2. **Pipeline Optimization**:
   - Add parallel processing
   - Implement smarter caching
   - Improve error recovery

3. **Output Enhancement**:
   - Add more metadata to relationships
   - Implement confidence score calibration
   - Add relationship visualization tools
