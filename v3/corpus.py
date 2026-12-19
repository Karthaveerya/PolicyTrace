"""Build a paragraph index from official parliamentary HTML."""
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


def clean(text):
    return " ".join(text.split())


def parse(source, raw):
    soup = BeautifulSoup(raw, "html.parser", from_encoding="utf-8")
    for item in soup.select("sup, script, style, nav, footer"):
        item.decompose()
    headings = {}
    seen = set()
    for node in soup.select("h1,h2,h3,h4,h5,h6,p"):
        text = clean(node.get_text())
        if node.name != "p":
            if re.match(r"^(formal minutes|witnesses|published written evidence|list of reports)", text, re.I):
                break
            depth = int(node.name[-1])
            headings = {k: v for k, v in headings.items() if k < depth}
            headings[depth] = text
            continue
        if len(text) < 60 or text in seen:
            continue
        seen.add(text)
        # Preserve a complete paragraph even when ranking smaller windows.
        idx = hashlib.sha256(text.encode()).hexdigest()[:12]
        yield dict(source, id=source["key"] + "-" + idx, section=list(headings.values()),
                   text=text, anchor=node.get("id", ""))


def pages(source, raw):
    import io
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    for n, page in enumerate(reader.pages, 1):
        text = clean(page.extract_text())
        if text:
            yield dict(source, id=f"{source['key']}-p{n}", section=[f"PDF page {n}"],
                       text=text, anchor=f"page={n}")


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    errors = []
    for src in json.loads(Path("sources.json").read_text()):
        target = folder / (src["key"] + ".pdf")
        try:
            if not target.exists():
                with urlopen(Request(src["pdf"]), timeout=40) as response:
                    raw = response.read()
                if not raw.startswith(b"%PDF"):
                    raise ValueError("Unexpected PDF format")
                target.write_bytes(raw)
            raw = target.read_bytes()
            parsed = list(pages(src, raw))
            print(src["key"], len(parsed), hashlib.sha256(raw).hexdigest(), flush=True)
            if len(parsed) < 20:
                raise ValueError("Too few pages")
            rows.extend(parsed)
        except (OSError, ValueError) as exc:
            errors.append((src["key"], str(exc)))
    if errors:
        raise ValueError(errors)
    (folder / "corpus.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    return rows


if __name__ == "__main__":
    build(Path("out"))
