# How PolicyTrace scored five congressional reports

Try [the first question](v3/questions.json#L2-L9) in the [five-method run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50490150609). It asks who introduced S. 4495. All five methods retrieved the same first passage and returned “Senator Gary Peters”. The reference says “Gary Peters”.

The two readers agreed and the text supported the answer. The exact-match check still failed because it keeps the word “Senator”. Looking at the individual decision explains something the score alone can't.

## Which results are in this repository?

| Run | What it includes |
| --- | --- |
| [Original five-report run](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50445118201) | Four retrieval methods. Only body BM25 and hybrid generated answers. The [saved summary](results/congress/summary.json) and [decision table](results/congress/decisions.csv) belong to this run. |
| [Five-method comparison](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50490150609) | Adds MiniLM on passage text alone. All five methods now use the same generator and second reader. The commands below run this version. |
| [Senate pilot](v4/README.md) | A separate set of 20 reports and 100 questions. Only the passage-only MiniLM and hybrid methods are scored. |

## What the system reads

The [five GovInfo reports](v3/sources.json) cover federal procurement, modernization, workforce statistics and small business uses of AI. Two share a Senate committee. That makes it possible to cite the correct committee while getting the report wrong.

The [100 AI-authored questions](v3/questions.json) include 16 short-answer questions per report and 20 unsupported questions. Some reuse the same evidence. The labels still need independent review, particularly for alternate answers and questions marked unsupported.

[The parser](v3/corpus.py) extracts text from each report's HTML `pre` block. [The passage splitter](v3/evidence.py) takes up to 115 words at a time, advancing 68 words. For example, `118srpt291:10583-11404` refers to characters 10583 through 11403 of the extracted text. A window can cross a section boundary. Its heading is the last one detected before the window starts.

## How passages are ranked

[The search code](v3/search.py) runs BM25 and MiniLM twice each, once on the passage alone and once with the committee, title and section attached. For the hybrid method, the top 40 results from each metadata-aware ranking contribute a score of `1 / (60 + rank)` per passage. A cross-encoder reranks the first 16 candidates by their fit to the question.

A passage counts as supporting evidence when it comes from the expected report and contains both the anchor phrase and an accepted answer. The scorer checks the first passage and the first five separately across the 80 answerable questions. Two phrases can occur together without one explaining the other.

## How an answer is checked

FLAN-T5-base gets the question and the first passage. It generates up to 24 tokens using greedy decoding. Methods that chose the same passage for a question share a generation. The reference answers are reserved for scoring.

| Check | Question it answers |
| --- | --- |
| Raw exact | Does the generated text match a reference after ignoring case and most punctuation? This can hide numeric formatting differences. |
| Verbatim citation | Can the text be found in the passage, allowing differences in case and spacing? |
| Supported exact | Did the answer pass both checks and come from a supporting passage? |
| Second reader | Does a RoBERTa SQuAD2 reader prefer an answer over silence and agree on the first passage? |
| Review | Did the reader find a different answer in a different report among the next two passages? |

The [verification code](v3/evidence.py) can abstain or flag a disagreement. A review flag is counted separately from an abstention. The [comparison](v3/comparison.py) reports wrong-committee rates among answered questions at each stage, alongside coverage across all 80 answerable questions. The 20 unsupported questions are scored separately.

## Inspect an answer

From the repository root, run `python tools/review.py PATH_TO_EXTRACTED_FOLDER` on an extracted workflow artifact. Open `audit.html` and search for `Who introduced S. 4495?`. Switch methods to compare the retrieved passages.

To repeat the run with Python 3.12 on CPU, start at the repository root.

```sh
cd v3
python -m venv .venv
source .venv/bin/activate
python -m unittest -v
python run.py --validate
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
OMP_NUM_THREADS=2 python run.py
python ../tools/review.py out
python run.py --ask "Who introduced S. 4495?"
```

The first run downloads the reports and model weights. [Source hashes](v3/hashes.json) fix the reports. Library versions and model revisions may change. The [workflow](.github/workflows/reports.yml) archives packages, raw inputs, windows, decisions and scores for the configured retention period.

For a blind review, run `python tools/review.py v3 --blind` from the root. Share only the resulting question sheet and the source list. The script preserves any existing sheet. Record alternative passages and reconcile disagreements before changing a label.
