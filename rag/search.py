import re
from collections import defaultdict
from functools import lru_cache

from rank_bm25 import BM25Okapi

from rag.chunks import load_chunks
from rag.store import get_store

CANDIDATES = 10


def tokenize(text):
    # dropping the final "s" lets "laptop" match "laptops"
    return [word.rstrip("s") for word in re.findall(r"\w+", text.lower())]


@lru_cache
def _keyword_index():
    chunks = load_chunks()
    return chunks, BM25Okapi([tokenize(c["text"]) for c in chunks])


def vector_rank(question):
    """Rule numbers ordered by meaning."""
    docs = get_store().similarity_search(question, k=CANDIDATES)
    return [doc.metadata["rule"] for doc in docs]


def keyword_rank(question):
    """Rule numbers ordered by shared words."""
    chunks, index = _keyword_index()
    scores = index.get_scores(tokenize(question))
    ranked = sorted(zip(scores, chunks), key=lambda pair: -pair[0])
    return [chunk["rule"] for score, chunk in ranked[:CANDIDATES] if score > 0]


def fuse(*rankings):
    """Reciprocal rank fusion: a rule near the top of both lists wins."""
    scores = defaultdict(float)
    for ranking in rankings:
        for position, rule in enumerate(ranking):
            scores[rule] += 1 / (60 + position)
    return sorted(scores, key=scores.get, reverse=True)


def search(question, k=4):
    by_rule = {c["rule"]: c for c in _keyword_index()[0]}
    best = fuse(vector_rank(question), keyword_rank(question))[:k]
    return [by_rule[rule] for rule in best]
