"""Local policy QA with traceable, extractive answers."""
import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

STOP = set("a an the which who what where how did does do is in for of on and to was were by committee recommend recommended recommends propose proposed report".split())


def tokens(text):
    return [t for t in re.findall(r"\w+", text.casefold()) if t not in STOP]


def passages(folder):
    """Preserve heading ancestry and exact line ranges for Markdown paragraphs."""
    for path in sorted(Path(folder).glob("*.md")):
        lines = path.read_text(encoding="utf8").splitlines()
        headings, buf = {}, []
        for n, line in enumerate(lines + [""], 1):
            heading = re.match(r"^(#{1,6})\s+(.+)", line)
            if not line.strip() or heading:
                if buf:
                    if 1 not in headings:
                        raise ValueError(f"Missing top-level committee heading in {path}")
                    yield {"id": f"{path.name}:L{n-len(buf)}-L{n-1}",
                           "committee": headings[1], "section": list(headings.values()),
                           "quote": "\n".join(buf)}
                    buf = []
                if heading:
                    depth = len(heading[1])
                    headings = {k: v for k, v in headings.items() if k < depth}
                    headings[depth] = heading[2].strip()
            else:
                buf.append(line)


class Index:
    def __init__(self, folder, mode="bm25"):
        self.rows = list(passages(folder))
        if not self.rows:
            raise ValueError("No Markdown passages found")
        self.mode = mode
        self.docs = [r["quote"] if mode == "baseline" else
                     " > ".join(r["section"]) + "\n" + r["quote"] for r in self.rows]
        self.freq = [Counter(tokens(d)) for d in self.docs]
        self.avg = max(1, sum(f.total() for f in self.freq) / len(self.docs))
        df = Counter(t for f in self.freq for t in f)
        self.idf = {t: math.log((len(self.docs)+1)/(count+0.5)) for t, count in df.items()}
        if mode == "hybrid":
            from sentence_transformers import SentenceTransformer, CrossEncoder
            self.encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            self.vectors = self.encoder.encode(self.docs, normalize_embeddings=True)
            self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    def rank(self, query):
        terms = set(tokens(query))
        if not terms:
            return []
        scores = [sum(self.idf[t] * f[t] * 2.5 /
                      (f[t] + 1.5 * (0.25 + 0.75 * f.total()/self.avg))
                      for t in terms if f[t]) for f in self.freq]
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        lexical = [i for i in order if scores[i] > 0]
        if self.mode != "hybrid":
            return lexical
        vector = self.encoder.encode(query, normalize_embeddings=True)
        dense = (self.vectors @ vector).argsort()[::-1].tolist()
        fusion = Counter()
        for ranking in (lexical, dense):
            for rank, i in enumerate(ranking[:40], 1):
                fusion[i] += 1 / (60 + rank)
        pool = [i for i, _ in fusion.most_common(12)]
        logits = self.reranker.predict([(query, self.docs[i]) for i in pool])
        return [i for _, i in sorted(zip(logits, pool), reverse=True)]

    def ask(self, query, threshold=0.75):
        ranked = self.rank(query)[:5]
        terms = set(tokens(query))
        evidence = []
        for i in ranked:
            coverage = len(terms.intersection(self.freq[i])) / len(terms)
            if coverage >= threshold:
                evidence.append(self.rows[i])
        status = "abstain" if not evidence else "answer" if len(evidence) == 1 else "review"
        answer = {"abstain": "Insufficient evidence.", "review": "Multiple matches. Compare sources.",
                  "answer": "Matching passage:"}[status]
        for row in evidence:
            answer += f"\n{row['committee']} [{row['id']}]: {row['quote']}"
        return {"status": status, "answer": answer, "evidence": evidence,
                "retrieved": [self.rows[i]["id"] for i in ranked]}


def evaluate(index, cases):
    """Evaluate passage retrieval independently of attribution and abstention."""
    stats = Counter()
    for case in cases:
        result = index.ask(case["question"])
        gold = set(case["ids"])
        if gold:
            stats["answerable"] += 1
            stats["all_gold_at_5"] += gold.issubset(result["retrieved"])
        else:
            stats["unanswerable"] += 1
            stats["correct_abstentions"] += result["status"] == "abstain"
        observed = {r["id"] for r in result["evidence"]}
        stats["cases"] += 1
        stats["exact_evidence_sets"] += observed == gold
        stats["unsupported_citations"] += len(observed - gold)
        if len(gold) == 1:
            stats["single_source"] += 1
            stats["correct_single_attributions"] += (result["status"] == "answer" and
                result["evidence"][0]["committee"] == case["committee"] and observed == gold)
    return dict(stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", default="reports")
    parser.add_argument("--mode", choices=["baseline", "bm25", "hybrid"], default="bm25")
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--ask")
    task.add_argument("--evaluate", type=Path)
    args = parser.parse_args()
    index = Index(args.reports, args.mode)
    output = (evaluate(index, json.loads(args.evaluate.read_text(encoding="utf8")))
              if args.evaluate else index.ask(args.ask))
    print(json.dumps(output, indent=2, ensure_ascii=False))
