import argparse
from collections import Counter
import json
import hashlib
from pathlib import Path

from corpus import build
from evidence import chunks, normalize, relevant, validate, verify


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


def evaluate(rows, cases, rankings, outputs, spans, committees):
    audit = []
    summary = {}
    for mode, lists in rankings.items():
        totals = Counter()
        for case, ids in zip(cases, lists, strict=True):
            hits = [rows[i] for i in ids[:5]]
            result = outputs[case["question"], ids[0]] if outputs else None
            flags = score(case, hits, result)
            if case["source"]:
                wrong = hits[0]["committee"] != committees[case["source"]]
                flags["wrong_committee_first"] = int(wrong)
                if result:
                    flags["wrong_committee_cited"] = int(wrong and result["citation"] is not None)
            decision = None
            if result:
                candidates = [spans[case["question"], i] for i in ids[:3]]
                decision = verify(result, candidates)
                decision["spans"] = [c and c["answer"] for c in candidates]
                answered = decision["status"] == "answer"
                flags["review"] = int(decision["status"] == "review")
                if case["source"]:
                    flags["verified_answered"] = int(answered)
                    flags["verified_correct"] = int(answered and flags["supported_exact"])
                    flags["verified_wrong_committee"] = int(answered and wrong)
                else:
                    flags["verified_abstain"] = int(decision["status"] == "abstain")
                    flags["unsupported_answer"] = int(answered)
            totals.update(flags)
            audit.append(dict(mode=mode, case=case, top5=[r["id"] for r in hits],
                              result=result, decision=decision, metrics=dict(flags)))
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
    from search import rank, generate, read_spans
    questions = [args.ask] if args.ask else [c["question"] for c in cases]
    rankings = rank(rows, questions)
    if args.ask:
        rankings = {"hybrid": rankings["hybrid"]}
    outputs = generate(rows, questions, rankings)
    spans = read_spans(rows, questions, rankings)
    if args.ask:
        ids = rankings["hybrid"][0][:3]
        answer = verify(outputs[args.ask, ids[0]], [spans[args.ask, i] for i in ids])
        if answer["status"] == "abstain":
            answer["answer"] = "Insufficient evidence."
        print(json.dumps(answer, indent=2))
        return
    stats, audit = evaluate(rows, cases, rankings, outputs, spans, {r["key"]: r["committee"] for r in reports})
    from comparison import report
    table = report(stats)
    print(table, flush=True)
    (folder / "comparison.md").write_text(table)
    stats["question_sha256"] = hashlib.sha256(Path("questions.json").read_bytes()).hexdigest()
    for name, data in [("summary", stats), ("decisions", audit), ("windows", rows)]:
        (folder / (name + ".json")).write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
