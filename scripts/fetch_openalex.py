import requests, argparse, time
from tqdm import tqdm
from utils import write_jsonl

BASE = "https://api.openalex.org/works"

def fetch_openalex(query: str, max_results: int = 200, per_page: int = 25, mailto: str = None):
    params = {"search": query, "per_page": per_page, "sort": "relevance_score:desc"}
    if mailto: params["mailto"] = mailto
    results, page = [], 1
    with tqdm(total=max_results, desc="OpenAlex") as pbar:
        while len(results) < max_results:
            params["page"] = page
            r = requests.get(BASE, params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            works = data.get("results", [])
            if not works: break
            for w in works:
                results.append({
                    "id": w.get("id"),
                    "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
                    "title": w.get("title"),
                    "year": w.get("publication_year"),
                    "host_venue": w.get("host_venue", {}),
                    "authorships": w.get("authorships", []),
                    "abstract": w.get("abstract_inverted_index"),
                    "primary_location": w.get("primary_location", {}),
                    "open_access": w.get("open_access", {}),
                    "cited_by_count": w.get("cited_by_count"),
                    "relevance_score": w.get("relevance_score")
                })
                pbar.update(1)
                if len(results) >= max_results: break
            page += 1; time.sleep(0.5)
    return results

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", required=True)
    ap.add_argument("--max_results", type=int, default=150)
    ap.add_argument("--per_page", type=int, default=25)
    ap.add_argument("--mailto", default=None)
    ap.add_argument("--out", default="data/metadata/openalex_silk.jsonl")
    args = ap.parse_args()
    records = fetch_openalex(args.query, args.max_results, args.per_page, args.mailto)
    write_jsonl(args.out, records)
    print(f"Wrote {len(records)} records to {args.out}")
