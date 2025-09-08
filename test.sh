# How many sentences did we extract?
python - <<'PY'
import json, itertools
n=0
for line in open("outputs/sentences.jsonl","r",encoding="utf-8"):
    if line.strip(): n+=1
print("sentences:", n)
PY

# How many sentences mention any silk/structure/property/process words?
python - <<'PY'
import re, json
KEYWORDS = r"(silk|fibroin|beta|β|crystall|modulus|toughness|fracture|shear|pH|ethanol|methanol|alignment)"
c=0
for line in open("outputs/sentences.jsonl","r",encoding="utf-8"):
    s = json.loads(line)["text"]
    if re.search(KEYWORDS, s, re.I):
        c+=1
print("keyword_hits:", c)
PY
