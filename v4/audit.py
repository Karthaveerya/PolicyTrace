"""Run from v4 with PYTHONPATH=../v3. No parameter search."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from corpus import build
from evidence import chunks, validate
from run import evaluate
from comparison import report

out = Path("out")
sources = json.loads(Path("sources.json").read_text())
cases = json.loads(Path("questions.json").read_text())
committees = {r["key"]: r["committee"] for r in sources}
if len(committees) != 20 or Counter(c["source"] for c in cases) != Counter({**dict.fromkeys(committees,4),None:20}):
    raise ValueError("Expected four positives per report and twenty negatives")
reports = build(out)
for src, doc in zip(sources, reports, strict=True):
    if src["digest"] != doc["sha256"]:
        raise ValueError("Report changed: " + src["key"])
rows = list(chunks(reports))
validate(cases, rows)
digest = hashlib.sha256(Path("questions.json").read_bytes()).hexdigest()
print("LOCK", digest, len(rows), flush=True)
if "--validate" in sys.argv:
    sys.exit()
from search import rank, generate, read_spans
questions = [c["question"] for c in cases]
rankings = rank(rows, questions)
pair = {m: rankings[m] for m in ("naive","hybrid")}
outputs = generate(rows, questions, pair)
spans = read_spans(rows, questions, pair)
stats, decisions = evaluate(rows, cases, pair, outputs, spans, committees)
table = report(stats)
print(table)
(out / "comparison.md").write_text(table)
stats["question_sha256"] = digest
for name, data in [("summary", stats), ("decisions", decisions), ("windows", rows)]:
    (out / (name + ".json")).write_text(json.dumps(data, indent=2))
