# PolicyTrace · Citation-grounded policy question answering

[V4 pilot on 20 Senate reports](v4/README.md) · [Independent review worksheet](v4/REVIEW.md)

PolicyTrace retrieves evidence from committee reports, generates a short answer locally and checks it against a second reader. It returns an answer with its source passage, abstains, or flags competing evidence for review.

[Evaluation run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50445118201) · [Methods and limitations](METHODS.md) · [Source register](v3/sources.json) · [Questions](v3/questions.json) · [Per-question results](results/congress/decisions.csv) · [Metrics](results/congress/summary.json)

## Comparing dense retrieval with hybrid retrieval

Run `cd v3 && python run.py` after setup below. Open `out/comparison.md` in the workflow artifact or locally. Compare `naive` (body-only MiniLM) with `hybrid` on identical windows and questions. All five methods now use the same generator, citation rule and second reader. Ranking errors, cited errors and verified errors have different denominators. Check coverage alongside each error rate. See `out/decisions.json` for individual passages and decisions.

[Full comparison run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50490150609) on 80 answerable and 20 unsupported questions from five reports

| Stage | Body-only MiniLM | Hybrid |
|---|---:|---:|
| Supporting passage ranked first | 38/80 | 71/80 |
| Wrong committee at rank one | 11/80 | 2/80 |
| Wrong committee among verbatim-cited answers on answerable prompts | 10/73 | 1/79 |
| Abstentions on unsupported prompts before second reader | 11/20 | 9/20 |
| Wrong committee among verified answers on answerable prompts | 0/27 | 0/47 |
| Verified answers matching reference and supporting passage | 22/80 | 40/80 |
| Abstentions on unsupported prompts after second reader | 20/20 | 20/20 |

Hybrid search improved source selection but let more unsupported answers through the initial citation check. The second reader withheld all unsupported answers for both methods. Even with correct committee citations, seven of the 47 verified hybrid answers missed the strict support and exact-match test.

The tables below describe the archived run, which evaluated generation only for body BM25 and hybrid. The existing questions are an internal evaluation set. For a new held-out claim, freeze the system before evaluating independently reviewed unseen questions.

## Full-report benchmark

Five US congressional reports from four committees produced 280 overlapping windows. The same 100 AI-authored questions were used across methods. The benchmark includes 80 answerable questions and 20 unsupported ones. The questions have automated source checks and still need independent label review.

| Retrieval | Supporting window first /80 | Support in first five /80 | Wrong committee first /80 |
|---|---:|---:|---:|
| BM25 on body text | 67 | 75 | 2 |
| BM25 with metadata | 67 | **77** | 4 |
| MiniLM with metadata | 37 | 61 | 14 |
| BM25 + MiniLM + cross-encoder | **71** | 76 | 2 |

Hybrid retrieval improved first-window support from 83.75% to 88.75%. Metadata-aware BM25 had the best top-five result. Ranking a different passage from the same committee can still fail the support test.

## What changed when a second reader checked the answer?

Each method uses the same FLAN-T5-base generator. A verbatim check accepts spans found in the first passage. The stricter check also requires agreement with a RoBERTa SQuAD2 reader and looks for competing answers across three windows.

| Retrieval and check | Answered /80 | Supported exact matches /80 | Wrong committee among answered | Abstained on unsupported /20 |
|---|---:|---:|---:|---:|
| Body BM25, verbatim | 78 | 56 | 2/78 | 13 |
| Hybrid, verbatim | 79 | 58 | 1/79 | 9 |
| Body BM25, second reader | 43 | 38 | 0/43 | 20 |
| Hybrid, second reader | 47 | 40 | 0/47 | 20 |

On hybrid retrieval the extra check blocked all 11 unsupported answers that had passed the verbatim check. It also withheld 18 answers that had passed the strict reference test. Of 80 answerable prompts, the final system answered 47, abstained on 32 and flagged one for review.

**Inspect the misses.** Seven of the 47 answers missed the strict metric. Two were correct reference strings in windows lacking the labelled anchor, three differed in wording or name format, and two returned only a partial phrase. For example, including a senator's title caused an exact-match miss. The published labels and scores are unchanged. Reader agreement cannot establish factual accuracy.

## Run locally

Use Python 3.12. The first run downloads public reports and model weights. Inference uses CPU and needs no paid API key.

```sh
cd v3
python -m venv .venv
source .venv/bin/activate
python -m unittest -v
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python run.py --ask "Who introduced S. 4495?"
python run.py
python ../tools/review.py out
```

Open `out/audit.html` locally to search all decisions. The [workflow](.github/workflows/reports.yml) also produces a downloadable artifact with passages, model outputs, checks and environment details. Run the viewer on the extracted directory. See [reproduction notes](METHODS.md) for label review and input hashes.

## Earlier experiments

The following experiments use different documents, labels and scoring rules. Their percentages cannot measure improvement across versions.

<details>
<summary>Development notes and original offline demo</summary>

## Start with the committee benchmark

```sh
cd benchmark
python pipeline.py "What did Debroy say about railway regulation?"
python -m pip install -r requirements-neural.txt
python pipeline.py "What did Debroy say about railway regulation?" --mode rerank
python challenge.py --modes body neural rerank
```

