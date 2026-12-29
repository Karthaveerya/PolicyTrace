# PolicyTrace

**Which senator submitted the committee report on S. 616?**

In a [test run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50493196275), two models agreed on John Crockett. His name appears in the right report, but he was the witness. Senator Schatz submitted the report.

You can see both names in [Senate Report 118-225](https://www.govinfo.gov/content/pkg/CRPT-118srpt225/html/CRPT-118srpt225.htm). Hybrid search ranked the testimony first and the passage naming Schatz fifth. The answer generator only saw the first passage.

PolicyTrace answers questions about committee reports and shows its sources. It saves the ranked passages, both models’ answers and the final decision so you can trace a mistake back to the text.

## Try it offline

The small demo uses two fictional reports and Python 3.10 or later. Run these commands from the repository root.

```sh
python policytrace.py --ask "What reservoir alerts were recommended?"
python policytrace.py --ask "What did Delta recommend for reservoir alerts?"
python policytrace.py --ask "Who proposed solar subsidies?"
```

The first question returns two passages for review. [Delta](reports/delta.md#L3) recommends alerts every two hours and [River](reports/river.md#L3) every six. Naming Delta narrows the result to one passage. Neither report mentions solar subsidies, so the last query returns `abstain`.

This demo quotes Markdown directly. The Senate experiment below adds neural retrieval, generation and a second reader.

## How often did the answer survive verification?

The [Senate pilot](v4/README.md) covers 20 reports. Of the 100 questions, 80 have a reference answer and 20 ask about information missing from the reports.

| Recorded outcome | MiniLM on passage text | Hybrid search |
| --- | ---: | ---: |
| Wrong report ranked first | 14/80 | 1/80 |
| Supporting passage ranked first | 41/80 | 49/80 |
| Supporting passage in the first five | 53/80 | 70/80 |
| Answer returned after verification | 15/80 | 24/80 |
| Verified answer matched the reference and had supporting text | 14/80 | 20/80 |
| Abstained on unsupported questions after verification | 19/20 | 20/20 |

Hybrid search found supporting text in the first five passages for **70 of 80** questions. It answered 23 of those 70. It also answered [one question about royalties](v4/questions.json#L83-L89) even though none of the first five passages met the support rule. That brings the total to **24 answers**, of which **20** matched the reference and cited a supporting passage.

The [questions and labels](v4/questions.json) are AI-authored and await [independent review](v4/REVIEW.md). Several prompts follow the same template. The unsupported questions ask about 2026 outcomes in 2024 reports, which makes them relatively easy to spot. These are exploratory results from one run.

## Four cases worth inspecting

| Question | What happened |
| --- | --- |
| [Q84 · S. 616](v4/questions.json#L668-L674) | Both readers picked the witness. The correct committee and a genuine quote still led to the wrong person. |
| [Q54 · S. 3698](v4/questions.json#L428-L434) | The model produced “Peters” from a passage about S. 3067. The name matched the reference for the wrong reason. The second reader found no answer in that passage, so the system abstained. |
| [Q51 · Words Matter bill](v4/questions.json#L403-L409) | The readers agreed on “Title 11” and the reference was “11”. The exact-match rule marked it wrong. |
| [Q7 · Wounded Knee bill](v4/questions.json#L50-L58) | Asked for the Senate bill number (S. 2088), the model returned the House number (H.R. 3371). Both appeared in the cited passage. The second reader found no answer there, so the system [abstained](results/v4/q7-hybrid.json). |

The last case shows why the four verified answers that missed the scoring rule need individual review. The [recorded scores](results/v4/summary.json) include all four misses.

## How the report search works

1. [Split the reports](v3/evidence.py) into overlapping 115-word passages, keeping the report, committee, section and character offsets.
2. [Combine BM25 and MiniLM rankings](v3/search.py) using reciprocal rank fusion. A cross-encoder reranks up to 16 candidates. The dense baseline embeds only the passage text.
3. Ask FLAN-T5 for a short answer from the first passage. Check that the words appear in that passage and that a RoBERTa reader independently selects the same answer.
4. If the reader finds a different answer in another report among the next two passages, flag it for review. Otherwise, return the agreed answer with its citation or abstain when the checks fail.

For scoring, a passage needs the expected report, anchor phrase and an accepted answer. This rule can miss alternate wording or accept a coincidence.

## Reproduce the Senate pilot

Use Python 3.12. The first run downloads the [reports](v4/sources.json) and model weights. Inference runs locally on CPU. The report hashes are fixed, but model revisions can change.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r v3/requirements.txt
cd v4
PYTHONPATH=../v3 python audit.py --validate
PYTHONPATH=../v3 python audit.py
python ../tools/review.py out
```

Open `out/audit.html` inside `v4` and search for `S. 616`. Switch between **Hybrid search** and **MiniLM on passage text** to inspect what each method found. The [workflow](.github/workflows/v4.yml) saves the raw passages and decisions. To inspect a downloaded run, use `python tools/review.py PATH_TO_EXTRACTED_FOLDER` from the root.

## Earlier experiments

Each experiment uses different source material and labels. Compare methods within a run.

<details>
<summary>Five congressional reports and five retrieval methods</summary>

The [five-report comparison](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50490150609) used 80 answerable and 20 unsupported questions. All methods used the same generator and verifier.

| Search | Support first | Support in top five | Verified answers | Verified matches with support |
| --- | ---: | ---: | ---: | ---: |
| Body BM25 | 67/80 | 75/80 | 43/80 | 38/80 |
| BM25 with metadata | 67/80 | 77/80 | 42/80 | 38/80 |
| MiniLM on body text | 38/80 | 58/80 | 27/80 | 22/80 |
| MiniLM with metadata | 37/80 | 61/80 | 25/80 | 19/80 |
| Hybrid | 71/80 | 76/80 | 47/80 | 40/80 |

BM25 with metadata had the highest top-five score. Hybrid ranked support first most often. Of the 79 initial hybrid citations on answerable questions, one named the wrong committee. None of the 47 verified answers did. The stricter check blocked all 11 initially cited answers on unsupported questions, but also withheld 18 supported exact matches.

Run these commands from the root with the Python environment above activated.

```sh
cd v3
python -m unittest -v
python run.py --ask "Who introduced S. 4495?"
python run.py
python ../tools/review.py out
```

See `out/comparison.md` for all five methods. The [earlier run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50445118201) evaluated generation for only body BM25 and hybrid. See [how the runs differ](METHODS.md), the [questions](v3/questions.json) and the earlier run’s [decisions](results/congress/decisions.csv) and [metrics](results/congress/summary.json).

</details>

<details>
<summary>Indian committee notes and the original Markdown demo</summary>

The [notes experiment](benchmark/README.md) uses 20 paraphrases of [five government releases](benchmark/sources.psv). Citations refer to the local notes. The [100-question challenge](benchmark/CHALLENGE.md) reuses those notes. In the [neural run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50443923770), MiniLM found the expected note in the top five for all 80 answerable questions. Reranking found it for 79, but the evidence filter returned only 38 answers. Optional Ollama generation was tested with mocks.

```sh
cd benchmark
python pipeline.py "What did Debroy say about railway regulation?"
python -m pip install -r requirements-neural.txt
python challenge.py --modes body neural rerank
```

For the original [eight fictional cases](cases.json), compare body-only BM25 with heading-aware BM25 from the repository root.

```sh
python -m unittest -v
python policytrace.py --mode baseline --evaluate cases.json
python policytrace.py --mode bm25 --evaluate cases.json
```

Adding headings raised exact citation matches from 6/8 to 7/8. The question about quarterly lead tests still fails the word overlap check because “tests” and “test” are different tokens.

To use your own reports, save UTF-8 Markdown in `private_reports/` with a single top-level committee heading, section headings and blank lines between paragraphs. Pass `--reports private_reports` to the demo. For optional neural retrieval, install `requirements-neural.txt` from the root and add `--mode hybrid`. The [demo](policytrace.py) uses a 75% query-term overlap check in either mode.

</details>
