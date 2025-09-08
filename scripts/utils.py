import re, os, json

def write_jsonl(path, records):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

def read_jsonl(path):
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

SENT_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z(])')

def simple_sentence_split(text: str):
    parts = [p.strip() for p in SENT_SPLIT.split(text) if p.strip()]
    return parts
