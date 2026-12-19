"""Question-independent indexing and short-answer inference."""
import numpy as np
import torch
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from evidence import normalize, fuse, cite

DENSE = "sentence-transformers/all-MiniLM-L6-v2"
RERANK = "cross-encoder/ms-marco-MiniLM-L-6-v2"
GEN = "google/flan-t5-base"


def lexical(docs, queries):
    index = BM25Okapi([normalize(d).split() for d in docs])
    return [np.argsort(-index.get_scores(normalize(q).split()), kind="stable").tolist()
            for q in queries]


def rank(rows, questions):
    body = [" ".join(r["text"].split()) for r in rows]
    docs = [f"{r['committee']} | {r['title']} | {r['section']} | {b}"
            for r, b in zip(rows, body)]
    plain = lexical(body, questions)
    heading = lexical(docs, questions)
    encoder = SentenceTransformer(DENSE, device="cpu")
    vectors = encoder.encode(docs, normalize_embeddings=True, show_progress_bar=False)
    queries = encoder.encode(questions, normalize_embeddings=True, show_progress_bar=False)
    dense = np.argsort(-(queries @ vectors.T), axis=1).tolist()
    pools = [fuse(a, b) for a, b in zip(heading, dense)]
    model = CrossEncoder(RERANK, device="cpu", max_length=384)
    pairs = [(question, docs[i]) for question, pool in zip(questions, pools) for i in pool]
    scores = model.predict(pairs, batch_size=16, show_progress_bar=False).reshape(len(pools), -1)
    hybrid = [[pool[i] for i in np.argsort(-s)] for pool, s in zip(pools, scores)]
    return dict(body=plain, heading=heading, dense=dense, hybrid=hybrid)


@torch.inference_mode()
def generate(rows, questions, rankings):
    tokenizer = AutoTokenizer.from_pretrained(GEN)
    model = AutoModelForSeq2SeqLM.from_pretrained(GEN).eval()
    # Identical top-one context shares an inference across methods.
    jobs = list(dict.fromkeys((q, ids[0]) for mode in ("body", "hybrid")
                              for q, ids in zip(questions, rankings[mode])))
    outputs = {}
    for start in range(0, len(jobs), 8):
        batch = jobs[start:start + 8]
        prompts = [f"Answer the question using an exact short span of the context. "
                   f"If the context has no answer, say unknown. Question: {q} "
                   f"Context: {' '.join(rows[i]['text'].split())}" for q, i in batch]
        tokens = tokenizer(prompts, return_tensors="pt", padding=True, truncation=True, max_length=512)
        generated = model.generate(**tokens, max_new_tokens=24, do_sample=False, num_beams=1)
        for key, raw in zip(batch, tokenizer.batch_decode(generated, skip_special_tokens=True)):
            outputs[key] = dict(raw=raw, citation=cite(rows[key[1]], raw))
    return outputs
