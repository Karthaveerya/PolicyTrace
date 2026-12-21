# PolicyTrace v2 · Why did the system skip the best match?

Ask “Who discussed competitive warehousing?” and the combined search ranks the [Shanta Kumar note](reports/Kumar.md#L12) first. The answer is still empty.

The note says “competitive outsourcing for stocking operations”. After common words are removed from the question, only `competitive` and `warehousing` remain. One matches, so the note scores 50% on word overlap. The [filter](pipeline.py) requires 75%.

Try a second question using the section heading. Both searches find the same note, but only the second returns it.

```sh
cd benchmark
python -m pip install -r requirements.txt
python pipeline.py "Who discussed competitive warehousing?" --mode fusion
python pipeline.py "What did Kumar say about storage contracts?" --mode fusion
```

You can also open [report.html](report.html) locally and choose **Fusion retrieved all but abstained**. The combined search found the expected note for 16 of 20 paraphrases. The filter rejected all 20.

## What the development set measures

This AI-assisted follow-up from December 19, 2026 uses [20 short notes](notes.psv) based on [five releases](sources.psv) from India's Press Information Bureau. Each release covers a committee led by Shanta Kumar, Bibek Debroy, C. Rangarajan, V. Kelkar or Ratan Watal. Citations point to AI-written paraphrases in this directory. Check the original releases for the wording and scope of the historical proposals.

[The generator](prepare.py) creates 100 questions from those same notes. It uses 20 topic questions, 20 named-committee questions, 20 paraphrases, 20 wrong-premise questions, 10 questions about two topics and 10 about missing topics. The templates often reuse headings, giving methods that include headings an advantage. Labels come from those templates and haven't had independent review.

| Method | All expected notes in first five | Exact citation sets | Answerable but skipped | Correct abstentions |
| --- | ---: | ---: | ---: | ---: |
| BM25 on body | 39/70 | 32/100 | 61/70 | 30/30 |
| BM25 with headings | 63/70 | 71/100 | 20/70 | 30/30 |
| Character TF-IDF with 12 SVD components | 65/70 | 71/100 | 20/70 | 30/30 |
| Combined BM25 and SVD rankings | 66/70 | 71/100 | 20/70 | 30/30 |

Each method gets 30 of its exact matches by correctly returning no citations for the 30 unsupported questions. Among the 60 questions asking for a single note, body BM25 gave evidence for five. The other methods each gave evidence for 40. None of those answers named the wrong committee, so the experiment can't establish a reduction in committee errors.

For two-topic questions the search alternates candidates from each ranking before keeping five. The filter retains ties at the best passing overlap per topic. It can flag several matches or mark an answer partial. It doesn't resolve conflicts between sources.

## Repeat the development run

After the first commands above, stay in `benchmark/` with Python 3.12. The two BM25 modes work with the standard library alone.

```sh
python -m unittest -v
OPENBLAS_NUM_THREADS=1 python evaluate.py --output rerun
```

Compare `rerun/` against [results](results). Each file records input hashes, per-question decisions and counts by category. The [challenge](CHALLENGE.md) reuses these notes with different questions. It also has a separate neural comparison.

To rebuild the development fixtures, run `python prepare.py`. Check line-based labels if the notes change. Running `python report.py` rebuilds the viewer from `results/`.

<details>
<summary>Optional neural search and local generation</summary>

The table above covers four methods. These commands add MiniLM and cross-encoder reranking to the development run. The first use downloads model weights. Reranking combines BM25 and MiniLM results and scores up to 12 candidates.

```sh
python -m pip install -r requirements-neural.txt
python evaluate.py --modes neural rerank --output neural-results
```

To test generation with a local Ollama server, run

```sh
ollama pull qwen2.5:1.5b
python pipeline.py "What did Debroy say about railway regulation?" --mode rerank --ollama qwen2.5:1.5b
python evaluate.py --modes rerank --ollama qwen2.5:1.5b --output generated-results
```

Only single-passage answers reach the model. [The scorer](evaluate.py) records whether generation ran, whether the returned ID and quotation were valid, and whether the ID was expected. A valid quote can still lead to the wrong answer. The [tests](test_v2.py) use mock responses.

</details>
