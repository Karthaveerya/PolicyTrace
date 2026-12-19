# PolicyTrace · Citation-grounded RAG for committee reports

**Which committee made a recommendation, and where is the evidence?** PolicyTrace searches Markdown reports and quotes the matching paragraphs with committee names and line numbers. It preserves section ancestry, combines BM25 and MiniLM retrieval, then reranks candidates with a cross-encoder. Unresolved matches are shown together for review.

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

The benchmark uses 20 paraphrased notes from five government releases. Quotes refer to those local notes. On 80 answerable questions, BM25 with SVD fusion retrieved the labelled passage in the top five 75 times and returned it in 38 answers. All 20 unsupported questions triggered abstention. The recorded comparison found no reduction in wrong committee citations. Neural and optional local generation runs are separate.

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
