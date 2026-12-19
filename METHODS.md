# How PolicyTrace evaluates committee attribution

## Corpus and labels

Five full US congressional committee reports from [GovInfo](v3/sources.json) cover federal procurement, modernization, workplace statistics and small business uses of AI. Two Senate reports share a committee, so the wrong report and the wrong committee are separate errors. The reports describe legislative proposals and testimony. They do not establish what became law.

The [100 questions](v3/questions.json) include 16 short-answer prompts per report and 20 unsupported prompts. Several questions target similar dates, deadlines, legislative procedures or dollar amounts. They are AI-authored from the same reports, and some reuse evidence. They have not been independently annotated. The script checks the source hashes and requires every positive reference to match a real window. Negative labels and the completeness of accepted answers still require human judgment. This is an internal benchmark, not a generalization estimate.

## Retrieval

1. Extract the text inside the GPO HTML preformatted block and split into windows of 115 whitespace-separated words, advancing 68 words at a time. Character offsets refer to the extracted text, with the end excluded. Windows overlap and may cross section boundaries. The latest detected heading at the start of a window is a heuristic.
2. Compare BM25 over window bodies, BM25 with report metadata, normalized MiniLM embeddings with the same metadata, and a hybrid method. The latter fuses the first 40 results from each metadata-aware ranking by reciprocal rank (constant 60). An MS MARCO MiniLM cross-encoder reranks the first 16 fused candidates.
3. Count a window as supporting a question if the correct report, anchor phrase and an accepted answer are present. Record first-hit and top-five support over 80 answerable questions. Alternative valid passages can fail this rule. Repeated nearby words can also produce false positives.

## Generation and checking

FLAN-T5-base receives the question and top window for body BM25 and hybrid retrieval. It decodes greedily for up to 24 tokens. The generator and ranker never receive reference answers. A matching window shared across methods needs only one generation per question.

- **Raw exact** compares normalized output with a reference. Normalization ignores case and most punctuation, so it can obscure numeric formatting and penalize legitimate aliases.
- **Verbatim** requires the output to occur in the cited text, allowing whitespace and case differences. A supported exact match additionally requires the reference answer and the supporting window.
- **Verified** requires a RoBERTa SQuAD2 reader to prefer a span over the null answer and agree with the generated answer on the first window. If a different report in the next two windows suggests a different answer, the system returns review. This detects candidate disagreements and cannot determine authority or logical contradiction. Reader agreement is not proof of correctness.
- **Abstention** is measured on 20 negative cases. Review is reported separately. Wrong-committee counts use answerable questions only. Coverage and exact answers must be read together.

## Reproduction

Use Python 3.12 on CPU with network access for the first download. Source hashes pin the five input documents. The model identifiers resolve through Hugging Face, so upstream revisions and library versions can affect reruns. The workflow archives the package list, raw inputs, extracted windows, decisions and summary. Retention depends on GitHub Actions settings.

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

Open out/audit.html locally. Filter by decision or search for a committee to compare the reference, first passage, generated span and final decision. To inspect a downloaded workflow artifact, use `python tools/review.py PATH_TO_EXTRACTED_FOLDER` from the repository root.

For a blind second annotation, run `python tools/review.py v3 --blind` from the root. Give the reviewer only the resulting question sheet and the source register. Record alternate passages and reconcile disagreements before adopting revised labels. The script leaves any existing review sheet intact.
