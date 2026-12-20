# V4 · Senate report attribution pilot

[Scored commit](https://github.com/Karthaveerya/PolicyTrace/tree/d42aea78d0754784df16ccedad6d4337e78786ec/v4) · [Run and audit artifact](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50493196275) · [Metrics](../results/v4/summary.json) · [Independent review worksheet](REVIEW.md)

The primary comparison is the share of wrong committees among initially cited answers on answerable questions. The body-only MiniLM baseline made four such errors. Hybrid retrieval made none in this sample. One hybrid first hit still came from the wrong report within the same committee.

| Measure | Dense only | Hybrid |
|---|---:|---:|
| Wrong committee among initial citations | 4/80 | 0/79 |
| Wrong report ranked first | 14/80 | 1/80 |
| Supporting passage first | 41/80 | 49/80 |
| Support in first five | 53/80 | 70/80 |
| Verified answers on positives | 15/80 | 24/80 |
| Wrong committee among verified positives | 0/15 | 0/24 |
| Verified supported exact matches | 14/80 | 20/80 |
| Abstentions on negatives after verification | 19/20 | 20/20 |

## Interpretation

The committee metric misses errors within a committee. Of 20 reports, 12 come from Homeland Security and Governmental Affairs, five from Indian Affairs and three from Energy and Natural Resources. Source identity alone cannot establish answer correctness. The hybrid verifier withheld 56 answerable cases. Four of its 24 answers missed the strict support and exact-match test.

## Design and limits

The [source register](sources.json) fixes 20 GovInfo text editions and SHA-256 digests from Senate reports 118-200 through 118-229. The [questions](questions.json) were fixed before scoring. Each report has one policy detail, a bill lookup, a printing date and a submitting senator prompt. Twenty unsupported questions ask about 2026 outcomes absent from the 2024 reports. These templates reuse facts and are easy to distinguish. Automatic checks require anchor and answer co-occurrence within one of 1,013 windows. That does not establish entailment. Labels are AI-authored and await independent human review. The reports include overlapping proposals but no validated conflicting-recommendation subset. Treat this as exploratory short-answer QA. It cannot establish earlier results, independently held-out performance or run-to-run variance.

## Reproduce

Use Python 3.12 in a fresh environment from the repository root.

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r v3/requirements.txt
cd v4
PYTHONPATH=../v3 python audit.py --validate
PYTHONPATH=../v3 python audit.py
```

See out/decisions.json for per-question checks, out/windows.json for source text and out/comparison.md for rates. The workflow archives the installed packages. Model revisions are not pinned. The inventory script is for source inspection only. The fixed register controls scoring. Both methods reuse the V3 generator and verifier with unchanged settings.
