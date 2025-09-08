import os
import argparse
from pathlib import Path
from typing import List, Dict
import json
from utils import write_jsonl, read_jsonl
from schema import EvidenceEdge, Provenance
from llm_enhanced.models import SciBERTEntityRecognizer, EnhancedSentenceParser
from llm_enhanced.llm_backends import LLMFactory
from llm_enhanced.model_config import MODEL_CONFIGS

class EnhancedInformationExtractor:
    def __init__(self, model: str = "flan-t5", openai_api_key: str = None):
        if openai_api_key:
            os.environ["OPENAI_API_KEY"] = openai_api_key
            
        # Initialize models
        self.ner_model = SciBERTEntityRecognizer()
        self.sentence_parser = EnhancedSentenceParser()
        
        # Set up LLM backend
        if model not in MODEL_CONFIGS:
            raise ValueError(f"Unknown model: {model}. Available models: {list(MODEL_CONFIGS.keys())}")
            
        config = MODEL_CONFIGS[model]
        self.relation_extractor = LLMFactory.create_backend(
            config["type"],
            **config["kwargs"]
        )
        
    def process_text(self, text: str, paper_id: str = None) -> Dict:
        # Parse sentences using spaCy
        sentences = self.sentence_parser.parse_sentences(text)
        
        entities = {}
        edges = []
        
        for sentence_idx, sentence in enumerate(sentences):
            # Extract entities using SciBERT
            sentence_entities = self.ner_model.extract_entities(sentence)
            
            # Update global entities dictionary
            for ent in sentence_entities:
                ent_id = self._canonicalize_id(ent["text"])
                if ent_id not in entities:
                    entities[ent_id] = {
                        "id": ent_id,
                        "label": ent["text"],
                        "type": ent["type"],
                        "aliases": []
                    }
            
            # Extract relations using LLM if we have multiple entities
            if len(sentence_entities) >= 2:
                relations = self.relation_extractor.extract_relations(sentence, sentence_entities)
                
                # Convert relations to edges
                for rel in relations:
                    prov = Provenance(
                        source=paper_id or "",
                        sentence_idx=sentence_idx,
                        paper_title=None,
                        year=None,
                        url=None,
                        section=None
                    )
                    
                    edge = EvidenceEdge(
                        subj=self._canonicalize_id(rel["subject"]["text"]),
                        obj=self._canonicalize_id(rel["object"]["text"]),
                        relation=rel["relation"],
                        polarity=rel["polarity"],
                        confidence=rel["confidence"],
                        cue=rel["cue"],
                        qualifiers={},
                        provenance=prov
                    )
                    
                    edges.append(edge.model_dump())
        
        return {
            "entities": list(entities.values()),
            "edges": edges
        }
    
    def _canonicalize_id(self, text: str) -> str:
        """Create a canonical ID from text"""
        return text.lower().strip()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in_sentences", default="outputs/sentences.jsonl")
    parser.add_argument("--out_entities", default="outputs/entities.jsonl")
    parser.add_argument("--out_edges", default="outputs/evidence_edges.jsonl")
    parser.add_argument("--model", default="flan-t5", choices=list(MODEL_CONFIGS.keys()),
                      help="LLM model to use for relation extraction")
    parser.add_argument("--openai_api_key", help="OpenAI API key (required for GPT models)")
    args = parser.parse_args()
    
    extractor = EnhancedInformationExtractor(
        model=args.model,
        openai_api_key=args.openai_api_key
    )
    
    all_entities = {}
    all_edges = []
    
    # Process each sentence from the input file
    for rec in read_jsonl(args.in_sentences):
        result = extractor.process_text(rec["text"], rec.get("paper_id"))
        
        # Update entities
        for entity in result["entities"]:
            ent_id = entity["id"]
            if ent_id not in all_entities:
                all_entities[ent_id] = entity
        
        # Add edges
        all_edges.extend(result["edges"])
    
    # Write outputs
    write_jsonl(args.out_entities, all_entities.values())
    write_jsonl(args.out_edges, all_edges)
    
    print(f"Processed entities: {len(all_entities)}")
    print(f"Processed edges: {len(all_edges)}")
    print(f"Outputs written to {args.out_entities} and {args.out_edges}")

if __name__ == "__main__":
    main()
