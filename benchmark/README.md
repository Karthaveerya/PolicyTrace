# PolicyTrace v2

**Follow-up experiment · 19 December 2026**  
This AI-assisted extension of [PolicyTrace](https://github.com/Karthaveerya/PolicyTrace) investigates where retrieval succeeds but citation selection fails. The original prototype used eight fictional development cases. This new experiment uses 100 templated development questions and was conducted separately. It does not establish any earlier benchmark, independent test result or reduction in wrong committee attributions.

Open **report.html** locally to search the 100 cases, inspect the top five results, and compare citations against the expected notes.

## Evidence

The five links in sources.psv point to public releases from India's Press Information Bureau. The releases summarize the Shanta Kumar, Bibek Debroy (interim), C. Rangarajan (financial inclusion), V. Kelkar and Ratan Watal committees. The corpus contains four short AI-written paraphrases per release. The quotes and line IDs in the program refer to these local paraphrases, not original government wording. Read the linked release for full context. The notes describe historical proposals, not current policy.

prepare.py creates Markdown sections and 100 prompts from notes.psv. There are 20 heading queries, 20 with a committee name, 20 paraphrases, 20 questions assigning a topic to another committee, 10 dual-topic queries and 10 absent topics. The labels are assigned by construction. Some topics overlap and other labels may be defensible. Unanswerable means unsupported by this small collection. The labels were not independently reviewed. Closely related questions reuse facts and heading words, so this design favors heading-based retrieval. Do not treat the 100 prompts as independent samples.

## Results

| Mode | All expected notes in top five | Exact citation sets | No response on answerable cases | Correct abstentions |
| --- | ---: | ---: | ---: | ---: |
| BM25 body only | 39/70 | 32/100 | 61/70 | 30/30 |
| BM25 with headings | 63/70 | 71/100 | 20/70 | 30/30 |
| Character TF-IDF with 12-dimensional truncated SVD | 65/70 | 71/100 | 20/70 | 30/30 |
| Reciprocal rank fusion of heading BM25 and SVD | 66/70 | 71/100 | 20/70 | 30/30 |

Each query uses up to five candidates. Explicit dual-topic prompts interleave the two ranked lists. The lexical filter keeps candidates with at least 75% query token coverage, then retains ties at the highest coverage per part. Body-only filtering also omits headings, so the comparison changes both indexing and filtering. Multiple retained notes trigger review. Partial evidence is marked separately. The system does not judge contradictions.

Exact citation sets include the 30 empty sets. On 60 single-target questions the body baseline returned evidence on only five, compared with 40 for each other method. No returned set on these questions included a wrong committee. Incorrect passage selection within the right committee still counts against citation accuracy. There is no measured improvement in wrong committee rate.

Fusion retrieved the expected note in 16 of 20 paraphrase cases but abstained on all 20. Comparing paraphrase-sensitive evidence selection against the same threshold on fresh, independently labelled questions is a useful next experiment.

## Reproduce on Python 3.12

Run from the project directory. No API key, Docker or model download is needed for the recorded runs.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python pipeline.py "What did Debroy say about railway regulation?"
OPENBLAS_NUM_THREADS=1 python evaluate.py --output rerun
```

The saved results contain input hashes, per-case outputs, category totals and error flags. Compare rerun/ with results/. The two BM25 modes work with the Python standard library alone. To rebuild the fixtures use python prepare.py. To regenerate the viewer from results/ use python report.py. Changes to the corpus require reviewing all line-based labels.

## Optional neural retrieval and generation

These paths were implemented but not included in the measured runs. Install requirements-neural.txt for the neural modes. The first use downloads MiniLM and, for rerank, a cross-encoder. Neural mode uses cosine similarity. Rerank fuses BM25 and MiniLM rankings before cross-encoder scoring of up to 12 candidates.

```sh
python -m pip install -r requirements-neural.txt
python evaluate.py --modes neural rerank --output neural-results
```

For optional generation, run a local Ollama server and install the selected model. No external inference endpoint is used.

```sh
ollama pull qwen2.5:1.5b
python pipeline.py "What did Debroy say about railway regulation?" --mode rerank --ollama qwen2.5:1.5b
python evaluate.py --modes rerank --ollama qwen2.5:1.5b --output generated-results
```

Only single-passage answers are sent for generation. The validator checks the returned ID and exact excerpt. It cannot establish that the answer logically follows. The generation counters track requests, valid excerpts and citations to expected notes separately from retrieval. Review generated text manually before claiming factual accuracy. Unit tests mock the local model response.

## Files

- engine.py adapts the original PolicyTrace indexing code.
- pipeline.py implements retrieval, evidence selection and optional generation.
- evaluate.py scores decisions without passing target IDs to retrieval.
- test_v2.py covers evidence, source links, attribution errors, abstention and mocked generation.
- report.py builds the self-contained HTML viewer.
