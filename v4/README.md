# Senate pilot · Can a correct name come from the wrong report?

The [Senate pilot](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50493196275) compares two ways of finding the passage behind a short answer. The main question was how often an answer with a citation pointed to the wrong committee.

On the 80 answerable questions, MiniLM produced 80 initial citations. Four pointed to the wrong committee. Hybrid search produced 79 citations, all from the expected committee. One still came from the wrong report.

## Follow the mistake in question 54

[Question 54](questions.json#L428-L434) asks who submitted the report on S. 3698. The hybrid search ranked a [passage about S. 3067](https://www.govinfo.gov/content/pkg/CRPT-118srpt228/html/CRPT-118srpt228.htm) first. It mentions Senator Peters offering an amendment.

The generator picked “Peters”. That happens to be the expected name for S. 3698, and both reports came from the same committee. A check on the name or the committee alone would have counted this as a success.

The second reader found no answer in the first passage, so PolicyTrace abstained. The [report that names Peters as the submitter](https://www.govinfo.gov/content/pkg/CRPT-118srpt219/html/CRPT-118srpt219.htm) was already second in the ranking. The verifier can reject the first passage, but it can't promote the second one.

## How the two searches compared

| Measure | MiniLM on passage text | Hybrid search |
| --- | ---: | ---: |
| Wrong committee among initial citations | 4/80 | 0/79 |
| Wrong report ranked first | 14/80 | 1/80 |
| Supporting passage ranked first | 41/80 | 49/80 |
| Support in the first five | 53/80 | 70/80 |
| Answered after verification | 15/80 | 24/80 |
| Wrong committee among those answers | 0/15 | 0/24 |
| Verified answer matched the reference with supporting text | 14/80 | 20/80 |
| Abstained on unsupported questions after verification | 19/20 | 20/20 |

The committee error rate only counts answers the system returned. The hybrid verifier withheld 56 answerable cases. The [main README](../README.md) examines two of the four returned answers that missed the strict scoring rule.

## What the sample covers

The [20 reports](sources.json) come from three committees. Homeland Security and Governmental Affairs accounts for 12, Indian Affairs for five, and Energy and Natural Resources for three. Each report contributes four questions about a policy detail, a bill, the printing date and the submitting senator. The other 20 questions ask about 2026 outcomes missing from the 2024 reports.

The [questions and labels](questions.json) were AI-authored and fixed before scoring. The script checks the source digests and splits the reports into 1,013 passages. For each answerable question it checks that at least one passage from the expected report contains both the anchor phrase and an accepted answer. The [review worksheet](REVIEW.md) is for a separate human assessment, which is still pending.

The repeated templates and easy-to-spot dates limit what this run can tell us. It doesn't measure performance on independently annotated reports, conflicting recommendations or repeated runs.

## Inspect or repeat the run

To inspect a downloaded [run artifact](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50493196275), extract it and run `python tools/review.py PATH_TO_EXTRACTED_FOLDER` from the repository root. Open `audit.html`, choose **Hybrid search** and search for `S. 3698`. The raw rankings are in `decisions.json`, with the full text in `windows.json`.

To rerun from the root, use Python 3.12 in a fresh environment.

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r v3/requirements.txt
cd v4
PYTHONPATH=../v3 python audit.py --validate
PYTHONPATH=../v3 python audit.py
python ../tools/review.py out
```

[The scored revision](https://github.com/Karthaveerya/PolicyTrace/tree/d42aea78d0754784df16ccedad6d4337e78786ec/v4) reused the [five-report generator and verifier](../METHODS.md). Model revisions can change. Compare `out/comparison.md` with the [saved metrics](../results/v4/summary.json). The source list is fixed in `sources.json`. The inventory script only helps locate reports.
