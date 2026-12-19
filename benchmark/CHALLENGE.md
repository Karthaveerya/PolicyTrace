# Committee attribution audit

The retrieval and scoring code was frozen before writing these 100 AI-authored questions. They were held out from tuning at the question level. The 20 underlying notes also appear in the development set. The test is neither independently labelled nor a test on unseen reports. Each note has four questions, followed by 20 questions asking for details absent from the notes. Some prompts admit other interpretations. The labels apply to the notes alone.

## Recorded results

| Method | Gold first /80 | Gold in top five /80 | Answered /80 | Wrong committee among answered | Correct abstentions /20 |
|---|---:|---:|---:|---:|---:|
| Body BM25 | 61 | 65 | 27 | 0/27 | 20 |
| Heading BM25 | 66 | 71 | 38 | 0/38 | 20 |
| Character TF-IDF + SVD | 67 | 75 | 38 | 0/38 | 20 |
| BM25 + SVD fusion | 66 | 75 | 38 | 0/38 | 20 |

The first hit came from an incorrect committee on six answerable questions in each run. Those are retrieval errors. No returned answer cited an incorrect committee. The filter also rejected 42 answerable questions in fusion, including 37 where retrieval had found the labelled passage. There is no demonstrated reduction in committee errors. Heading context affects both ranking and the lexical evidence filter. The table measures extractive responses. It does not measure free-form generation or neural reranking.

## Reproduce

Run from benchmark/ on Python 3.12. The JSON files include input hashes, ranked IDs, verbatim local evidence, source links, answer text and decision flags. The recorded directory contains the original four runs.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
OPENBLAS_NUM_THREADS=1 python challenge.py
python -m pip install -r requirements-neural.txt
python challenge.py --modes neural rerank
```

For a separate generation audit with a running local Ollama instance and downloaded model, use `python challenge.py --modes rerank --ollama qwen2.5:1.5b`. Inspect generation_requested, valid_quote and cited_gold separately. Only single matches reach the model. Exact substring checks cannot validate the meaning of generated prose. Read the evidence before accepting it.

Use `--questions private-test.json` for new labels following challenge.json. Duplicate questions, development repeats and unknown IDs are rejected. Do not tune on these published questions. For a stronger test, independently annotate full reports from overlapping committees and reserve unseen report families.