The first query runs offline. The neural modes download models once. No paid API or Docker is required.

[100-question evaluation](benchmark/CHALLENGE.md) · [Recorded decisions](benchmark/recorded) · [Source register](benchmark/sources.psv) · [Development experiment](benchmark/README.md)

The benchmark uses 20 paraphrased notes from five government releases. Quotes refer to those local notes. The [GitHub Actions evaluation](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50443923770) used 80 answerable and 20 unsupported prompts held out from tuning. The prompts reuse the development notes.

| Method | Correct first passage /80 | Correct passage in top five /80 | Wrong committee at rank one /80 | Exact cited answers /80 |
|---|---:|---:|---:|---:|
| Body-only BM25 | 61 | 65 | 6 | 27 |
| Heading BM25 | 66 | 71 | 6 | 38 |
| MiniLM | 73 | 80 | 0 | 38 |
| BM25 + MiniLM + cross-encoder | 76 | 79 | 1 | 38 |

Reranking gave the highest first-passage accuracy. MiniLM alone had the best top-five recall. The hybrid pipeline abstained on all 20 unsupported prompts and 42 answerable ones. The filter rejected 41 questions even though the correct passage was in the top five. Improving answer coverage remains the main challenge.

**Attribution matters at two stages.** The baseline's first hit pointed to a different committee six times and the hybrid method's once. Among final answers, neither cited a wrong committee (0/27 and 0/38). These results measure extractive answers. Optional Ollama generation was tested with mock responses only.

## Original offline demo

Who recommended a policy, and which lines support that attribution? PolicyTrace is a Python prototype for citation-grounded, extractive question answering over committee reports. When it finds evidence, it returns verbatim passages with committee names, filenames and line numbers. It flags multiple matches for review and abstains when no passage meets the evidence threshold.

## What changes when headings are indexed?

Two fictional committees recommend different intervals for reservoir alerts. Searching for the topic alone returns both recommendations. Including the committee name lets the system use the report heading to narrow the answer. Try both queries below.

```bash
python policytrace.py --ask "What reservoir alerts were recommended?"
python policytrace.py --ask "What did Delta recommend for reservoir alerts?"
```

## Try it offline

Use Python 3.10+ from the repository root. No API keys or packages are needed for the default mode.

```sh
python policytrace.py --ask "What did Delta recommend for flood warnings?"
python policytrace.py --ask "Who proposed solar subsidies?"
python -m unittest -v
```

The topic-only reservoir question returns both recommendations for review:

```text
Multiple matches. Compare sources.
Delta Committee [delta.md:L3-L3]: Publish reservoir alerts every two hours.
River Committee [river.md:L3-L3]: Publish reservoir alerts every six hours.
```

## Retrieval and answers

1. Read Markdown paragraphs, retaining the committee, nested section headings and line numbers.
2. Rank passages with BM25. The baseline ignores headings. The default includes them.
3. In hybrid mode, merge the top 40 lexical and dense hits using reciprocal rank fusion (k=60). Rerank up to 12 candidates with a cross-encoder.
4. Check up to five hits for at least 75% unique query token coverage after stopword removal. Return one attributed quote, multiple quotes for review, or an abstention.

The answer generator is deterministic and extractive. Overlap cannot establish entailment. Multiple matches do not necessarily contradict each other, and a single match may be incomplete. The lexical gate can reject paraphrases even in neural mode. Check the quoted passage before relying on a result.

## Optional neural retrieval

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-neural.txt
python policytrace.py --mode hybrid --evaluate cases.json
```

The first run downloads all-MiniLM-L6-v2 and ms-marco-MiniLM-L-6-v2 from Hugging Face. Inference runs locally. The index is built in memory on each invocation. Keep paragraphs short to limit model truncation.

## Evaluate retrieval and citation accuracy

```sh
python policytrace.py --mode baseline --evaluate cases.json
python policytrace.py --mode bm25 --evaluate cases.json
```

The two fictional reports and eight hand-written questions are development fixtures, not a held-out benchmark. The comparison below uses BM25 in both modes. Only the heading context changes. Results on Python 3.12 follow.

| Check | Body only | With headings |
|---|---:|---:|
| All expected passages in top five, answerable questions | 5/6 | 6/6 |
| Exact citation set, all questions | 6/8 | 7/8 |
| Correct committee and citation, single-source questions | 3/5 | 4/5 |
| Correct abstentions, unanswerable questions | 2/2 | 2/2 |
| Extra citations across all responses | 0 | 0 |

The quarterly lead question retrieves the correct passage but abstains because “tests” does not match “test”. This separates retrieval success from answer selection. No neural or real-report benchmark is claimed.

## Bring your own reports

Place UTF-8 Markdown files in private_reports/ (ignored by Git). Use a single # heading for the committee, ## headings for sections, and blank lines between paragraphs. Use --reports private_reports with either task. The parser expects prepared Markdown, not raw PDFs. Avoid committing confidential reports.

For evaluation, copy cases.json and provide a question, expected passage IDs and, for single-source questions, the exact committee heading. Use an empty ID list for unanswerable questions. Freeze report versions before labeling because line numbers change with edits. Keep development and test questions separate, and compare modes on the same unseen questions.

</details>
