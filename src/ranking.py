"""Fungsi ranking TF-IDF dan BM25 untuk indeks SearchTech."""

import math
from collections import Counter
from typing import Optional

from src import config


def rank_tfidf(index: dict, query_tokens: list[str], top_n: Optional[int] = None) -> list[tuple[str, float]]:
    """Memeringkat dokumen memakai TF-IDF dan cosine similarity."""
    if not query_tokens:
        return []

    num_docs = index["num_docs"]
    if num_docs == 0:
        return []

    inverted_index = index["inverted_index"]
    doc_freq = index["doc_freq"]

    # Bobot dokumen: (1 + log10(tf)) * log10(N / df).
    # Norma dihitung sekali dari bobot dokumen dan disimpan di indeks.
    doc_norms = index.get("_tfidf_doc_norms")
    if doc_norms is None:
        doc_norms = {doc_id: 0.0 for doc_id in index["doc_ids"]}
        for term, postings in inverted_index.items():
            df = doc_freq.get(term, len(postings))
            idf = math.log10(num_docs / df) if df > 0 else 0.0
            for doc_id, tf in postings.items():
                weight = (1.0 + math.log10(tf)) * idf
                doc_norms[doc_id] += weight * weight
        doc_norms = {doc_id: math.sqrt(norm) for doc_id, norm in doc_norms.items()}
        index["_tfidf_doc_norms"] = doc_norms

    query_freq = Counter(query_tokens)
    query_weights: dict[str, float] = {}
    query_norm_squared = 0.0

    for term, qtf in query_freq.items():
        df = doc_freq.get(term, 0)
        if df == 0:
            continue
        idf = math.log10(num_docs / df)
        # Bobot query juga memakai frekuensi dan idf yang sama: (1 + log10(qtf)) * idf.
        weight = (1.0 + math.log10(qtf)) * idf
        query_weights[term] = weight
        query_norm_squared += weight * weight

    if not query_weights:
        return []

    query_norm = math.sqrt(query_norm_squared)
    dot_products = {doc_id: 0.0 for doc_id in index["doc_ids"]}

    for term, query_weight in query_weights.items():
        df = doc_freq[term]
        idf = math.log10(num_docs / df)
        for doc_id, tf in inverted_index.get(term, {}).items():
            document_weight = (1.0 + math.log10(tf)) * idf
            dot_products[doc_id] += query_weight * document_weight

    ranked: list[tuple[str, float]] = []
    for doc_id, dot_product in dot_products.items():
        document_norm = doc_norms.get(doc_id, 0.0)
        if dot_product > 0 and document_norm > 0 and query_norm > 0:
            score = dot_product / (query_norm * document_norm)
            if score > 0:
                ranked.append((doc_id, score))

    ranked.sort(key=lambda item: (-item[1], item[0]))
    return ranked[:top_n] if top_n is not None else ranked


def rank_bm25(index: dict, query_tokens: list[str], top_n: Optional[int] = None) -> list[tuple[str, float]]:
    """Memeringkat dokumen memakai skor BM25."""
    if not query_tokens:
        return []

    num_docs = index["num_docs"]
    avg_doc_length = index["avg_doc_length"]
    if num_docs == 0 or avg_doc_length == 0:
        return []

    inverted_index = index["inverted_index"]
    doc_freq = index["doc_freq"]
    doc_lengths = index["doc_lengths"]
    scores = {doc_id: 0.0 for doc_id in index["doc_ids"]}

    for term in set(query_tokens):
        df = doc_freq.get(term, 0)
        if df == 0:
            continue

        # IDF BM25 memberi nilai positif walaupun term cukup umum.
        idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1)
        for doc_id, tf in inverted_index.get(term, {}).items():
            dl = doc_lengths.get(doc_id, 0)
            normalization = config.BM25_K1 * (
                1.0 - config.BM25_B + config.BM25_B * dl / avg_doc_length
            )
            # skor term = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl)).
            term_score = idf * (tf * (config.BM25_K1 + 1.0)) / (tf + normalization)
            scores[doc_id] += term_score

    ranked = [(doc_id, score) for doc_id, score in scores.items() if score > 0]
    ranked.sort(key=lambda item: (-item[1], item[0]))
    return ranked[:top_n] if top_n is not None else ranked


def rank(index: dict, query_tokens: list[str], model: str) -> list[tuple[str, float]]:
    """Memilih fungsi ranking berdasarkan nama model."""
    if model == "tfidf":
        return rank_tfidf(index, query_tokens)
    if model == "bm25":
        return rank_bm25(index, query_tokens)
    raise ValueError(f"Model ranking tidak dikenal: {model}")
