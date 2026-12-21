# Does the first search result become the citation?

[Question 12](challenge.json) asks which panel wanted an objective inspection of grain. The combined BM25 and SVD search ranks the [Kumar note on grain quality](reports/Kumar.md#L9) first. Its words are “transparent and mechanical”. There’s too little overlap with the wording of the question, so the program withholds the answer.

Of the 42 answerable questions skipped by that method, **37 had the expected note in the first five results**. You can inspect the rankings and the empty answers side by side in [the saved decisions](recorded/fusion.json).

## The 100 questions

Each of the 20 notes has four questions. Another 20 ask about details absent from the notes. The questions are AI-authored and were written after the search and scoring rules were fixed. They were held out from tuning, but the same notes appear in [the development set](README.md). Independent reviewers haven't checked the labels.

## Search and citation results

| Method | Expected note first | In first five | Answered | Wrong committee among answers | Correct abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Body BM25 | 61/80 | 65/80 | 27/80 | 0/27 | 20/20 |
| BM25 with headings | 66/80 | 71/80 | 38/80 | 0/38 | 20/20 |
| Character TF-IDF with SVD | 67/80 | 75/80 | 38/80 | 0/38 | 20/20 |
| BM25 and SVD combined | 66/80 | 75/80 | 38/80 | 0/38 | 20/20 |
| MiniLM | 73/80 | 80/80 | 38/80 | 0/38 | 20/20 |
| BM25 and MiniLM with reranking | 76/80 | 79/80 | 38/80 | 0/38 | 20/20 |

The [first four runs](recorded) each ranked a different committee first six times. In the [neural comparison](https://github.com/Karthaveerya/PolicyTrace/actions/runs/50443923770), MiniLM did that zero times and reranking once. Every method avoided wrong-committee citations in the answers it returned. Coverage matters here. Even the reranker answered fewer than half of the 80 answerable questions.

These are extracts from local paraphrases. Adding headings changes both retrieval and the word overlap check. No free-form generation contributes to the table.

## Run the comparison

Start in `benchmark/` with Python 3.12. The last two commands add the neural methods.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
OPENBLAS_NUM_THREADS=1 python challenge.py
python -m pip install -r requirements-neural.txt
python challenge.py --modes neural rerank
```

Inspect `runs/` for the input hashes, ranked IDs, quoted evidence, links and decisions. For new questions, pass `--questions private-test.json` using [the same format](challenge.json). The validator rejects repeated questions, exact repeats from development and unknown evidence IDs.

To try a separate generation run with a local Ollama server and the model installed, use `python challenge.py --modes rerank --ollama qwen2.5:1.5b`. Only single matches reach the model. The counters `generation_requested`, `valid_quote` and `cited_gold` track different steps. Check the passage itself before deciding whether the answer follows.
