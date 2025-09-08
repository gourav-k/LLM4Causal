from transformers import AutoTokenizer, AutoModelForTokenClassification
import torch
import spacy
import openai
from typing import List, Dict
import json
from .silk_entity_mapping import SilkEntityMapper

class SciBERTEntityRecognizer:
    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained("allenai/scibert_scivocab_uncased")
        self.model = AutoModelForTokenClassification.from_pretrained("allenai/scibert_scivocab_uncased")
        self.entity_mapper = SilkEntityMapper()

    def _map_entity_type(self, label: str) -> str:
        return self.entity_mapper.map_entity_type(label)

    def extract_entities(self, text: str) -> List[Dict]:
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        outputs = self.model(**inputs)
        predictions = torch.argmax(outputs.logits, dim=2)
        
        tokens = self.tokenizer.convert_ids_to_tokens(inputs["input_ids"][0])
        token_predictions = [self.model.config.id2label[t.item()] for t in predictions[0]]
        
        entities = []
        current_entity = []
        current_label = None
        
        for token, label in zip(tokens, token_predictions):
            if label.startswith("B-"):
                if current_entity:
                    entities.append({"text": "".join(current_entity), "type": self._map_entity_type(current_label)})
                current_entity = [token]
                current_label = label[2:]
            elif label.startswith("I-") and current_entity:
                current_entity.append(token)
            else:
                if current_entity:
                    entities.append({"text": "".join(current_entity), "type": self._map_entity_type(current_label)})
                current_entity = []
                current_label = None
                
        return entities
    
    def _map_entity_type(self, label: str) -> str:
        """Map SciBERT entity types to our domain-specific types"""
        # This mapping should be customized based on your SciBERT fine-tuning
        mapping = {
            "MATERIAL": "material",
            "METHOD": "process",
            "PROPERTY": "property",
            "CONDITION": "condition",
            "STRUCTURE": "structure"
        }
        return mapping.get(label, "other")

class LLMRelationExtractor:
    def __init__(self, model_name="gpt-3.5-turbo"):
        self.model_name = model_name
        
    def extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        prompt = f"""
        Analyze the following scientific text and identified entities to extract causal relationships in materials science.
        
        Text: {text}
        
        Identified entities: {json.dumps(entities, indent=2)}
        
        For each relationship between entities, determine:
        1. Subject entity (must be from the identified entities)
        2. Object entity (must be from the identified entities)
        3. Relationship type (one of: increases, decreases, causes, correlates_with)
        4. Polarity (1 for positive, -1 for negative, 0 for neutral/unknown)
        5. Confidence score (0-1)
        6. Supporting text (exact phrase showing the relationship)

        Respond in JSON format like:
        {
          "relations": [
            {
              "subject": {"text": "...", "type": "..."},
              "object": {"text": "...", "type": "..."},
              "relation": "...",
              "polarity": number,
              "confidence": number,
              "cue": "..."
            }
          ]
        }
        """
        
        try:
            response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a materials science expert analyzing causal relationships in scientific text."},
                    {"role": "user", "content": prompt}
                ]
            )
            
            relations = self._parse_llm_response(response.choices[0].message.content)
            return relations
        except Exception as e:
            print(f"Error in LLM relation extraction: {e}")
            return []
    
    def _parse_llm_response(self, response_text: str) -> List[Dict]:
        try:
            data = json.loads(response_text)
            relations = data.get("relations", [])
            
            # Validate and clean relations
            valid_relations = []
            for rel in relations:
                if self._validate_relation(rel):
                    valid_relations.append(rel)
            
            return valid_relations
        except json.JSONDecodeError:
            print("Failed to parse LLM response as JSON")
            return []
    
    def _validate_relation(self, relation: Dict) -> bool:
        required_fields = ["subject", "object", "relation", "polarity", "confidence", "cue"]
        return all(field in relation for field in required_fields)

class EnhancedSentenceParser:
    def __init__(self):
        try:
            self.nlp = spacy.load("en_core_sci_lg")
        except OSError:
            print("Downloading scientific spaCy model...")
            spacy.cli.download("en_core_sci_lg")
            self.nlp = spacy.load("en_core_sci_lg")
    
    def parse_sentences(self, text: str) -> List[str]:
        doc = self.nlp(text)
        return [sent.text.strip() for sent in doc.sents]
