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
    vectors = encoder.encode(body, normalize_embeddings=True, show_progress_bar=False)
    naive = np.argsort(-(queries @ vectors.T), axis=1, kind="stable").tolist()
    pools = [fuse(a, b) for a, b in zip(heading, dense)]
    model = CrossEncoder(RERANK, device="cpu", max_length=384)
    pairs = [(question, docs[i]) for question, pool in zip(questions, pools) for i in pool]
    scores = model.predict(pairs, batch_size=16, show_progress_bar=False).reshape(len(pools), -1)
    hybrid = [[pool[i] for i in np.argsort(-s)] for pool, s in zip(pools, scores)]
    return dict(body=plain, heading=heading, dense=dense, hybrid=hybrid, naive=naive)


@torch.inference_mode()
def generate(rows, questions, rankings):
    tokenizer = AutoTokenizer.from_pretrained(GEN)
    model = AutoModelForSeq2SeqLM.from_pretrained(GEN).eval()
    # Identical top-one context shares an inference across methods.
    jobs = list(dict.fromkeys((q, ids[0]) for mode in rankings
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


@torch.inference_mode()
def read_spans(rows, questions, rankings):
    """Use a SQuAD2 reader's best short span vs. its explicit null prediction."""
    from transformers import AutoModelForQuestionAnswering

    name = "deepset/roberta-base-squad2"
    tokenizer = AutoTokenizer.from_pretrained(name)
    model = AutoModelForQuestionAnswering.from_pretrained(name).eval()
    jobs = list(dict.fromkeys((q, i) for m in rankings
                              for q, ids in zip(questions, rankings[m]) for i in ids[:3]))
    spans = {}
    for start in range(0, len(jobs), 12):
        batch = jobs[start:start + 12]
        contexts = [" ".join(rows[i]["text"].split()) for _, i in batch]
        encoded = tokenizer([q for q, _ in batch], contexts, return_offsets_mapping=True,
                            truncation="only_second", padding=True, max_length=512, return_tensors="pt")
        offsets = encoded.pop("offset_mapping").tolist()
        output = model(**encoded)
        for n, job in enumerate(batch):
            left = output.start_logits[n].tolist()
            right = output.end_logits[n].tolist()
            ids = [i for i, seq in enumerate(encoded.sequence_ids(n)) if seq == 1]
            margin, a, b = max((left[i] + right[j] - left[0] - right[0], i, j)
                               for k, i in enumerate(ids) for j in ids[k:k+24])
            phrase = contexts[n][offsets[n][a][0]:offsets[n][b][1]].strip()
            spans[job] = cite(rows[job[1]], phrase) if margin > 0 else None
    return spans
