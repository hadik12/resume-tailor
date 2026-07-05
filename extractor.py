from pathlib import Path


def extract_resume(path: str) -> str:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"resume file not found: {path}")
    suffix = p.suffix.lower()
    if suffix in (".md", ".txt"):
        return p.read_text(encoding="utf-8")
    if suffix == ".pdf":
        import pdfplumber

        with pdfplumber.open(p) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        text = "\n\n".join(pages).strip()
        if not text:
            raise ValueError(f"no extractable text in {path} (is it a scanned image?)")
        return text
    raise ValueError(f"unsupported resume format: {suffix} (use .pdf, .md, or .txt)")


def load_job(source: str) -> str:
    if source.startswith(("http://", "https://")):
        import requests
        from bs4 import BeautifulSoup

        resp = requests.get(source, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        return soup.get_text("\n", strip=True)
    p = Path(source)
    if p.is_file():
        return p.read_text(encoding="utf-8")
    return source
