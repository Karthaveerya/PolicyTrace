"""Export a blind question sheet or a filterable local audit from a v3 run."""
import argparse
import csv
from html import escape
import json
from pathlib import Path


def questions(folder):
    cases = json.loads((folder / "questions.json").read_text())
    with (folder / "review.csv").open("x", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["question", "source_key_or_none", "answer", "supporting_phrase", "notes"])
        for case in cases:
            writer.writerow([case["question"], "", "", "", ""])


def html(folder):
    decisions = json.loads((folder / "decisions.json").read_text())
    windows = {w["id"]: w for w in json.loads((folder / "windows.json").read_text())}
    page = """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>PolicyTrace | Answer audit</title>
<style>
body{font:16px/1.55 system-ui;max-width:940px;margin:auto;padding:4%;color:#162939;background:#f6f7f4}
h1{letter-spacing:-.04em;margin:6px 0}h2{font-size:17px;color:#185e5b}
details{padding:16px;background:white;border:1px solid #d7ded8;margin:10px 0;border-radius:8px}
summary{cursor:pointer;font-weight:600}small{font-weight:650;color:#18645c}
input,select{padding:10px;max-width:90%;margin:4px;font:inherit}blockquote{margin:12px 0;padding:12px;border-left:3px solid #bd833b;background:#fcf8ed}
</style><small>POLICYTRACE / CONGRESSIONAL REPORTS</small><h1>Answer audit</h1>
<p>Inspect the first retrieved passage, the raw model output and the final decision. A matching span may still be irrelevant.</p>
<input type=search id=query aria-label="Search" placeholder="Search questions or evidence">
<select id=method aria-label="Method"><option>hybrid</option><option>body</option></select>
<select id=outcome aria-label="Decision"><option>all</option><option>answer</option><option>abstain</option><option>review</option><option>metric miss</option></select>
<p id=count></p>"""
    for item in decisions:
        if not item.get("decision"):
            continue
        q = item["case"]
        w = windows[item["top5"][0]]
        decision = item["decision"]
        status = decision["status"]
        error = status == "answer" and not item["metrics"].get("verified_correct")
        label = "metric miss" if error else status
        gold = ", ".join(q["answers"]) or "unsupported"
        page += f"""<details data-mode="{escape(item['mode'])}" data-status="{escape(status)}" data-label="{escape(label)}">
<summary><small>{escape(label.upper())}</small> &nbsp; {escape(q['question'])}</summary>
<p>Reference &nbsp; {escape(gold)} · {escape(q['source'] or 'no report')}</p>
<p>FLAN-T5 &nbsp; {escape(item['result']['raw'])}<br>Reader spans &nbsp;
{escape(' / '.join(x or '—' for x in decision['spans']))}</p>
<p>{escape(decision.get('reason',''))}</p>
<h2>{escape(w['committee'])}</h2><p>{escape(w['title'])} · {escape(w['id'])}</p>
<blockquote>{escape(w['text'])}</blockquote>"""
        for alt in decision.get("alternatives", [])[1:]:
            page += f"<h2>{escape(alt['committee'])}</h2><blockquote>{escape(alt['quote'])}</blockquote>"
        page += "</details>"
    page += """<script>
const field=id=>document.getElementById(id);
function filter(){
 let n=0;
 for (const d of document.querySelectorAll('details')){
 const choice=field('outcome').value;
 d.hidden=d.dataset.mode!==field('method').value ||
 !['all',d.dataset.status,d.dataset.label].includes(choice) ||
 !d.textContent.toLowerCase().includes(field('query').value.toLowerCase());
 if(!d.hidden)n++;
 }
 field('count').textContent=n+' questions';
}
document.addEventListener('input',filter);filter();
</script></html>"""
    (folder / "audit.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--blind", action="store_true")
    args = parser.parse_args()
    (questions if args.blind else html)(args.directory)
