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
    for n in [202,208,210,211,212,214,215,216,217,218,219,220,221,222,223,224,225,226,228,229]:
        try:
            r = fetch(f"118srpt{n}")
            import re
            s = " ".join(r["text"].split())
            m = re.search(r"(?i)was introduced|introduced (?:S\\.|by)|introduced on|introduced the|introduced in",s)
            print("DETAIL",n,s[m.start()-100:m.start()+250] if m else s[1600:1950],flush=True)
        except Exception as e:
            print("SKIP",n,str(e))
