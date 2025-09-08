"""
Configuration for LLM models
"""

# Available model configurations
MODEL_CONFIGS = {
    "openai-gpt": {
        "type": "openai",
        "kwargs": {
            "model_name": "gpt-3.5-turbo"
        }
    },
    "llama-2": {
        "type": "llama",
        "kwargs": {
            "model_path": "meta-llama/Llama-2-7b-chat-hf"
        }
    },
    "dolly": {
        "type": "dolly",
        "kwargs": {
            "model_path": "databricks/dolly-v2-7b"
        }
    },
    "flan-t5": {
        "type": "flan-t5",
        "kwargs": {
            "model_path": "google/flan-t5-large"
        }
    }
}
