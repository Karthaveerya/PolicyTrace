import sys, json, time
from pathlib import Path
from urllib.request import urlopen
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"v3"))
from corpus import parse

def fetch(key):
    url = f"https://www.govinfo.gov/content/pkg/CRPT-{key}/html/CRPT-{key}.htm"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as f:
                return parse(dict(key=key,url=url), f.read())
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)

if __name__ == "__main__":
    for n in range(200, 230):
        try:
            r = fetch(f"118srpt{n}")
            print("SOURCE",r["key"],r["sha256"]," ".join(r["text"].split())[:1350],flush=True)
        except Exception as e:
            print("SKIP",n,str(e))
