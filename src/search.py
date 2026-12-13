"""Layanan pencarian untuk antarmuka dan evaluasi SearchTech."""

import html
import re
import time
from typing import Iterable, Optional

from src import config
from src.indexer import load_index
from src.preprocessing import preprocess
from src.ranking import rank


def load_documents() -> dict[str, dict]:
    """Memuat data dokumen menjadi kamus dengan doc_id sebagai kunci."""
    import json

    with config.DOCUMENTS_FILE.open("r", encoding="utf-8") as file:
        documents = json.load(file)
    return {document["doc_id"]: document for document in documents}


def make_snippet(content: str, query_words: Iterable[str], length: int = config.SNIPPET_LENGTH) -> str:
    """Membuat potongan teks di sekitar kemunculan kata query pertama."""
    if not content:
        return ""

    words = [word for word in query_words if word]
    lower_content = content.lower()
    positions: list[int] = []

    for word in words:
        position = lower_content.find(word.lower())
        if position >= 0:
            positions.append(position)

    if positions:
        match_position = min(positions)
        start = max(0, match_position - max(length // 2, 0))
        end = min(len(content), start + length)
        if end == len(content):
            start = max(0, end - length)
        snippet = content[start:end].strip()
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."
        return snippet

    return content[:length].strip() + ("..." if len(content) > length else "")


def highlight(text: str, query_words: Iterable[str]) -> str:
    """Melindungi teks dari XSS lalu menandai kata-kata query dengan mark."""
    escaped_text = html.escape(text, quote=True)
    words = sorted({word for word in query_words if word}, key=len, reverse=True)
    if not words:
        return escaped_text

    escaped_words = [html.escape(word, quote=True) for word in words]
    pattern = re.compile("|".join(re.escape(word) for word in escaped_words), re.IGNORECASE)
    return pattern.sub(lambda match: f"<mark>{match.group(0)}</mark>", escaped_text)


def search(query: str, model: str, index: dict, documents: dict[str, dict]) -> dict:
    """Melakukan pencarian dan mengembalikan hasil beserta metadata tampilan."""
    started = time.perf_counter()

    if not query or not query.strip():
        elapsed_ms = (time.perf_counter() - started) * 1000
        return {"query": query, "model": model, "total": 0, "elapsed_ms": elapsed_ms, "results": []}

    query_tokens = preprocess(query)
    if not query_tokens:
        elapsed_ms = (time.perf_counter() - started) * 1000
        return {"query": query, "model": model, "total": 0, "elapsed_ms": elapsed_ms, "results": []}

    try:
        ranked_results = rank(index, query_tokens, model)
    except ValueError:
        raise

    query_words = re.findall(r"[a-z0-9]+", query.lower())
    results: list[dict] = []

    for doc_id, score in ranked_results:
        document = documents.get(doc_id)
        if document is None:
            continue

        content = document.get("content", "")
        snippet = make_snippet(content, query_words)
        highlighted_snippet = highlight(snippet, query_words)
        results.append({
            "doc_id": doc_id,
            "title": html.escape(str(document.get("title", "")), quote=True),
            "url": document.get("source", ""),
            "snippet": highlighted_snippet,
            "score": score,
            "category": document.get("metadata", {}).get("category", "Lainnya"),
        })

    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "query": query,
        "model": model,
        "total": len(results),
        "elapsed_ms": elapsed_ms,
        "results": results,
    }


def search_ids(query: str, model: str, index: dict) -> list[str]:
    """Mengembalikan daftar doc_id terurut untuk kebutuhan evaluasi."""
    if not query or not query.strip():
        return []

    query_tokens = preprocess(query)
    if not query_tokens:
        return []

    ranked_results = rank(index, query_tokens, model)
    return [doc_id for doc_id, score in ranked_results]
