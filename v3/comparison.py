"""Compare the same questions at each stage, without counting silence as success."""


def ratio(errors, total):
    if not total:
        return "n/a"
    return f"{errors}/{total} ({errors / total:.1%})"


def report(stats):
    lines = [
        "# Committee attribution by stage",
        "",
        "| Search | Wrong first hit | Support in top 5 | Wrong cited | Wrong verified | Verified coverage | Supported exact / positives | Unsupported abstentions |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for mode, s in stats.items():
        n = s["answerable"]
        cells = [
            mode,
            ratio(s["wrong_committee_first"], n),
            ratio(s["top5_support"], n),
            ratio(s["wrong_committee_cited"], s["answered"]),
            ratio(s["verified_wrong_committee"], s["verified_answered"]),
            ratio(s["verified_answered"], n),
            ratio(s["verified_correct"], n),
            ratio(s["verified_abstain"], s["unsupported"]),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["", "Wrong cited and wrong verified use only answered positive prompts at each stage. "
                  "Unsupported questions have no gold committee. Review is separate from abstention.",
                  "", "naive = body-only MiniLM, dense = metadata MiniLM, body = body-only BM25, "
                  "heading = metadata BM25, hybrid = fused retrieval with cross-encoder reranking."])
    return "\n".join(lines) + "\n"
