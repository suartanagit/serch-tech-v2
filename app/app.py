"""Aplikasi Flask untuk mesin pencari SearchTech."""

import math
import sys
from pathlib import Path

from flask import Flask, redirect, render_template, request


BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src import config
from src.indexer import load_index
from src.search import load_documents, search


app = Flask(__name__)


if not config.INDEX_FILE.exists():
    print("Indeks belum dibuat, jalankan: python -m src.indexer")
    raise SystemExit(1)

# Muat indeks dan dokumen hanya sekali saat aplikasi dimulai.
INDEX = load_index(config.INDEX_FILE)
DOCUMENTS = load_documents()


@app.route("/")
def index():
    """Menampilkan halaman beranda SearchTech."""
    return render_template("index.html")


@app.route("/search")
def search_page():
    """Menampilkan hasil pencarian beserta paginasi."""
    query = request.args.get("q", "").strip()
    if not query:
        return redirect("/")

    model = request.args.get("model", config.DEFAULT_MODEL)
    if model not in config.MODELS:
        model = config.DEFAULT_MODEL

    try:
        page = int(request.args.get("page", "1"))
    except (TypeError, ValueError):
        page = 1

    search_result = search(query, model, INDEX, DOCUMENTS)
    total = search_result["total"]
    total_pages = math.ceil(total / config.RESULTS_PER_PAGE) if total > 0 else 1

    if page < 1:
        page = 1
    if page > total_pages:
        page = total_pages

    start = (page - 1) * config.RESULTS_PER_PAGE
    end = start + config.RESULTS_PER_PAGE
    page_results = search_result["results"][start:end]

    elapsed_seconds = search_result["elapsed_ms"] / 1000
    elapsed = f"{elapsed_seconds:.3f}".replace(".", ",")

    return render_template(
        "results.html",
        q=query,
        model=model,
        model_label="TF-IDF" if model == "tfidf" else "BM25",
        total=total,
        elapsed=elapsed,
        results=page_results,
        page=page,
        total_pages=total_pages,
        has_prev=page > 1,
        has_next=page < total_pages,
    )


@app.errorhandler(404)
def not_found(error):
    """Menampilkan pesan 404 sederhana berbahasa Indonesia."""
    return "Halaman yang Anda cari tidak ditemukan.", 404


if __name__ == "__main__":
    app.run(debug=True)
