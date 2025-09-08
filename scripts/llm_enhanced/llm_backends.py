"""
Abstract interface and implementations for different LLM backends.
This allows easy switching between different LLM models.
"""

from abc import ABC, abstractmethod
from typing import List, Dict
import json

class BaseLLMBackend(ABC):
    @abstractmethod
    def extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        """Extract relationships from text using the LLM model."""
        pass

class OpenAIBackend(BaseLLMBackend):
    def __init__(self, model_name="gpt-3.5-turbo"):
        import openai
        self.model_name = model_name
        
    def extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        import openai
        prompt = self._create_prompt(text, entities)
        
        response = openai.ChatCompletion.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": "You are a materials science expert analyzing causal relationships in scientific text."},
                {"role": "user", "content": prompt}
            ]
        )
        return self._parse_response(response.choices[0].message.content)

class LlamaBackend(BaseLLMBackend):
    def __init__(self, model_path: str = "meta-llama/Llama-2-7b-chat-hf"):
        from transformers import AutoTokenizer, AutoModelForCausalLM
        import torch
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
        ).to(self.device)
        
    def extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        prompt = self._create_prompt(text, entities)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        outputs = self.model.generate(
            inputs["input_ids"],
            max_length=1024,
            temperature=0.7,
            do_sample=True,
            top_p=0.9
        )
        
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return self._parse_response(response)

class DollyBackend(BaseLLMBackend):
    def __init__(self, model_path: str = "databricks/dolly-v2-7b"):
        from transformers import AutoTokenizer, AutoModelForCausalLM
        import torch
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
        ).to(self.device)
        
    def extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        prompt = self._create_prompt(text, entities)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        outputs = self.model.generate(
            inputs["input_ids"],
            max_length=1024,
            temperature=0.7,
            do_sample=True
        )
        
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return self._parse_response(response)

class FlanT5Backend(BaseLLMBackend):
    def __init__(self, model_path: str = "google/flan-t5-large"):
        from transformers import T5Tokenizer, T5ForConditionalGeneration
        import torch
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = T5Tokenizer.from_pretrained(model_path)
        self.model = T5ForConditionalGeneration.from_pretrained(
            model_path
        ).to(self.device)
        
    def extract_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        prompt = self._create_prompt(text, entities)
        inputs = self.tokenizer(prompt, return_tensors="pt", max_length=512).to(self.device)
        
        outputs = self.model.generate(
            inputs["input_ids"],
            max_length=200,
            temperature=0.7,
            do_sample=True
        )
        
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return self._parse_response(response)

class LLMFactory:
    @staticmethod
    def create_backend(backend_type: str, **kwargs) -> BaseLLMBackend:
        backends = {
            "openai": OpenAIBackend,
            "llama": LlamaBackend,
            "dolly": DollyBackend,
            "flan-t5": FlanT5Backend
        }
        
        if backend_type not in backends:
            raise ValueError(f"Unknown backend type: {backend_type}")
        
        return backends[backend_type](**kwargs)

    @staticmethod
    def _create_prompt(text: str, entities: List[Dict]) -> str:
        return f"""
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
        {{
          "relations": [
            {{
              "subject": {{"text": "...", "type": "..."}},
              "object": {{"text": "...", "type": "..."}},
              "relation": "...",
              "polarity": number,
              "confidence": number,
              "cue": "..."
            }}
          ]
        }}
        """

    @staticmethod
    def _parse_response(response: str) -> List[Dict]:
        try:
            data = json.loads(response)
            relations = data.get("relations", [])
            
            # Validate relations
            valid_relations = []
            for rel in relations:
                if all(k in rel for k in ["subject", "object", "relation", "polarity", "confidence", "cue"]):
                    valid_relations.append(rel)
            
            return valid_relations
        except json.JSONDecodeError:
            print("Failed to parse LLM response as JSON")
            return []
