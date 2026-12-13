"""Pembangun inverted index untuk dokumen SearchTech."""

import json
import pickle
from collections import Counter
from pathlib import Path
from typing import Any

from src import config
from src.preprocessing import preprocess


def save_index(index: dict[str, Any], path: Path) -> None:
    """Menyimpan struktur indeks ke file pickle."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as file:
        pickle.dump(index, file)


def load_index(path: Path) -> dict[str, Any]:
    """Memuat struktur indeks dari file pickle."""
    with path.open("rb") as file:
        return pickle.load(file)


def build_index() -> dict[str, Any]:
    """Membaca dokumen, membangun indeks terbalik, dan menyimpannya ke config."""
    with config.DOCUMENTS_FILE.open("r", encoding="utf-8") as file:
        documents = json.load(file)

    print(f"Memulai pembuatan indeks untuk {len(documents)} dokumen...", flush=True)

    inverted_index: dict[str, dict[str, int]] = {}
    doc_lengths: dict[str, int] = {}
    doc_ids: list[str] = []

    for document_number, document in enumerate(documents, start=1):
        doc_id = document["doc_id"]
        print(f"[{document_number}/{len(documents)}] MEMPROSES {doc_id}", flush=True)

        doc_ids.append(doc_id)

        # Judul digabung dengan isi agar kata pada judul juga memengaruhi pencarian.
        text = f"{document.get('title', '')} {document.get('content', '')}"
        tokens = preprocess(text)
        term_frequencies = Counter(tokens)
        doc_lengths[doc_id] = len(tokens)

        for term, frequency in term_frequencies.items():
            if term not in inverted_index:
                inverted_index[term] = {}
            inverted_index[term][doc_id] = frequency

        print(
            f"[{document_number}/{len(documents)}] SELESAI {doc_id}: "
            f"{len(tokens)} token, {len(term_frequencies)} term unik",
            flush=True,
        )

    print("\nMembentuk statistik dokumen dan document frequency...", flush=True)

    doc_freq = {
        term: len(postings)
        for term, postings in inverted_index.items()
    }
    num_docs = len(documents)
    avg_doc_length = (
        sum(doc_lengths.values()) / num_docs
        if num_docs > 0
        else 0.0
    )

    index = {
        "inverted_index": inverted_index,
        "doc_lengths": doc_lengths,
        "doc_freq": doc_freq,
        "avg_doc_length": avg_doc_length,
        "num_docs": num_docs,
        "doc_ids": doc_ids,
    }

    print(f"Menulis indeks ke {config.INDEX_FILE}...", flush=True)
    save_index(index, config.INDEX_FILE)
    print("Indeks berhasil disimpan.", flush=True)

    print(f"Jumlah dokumen: {num_docs}")
    print(f"Ukuran kosakata: {len(inverted_index)}")
    print(f"Rata-rata panjang dokumen: {avg_doc_length:.2f}")

    top_terms = sorted(doc_freq.items(), key=lambda item: (-item[1], item[0]))[:10]
    print("10 term dengan document frequency tertinggi:")
    for term, frequency in top_terms:
        print(f"- {term}: {frequency}")

    return index


if __name__ == "__main__":
    build_index()
