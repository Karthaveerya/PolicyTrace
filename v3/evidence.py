"""Source-aware windows, citation validation and answer evaluation."""
from collections import Counter
import re
import unicodedata


def normalize(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    return " ".join(re.findall(r"\w+|[%£$€]", s))


def chunks(rows, width=115, stride=68):
    if not 0 < stride <= width:
        raise ValueError("Invalid stride")
    for row in rows:
        headings = [(m.start(), " ".join(m.group().split())) for m in re.finditer(
            r"(?m)^[ \t]*(?:(?:[IVX]+\.|(?i:Section) \d+[.\-])[^\n]{3,110}|[A-Z][A-Z ,&-]{6,85})$", row["text"])]
        words = list(re.finditer(r"\S+", row["text"]))
        for start in range(0, len(words), stride):
            end = min(start + width, len(words))
            a, b = words[start].start(), words[end - 1].end()
            heading = next((t for pos, t in reversed(headings) if pos <= a), "Front matter")
            yield dict(row, section=heading, id=f"{row['id']}:{a}-{b}", text=row["text"][a:b],
                       start=a, end=b)
            if end == len(words):
                break


def fuse(*rankings, limit=16):
    weights = Counter()
    for ranking in rankings:
        for position, i in enumerate(ranking[:40], 1):
            weights[int(i)] += 1 / (60 + position)
    return [i for i, _ in weights.most_common(limit)]


def cite(row, answer):
    if not answer.strip() or answer.strip().lower() in {"unknown", "unanswerable", "insufficient evidence"}:
        return None
    match = re.search(r"(?<!\w)" + r"\s+".join(map(re.escape, answer.split())) + r"(?!\w)", row["text"], re.I)
    if not match:
        return None
    return dict(answer=match.group(), passage=row["id"], committee=row["committee"],
                url=row["url"], section=row["section"], title=row["title"], quote=row["text"])


def contains(text, phrase):
    return bool(normalize(phrase)) and " " + normalize(phrase) + " " in " " + normalize(text) + " "


def relevant(row, case):
    return (row["key"] == case["source"] and contains(row["text"], case["anchor"])
            and any(contains(row["text"], a) for a in case["answers"]))


def validate(cases, rows):
    seen = set()
    for case in cases:
        key = normalize(case["question"])
        if not key or key in seen:
            raise ValueError("Duplicate or empty question")
        seen.add(key)
        if case["source"] and not any(relevant(row, case) for row in rows):
            raise ValueError("Missing supporting passage for " + case["question"])
        if not case["source"] and (case["answers"] or case["anchor"]):
            raise ValueError("Unexpected label for unsupported question")


def verify(result, candidates):
    """Require independent span agreement. Surface conflicting sources."""
    if result["citation"] is None:
        return {"status": "abstain", "reason": "No verbatim generated answer"}
    if not candidates or candidates[0] is None:
        return {"status": "abstain", "reason": "No independent span in first passage"}
    expected = normalize(result["raw"])
    if not expected or normalize(candidates[0]["answer"]) != expected:
        return {"status": "abstain", "reason": "Readers disagree"}
    alternatives = [c for c in candidates[1:] if c and c["url"] != candidates[0]["url"]
                    and normalize(c["answer"]) != expected]
    if alternatives:
        return {"status": "review", "alternatives": [candidates[0], *alternatives]}
    return {"status": "answer", "citation": result["citation"]}
