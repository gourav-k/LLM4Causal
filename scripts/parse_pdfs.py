import os, argparse
from pathlib import Path
from utils import write_jsonl, simple_sentence_split

try:
    import fitz
except Exception:
    fitz = None

def extract_text_pymupdf(path):
    doc = fitz.open(path)
    text = []
    for page in doc:
        text.append(page.get_text())
    return "\n".join(text)

def extract_text_fallback(path):
    try:
        with open(path, "rb") as f:
            data = f.read().decode("utf-8", errors="ignore")
        return data
    except Exception:
        return ""

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf_dir", default="data/corpus")
    ap.add_argument("--out_sentences", default="outputs/sentences.jsonl")
    ap.add_argument("--min_len", type=int, default=20)
    ap.add_argument("--max_len", type=int, default=600)
    args = ap.parse_args()

    records = []
    for pdf in Path(args.pdf_dir).glob("*.pdf"):
        text = ""
        if fitz is not None:
            try:
                text = extract_text_pymupdf(pdf)
            except Exception:
                text = extract_text_fallback(pdf)
        else:
            text = extract_text_fallback(pdf)

        sentences = [s for s in simple_sentence_split(text) if args.min_len <= len(s) <= args.max_len]
        for i, s in enumerate(sentences):
            records.append({"paper_id": pdf.stem, "text": s, "sentence_idx": i, "metadata": {}})
    write_jsonl(args.out_sentences, records)
    print(f"Wrote {len(records)} sentences → {args.out_sentences}")
