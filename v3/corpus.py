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


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for src in json.loads(Path("sources.json").read_text()):
        target = folder / (src["key"] + ".html")
        if not target.exists():
            for attempt in range(3):
                try:
                    with urlopen(Request(src["url"], headers={"User-Agent": "PolicyTrace/3.0"}), timeout=30) as response:
                        raw = response.read()
                    if len(list(parse(src, raw))) < 25:
                        raise ValueError("Unexpected report layout")
                    target.write_bytes(raw)
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(3)
        raw = target.read_bytes()
        parsed = list(parse(src, raw))
        print(src["key"], len(parsed), hashlib.sha256(raw).hexdigest(), flush=True)
        if len(parsed) < 25:
            raise ValueError("Too few paragraphs")
        rows.extend(parsed)
    (folder / "corpus.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    return rows


if __name__ == "__main__":
    build(Path("out"))
