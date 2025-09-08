import os, argparse, time, re
from urllib.parse import urljoin, urlparse
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup  # in requirements via beautifulsoup4
from utils import read_jsonl

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/18.6 Safari/605.1.15")

def make_session(from_email: str | None):
    s = requests.Session()
    retries = Retry(
        total=5, backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "HEAD"]
    )
    s.mount("http://", HTTPAdapter(max_retries=retries))
    s.mount("https://", HTTPAdapter(max_retries=retries))
    headers = {"User-Agent": UA}
    if from_email:
        headers["From"] = from_email
    s.headers.update(headers)
    return s

def safe_name(s: str):
    return "".join(c if c.isalnum() or c in ('-', '_') else "_" for c in s)[:120]

def is_pdf_response(resp):
    ct = (resp.headers.get("Content-Type") or "").lower()
    disp = (resp.headers.get("Content-Disposition") or "").lower()
    return ("application/pdf" in ct) or ("filename=" in disp and ".pdf" in disp)

def guess_pdf_from_html(html, base_url):
    soup = BeautifulSoup(html, "lxml")
    # direct <a href="...pdf">
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if ".pdf" in href.lower():
            return urljoin(base_url, href)
    # <meta property="og:pdf" ...> or similar
    for m in soup.find_all("meta"):
        for k in ["content", "value"]:
            v = m.get(k)
            if v and v.lower().endswith(".pdf"):
                return urljoin(base_url, v)
    return None

def normalize_pmc(url):
    # Turn PMC landing into PDF link when obvious
    # Examples: https://www.ncbi.nlm.nih.gov/pmc/articles/PMCxxxx/  -> add 'pdf' if not present
    if "ncbi.nlm.nih.gov/pmc/articles/" in url and not url.rstrip("/").endswith("/pdf"):
        return url.rstrip("/") + "/pdf"
    return url

def try_download(session, url, timeout=45):
    url = normalize_pmc(url)
    r = session.get(url, allow_redirects=True, timeout=timeout, stream=True)
    if is_pdf_response(r):
        return r, url
    # HTML fallback: look for a link to a PDF
    if "text/html" in (r.headers.get("Content-Type") or "").lower():
        html = r.text
        pdf_link = guess_pdf_from_html(html, r.url)
        if pdf_link:
            r2 = session.get(pdf_link, allow_redirects=True, timeout=timeout, stream=True)
            if is_pdf_response(r2):
                return r2, pdf_link
    return None, r.url

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/metadata/openalex_silk_oa.jsonl")
    ap.add_argument("--out_dir", default="data/corpus")
    ap.add_argument("--max_pdfs", type=int, default=50)
    ap.add_argument("--from_email", default=None, help="used in HTTP From: header")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    session = make_session(args.from_email)
    n = 0

    for rec in read_jsonl(args.inp):
        if n >= args.max_pdfs:
            break

        title = rec.get("title") or rec.get("id") or "paper"
        candidates = (rec.get("download_candidates") or [])
        # also consider legacy fields for backward compatibility
        if not candidates:
            oa = rec.get("oa_info") or {}
            for c in oa.get("candidates", []):
                candidates.append(c)
            pl = rec.get("primary_location") or {}
            if pl.get("pdf_url"):
                candidates.append({"url": pl["pdf_url"], "kind": "pdf", "note": "openalex_primary"})
            if pl.get("landing_page_url"):
                candidates.append({"url": pl["landing_page_url"], "kind": "landing", "note": "openalex_primary"})

        # de-dup and prioritize likely PDFs first
        seen = set()
        prioritized = []
        for c in candidates:
            u = (c.get("url") or "").strip()
            if not u or u in seen: 
                continue
            seen.add(u)
            # heuristic priority: pdf > pmc > arxiv > landing/doi
            host = urlparse(u).netloc.lower()
            prio = 100
            if u.lower().endswith(".pdf"): prio = 0
            if "ncbi.nlm.nih.gov" in host or "pmc.ncbi.nlm.nih.gov" in host: prio = min(prio, 1)
            if "arxiv.org" in host: prio = min(prio, 2)
            if "doi.org" in host: prio = min(prio, 5)
            prioritized.append((prio, u, c.get("kind",""), c.get("note","")))
        prioritized.sort(key=lambda x: x[0])

        success = False
        for _, u, kind, note in prioritized:
            try:
                resp, final_url = try_download(session, u)
                if resp:
                    fn = safe_name(title) + ".pdf"
                    fp = os.path.join(args.out_dir, fn)
                    with open(fp, "wb") as f:
                        for chunk in resp.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                    print(f"Saved {fp}  (from: {final_url})")
                    n += 1
                    success = True
                    time.sleep(0.2)
                    break
                else:
                    print(f"not pdf: {u} -> {final_url}")
            except requests.exceptions.RequestException as e:
                print("skip", repr(e))
                continue

        if not success:
            print(f"no_pdf_for: {title}")

    print(f"Downloaded {n} PDFs → {args.out_dir}")
