"""Build a review sheet from questions or a searchable report from a saved run."""
import argparse
import csv
from html import escape
import json
from pathlib import Path


METHODS = {
    "hybrid": "Hybrid search",
    "naive": "MiniLM on passage text",
    "dense": "MiniLM with metadata",
    "body": "BM25 on passage text",
    "heading": "BM25 with metadata",
}


def questions(folder):
    cases = json.loads((folder / "questions.json").read_text())
    with (folder / "review.csv").open("x", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["question", "source_key_or_none", "answer", "supporting_phrase", "notes"])
        for case in cases:
            writer.writerow([case["question"], "", "", "", ""])


def method_options(decisions):
    # Older runs only generated answers for a subset of the retrieval methods.
    present = {item["mode"] for item in decisions if item.get("decision")}
    ordered = [key for key in METHODS if key in present]
    ordered.extend(sorted(present.difference(METHODS)))
    return "\n".join(
        f'<option value="{escape(key)}">{escape(METHODS.get(key, key))}</option>'
        for key in ordered
    )


def entry(item, windows):
    question = item["case"]
    decision = item["decision"]
    passage = windows[item["top5"][0]]
    status = decision["status"]
    missed = status == "answer" and not item["metrics"].get("verified_correct")
    label = "metric miss" if missed else status
    reference = ", ".join(question["answers"]) or "unsupported"
    spans = " / ".join(span or "—" for span in decision["spans"])
    parts = [f"""
<details data-mode="{escape(item['mode'])}" data-status="{escape(status)}" data-label="{escape(label)}">
  <summary><small>{escape(label.upper())}</small> &nbsp; {escape(question['question'])}</summary>
  <p>Reference &nbsp; {escape(reference)} · {escape(question['source'] or 'no report')}</p>
  <p>FLAN-T5 &nbsp; {escape(item['result']['raw'])}<br>Reader spans &nbsp; {escape(spans)}</p>
  <p>{escape(decision.get('reason', ''))}</p>
  <h2>{escape(passage['committee'])}</h2>
  <p>{escape(passage['title'])} · {escape(passage['id'])}</p>
  <blockquote>{escape(passage['text'])}</blockquote>"""]
    for other in decision.get("alternatives", [])[1:]:
        parts.append(f"<h2>{escape(other['committee'])}</h2><blockquote>{escape(other['quote'])}</blockquote>")
    parts.append("</details>")
    return "\n".join(parts)


def html(folder):
    decisions = json.loads((folder / "decisions.json").read_text())
    windows = {w["id"]: w for w in json.loads((folder / "windows.json").read_text())}
    entries = (entry(item, windows) for item in decisions if item.get("decision"))
    page = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PolicyTrace | Answer review</title>
<style>
body {font:16px/1.55 system-ui; max-width:940px; margin:auto; padding:4%; color:#162939; background:#f6f7f4}
h1 {letter-spacing:-.04em; margin:6px 0}
h2 {font-size:17px; color:#185e5b}
details {padding:16px; background:white; border:1px solid #d7ded8; margin:10px 0; border-radius:8px}
summary {cursor:pointer; font-weight:600}
small {font-weight:650; color:#18645c}
form {display:flex; gap:12px; flex-wrap:wrap}
input, select {display:block; padding:10px; max-width:100%; box-sizing:border-box; font:inherit}
blockquote {margin:12px 0; padding:12px; border-left:3px solid #bd833b; background:#fcf8ed}
</style>
<small>POLICYTRACE</small>
<h1>Which passage led to this answer?</h1>
<p>Open a question to compare the two readers with the first passage.
A metric miss means the answer failed the reference or passage check. A difference in wording can be enough.</p>
<form onsubmit="return false">
  <label>Search<input type="search" id="query" placeholder="Question or passage"></label>
  <label>Search method<select id="method">
""" + method_options(decisions) + """
  </select></label>
  <label>Decision<select id="outcome">
    <option value="all">All decisions</option>
    <option value="answer">Answered</option>
    <option value="abstain">Abstained</option>
    <option value="review">Flagged for review</option>
    <option value="metric miss">Metric miss</option>
  </select></label>
</form>
<p id="count" aria-live="polite"></p>
""" + "\n".join(entries) + """
<script>
const field = id => document.getElementById(id)
const items = document.querySelectorAll('details')

function filter() {
    const method = field('method').value
    const choice = field('outcome').value
    const query = field('query').value.trim().toLowerCase()
    let count = 0
    for (const item of items) {
        const {mode, status, label} = item.dataset
        item.hidden = mode !== method || !['all', status, label].includes(choice)
            || !item.textContent.toLowerCase().includes(query)
        if (!item.hidden) count++
    }
    field('count').textContent = count === 1 ? '1 question' : count + ' questions'
}

document.addEventListener('input', filter)
filter()
</script>
</html>
"""
    (folder / "audit.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--blind", action="store_true")
    args = parser.parse_args()
    (questions if args.blind else html)(args.directory)
