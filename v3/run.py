import argparse
from collections import Counter
import json
import hashlib
from pathlib import Path

from corpus import build
from evidence import chunks, normalize, relevant, validate


def score(case, hits, result):
    counts = Counter()
    gold = case["source"]
    first = hits[0]
    if gold:
        counts["answerable"] += 1
        counts["first_support"] += relevant(first, case)
        counts["top5_support"] += any(relevant(r, case) for r in hits)
        counts["wrong_report_first"] += first["key"] != gold
    else:
        counts["unsupported"] += 1
    if result is None:
        return counts
    citation = result["citation"]
    if not gold:
        counts["correct_abstain"] += citation is None
        return counts
    correct = normalize(result["raw"]) in {normalize(a) for a in case["answers"]}
    counts["raw_exact"] += correct
    counts["answered"] += citation is not None
    counts["supported_exact"] += bool(correct and citation and relevant(first, case))
    return counts


def evaluate(rows, cases, rankings, outputs, committees):
    audit = []
    summary = {}
    for mode, lists in rankings.items():
        totals = Counter()
        for case, ids in zip(cases, lists, strict=True):
            hits = [rows[i] for i in ids[:5]]
            result = outputs.get((case["question"], ids[0])) if mode in ("body", "hybrid") else None
            flags = score(case, hits, result)
            if case["source"]:
                wrong = hits[0]["committee"] != committees[case["source"]]
                flags["wrong_committee_first"] = int(wrong)
                if result:
                    flags["wrong_committee_cited"] = int(wrong and result["citation"] is not None)
            totals.update(flags)
            audit.append(dict(mode=mode, case=case, top5=[r["id"] for r in hits],
                              result=result, metrics=dict(flags)))
        summary[mode] = dict(totals)
        print("METRIC", mode, json.dumps(summary[mode]), flush=True)
    return summary, audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ask")
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    folder = Path("out")
    reports = build(folder)
    if {r["key"]: r["sha256"] for r in reports} != json.loads(Path("hashes.json").read_text()):
        raise ValueError("GPO source changed. Review labels before refreshing hashes.")
    rows = list(chunks(reports))
    print("Windows", len(rows), flush=True)
    cases = json.loads(Path("questions.json").read_text())
    if not args.ask:
        validate(cases, rows)
    if args.validate:
        return
    from search import rank, generate
    questions = [args.ask] if args.ask else [c["question"] for c in cases]
    rankings = rank(rows, questions)
    outputs = generate(rows, questions, rankings)
    if args.ask:
        answer = outputs[args.ask, rankings["hybrid"][0][0]]["citation"]
        print(json.dumps(answer or {"answer": "Insufficient evidence."}, indent=2))
        return
    stats, audit = evaluate(rows, cases, rankings, outputs, {r["key"]: r["committee"] for r in reports})
    stats["question_sha256"] = hashlib.sha256(Path("questions.json").read_bytes()).hexdigest()
    for name, data in [("summary", stats), ("decisions", audit), ("windows", rows)]:
        (folder / (name + ".json")).write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
