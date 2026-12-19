"""Parse GPO text editions and preserve character offsets."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen


class Report(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.active = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)


def parse(source, raw):
    parser = Report()
    parser.feed(raw.decode("utf-8", errors="replace"))
    text = "".join(parser.parts)
    if len(text) < 5000:
        raise ValueError("Unexpected GPO layout " + source["key"])
    return dict(source, id=source["key"], text=text, sha256=hashlib.sha256(raw).hexdigest())


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for src in json.loads(Path("sources.json").read_text()):
        path = folder / (src["key"] + ".htm")
        if not path.exists():
            with urlopen(src["url"], timeout=45) as response:
                raw = response.read()
            parse(src, raw)
            path.write_bytes(raw)
        row = parse(src, path.read_bytes())
        print(row["key"], len(row["text"]), row["sha256"], flush=True)
        rows.append(row)
    (folder / "corpus.json").write_text(json.dumps(rows, indent=2))
    return rows


if __name__ == "__main__":
    build(Path("out"))
