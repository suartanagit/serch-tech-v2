"""Evaluasi TF-IDF dan BM25 memakai Precision@5 serta nDCG@5."""

import argparse
import csv
import hashlib
import json
import math
import subprocess
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Iterable

from src import config
from src.indexer import load_index
from src.search import load_documents, search_ids


METRICS_FILE = config.RESULTS_DIR / "metrics_table.csv"
LOG_FILE = config.RESULTS_DIR / "experiment_log.json"
ERROR_FILE = config.RESULTS_DIR / "error_analysis.md"


def get_git_commit() -> str:
    """Mengambil hash commit Git pendek atau nilai alternatif jika gagal."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=config.BASE_DIR,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        return commit or "tidak tersedia"
    except Exception:
        return "tidak tersedia"


def get_documents_md5() -> str:
    """Menghitung hash MD5 dari berkas dokumen JSON."""
    digest = hashlib.md5()
    with config.DOCUMENTS_FILE.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_queries() -> list[dict]:
    """Memuat daftar query evaluasi dari data/queries.json."""
    with config.QUERIES_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def init_qrels(force: bool = False) -> None:
    """Membuat template qrels dari gabungan 10 hasil teratas kedua model."""
    if config.QRELS_FILE.exists() and not force:
        print(f"{config.QRELS_FILE} sudah ada; gunakan --force untuk menimpa.")
        return

    index = load_index(config.INDEX_FILE)
    documents = load_documents()
    queries = load_queries()
    pool: list[tuple[str, str, str]] = []

    for query in queries:
        seen: set[str] = set()
        doc_ids: list[str] = []
        for model in config.MODELS:
            for doc_id in search_ids(query["query"], model, index)[:10]:
                if doc_id not in seen:
                    seen.add(doc_id)
                    doc_ids.append(doc_id)

        for doc_id in doc_ids:
            title = documents.get(doc_id, {}).get("title", "")
            pool.append((query["query_id"], doc_id, title))

    config.QRELS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with config.QRELS_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["query_id", "doc_id", "title", "relevance"])
        for query_id, doc_id, title in pool:
            writer.writerow([query_id, doc_id, title, ""])

    print("2 = sangat relevan (menjawab kebutuhan utama)")
    print("1 = relevan sebagian")
    print("0 = tidak relevan")
    print(f"Template qrels dibuat: {config.QRELS_FILE}")


def load_qrels() -> dict[str, dict[str, int]]:
    """Memuat penilaian relevansi dari CSV dan mengabaikan nilai kosong."""
    relevance: dict[str, dict[str, int]] = defaultdict(dict)
    with config.QRELS_FILE.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            raw_value = (row.get("relevance") or "").strip()
            if not raw_value:
                continue
            try:
                relevance[row["query_id"]][row["doc_id"]] = int(raw_value)
            except (KeyError, ValueError):
                continue
    return relevance


def precision_at_k(ranking: Iterable[str], relevance: dict[str, int], k: int = 5) -> float:
    """Menghitung Precision@K dengan dokumen relevan bernilai relevance >= 1."""
    top_results = list(ranking)[:k]
    relevant_count = sum(1 for doc_id in top_results if relevance.get(doc_id, 0) >= 1)
    return relevant_count / k


def dcg_at_k(ranking: Iterable[str], relevance: dict[str, int], k: int = 5) -> float:
    """Menghitung DCG@K memakai gain 2^rel - 1 dan diskon log2(posisi + 1)."""
    dcg = 0.0
    for position, doc_id in enumerate(list(ranking)[:k], start=1):
        rel = relevance.get(doc_id, 0)
        gain = (2 ** rel) - 1
        dcg += gain / math.log2(position + 1)
    return dcg


def ndcg_at_k(ranking: Iterable[str], relevance: dict[str, int], k: int = 5) -> float:
    """Menghitung nDCG@K dengan IDCG dari urutan relevansi ideal pada qrels."""
    actual_dcg = dcg_at_k(ranking, relevance, k)
    ideal_relevance = sorted(relevance.values(), reverse=True)[:k]
    ideal_ranking = [str(index) for index in range(len(ideal_relevance))]
    ideal_dcg = dcg_at_k(ideal_ranking, {str(index): rel for index, rel in enumerate(ideal_relevance)}, k)
    if ideal_dcg == 0:
        return 0.0
    return actual_dcg / ideal_dcg


def average(values: list[float]) -> float:
    """Mengembalikan rata-rata daftar nilai atau nol jika daftar kosong."""
    return sum(values) / len(values) if values else 0.0


def evaluate() -> None:
    """Menjalankan evaluasi semua query yang telah dinilai minimal satu dokumen."""
    if not config.QRELS_FILE.exists():
        print("File qrels belum ada. Jalankan: python -m evaluation.evaluate --init-qrels")
        return

    index = load_index(config.INDEX_FILE)
    documents = load_documents()
    queries = load_queries()
    qrels = load_qrels()

    metric_rows: list[dict] = []
    per_query_results: dict[str, dict] = {}

    for query in queries:
        query_id = query["query_id"]
        relevance = qrels.get(query_id, {})
        if not relevance:
            print(f"Query {query_id} dilewati: belum ada penilaian relevansi.")
            continue

        per_query_results[query_id] = {
            "query": query["query"],
            "type": query["type"],
            "top_5": {},
        }

        for model in config.MODELS:
            started = time.perf_counter()
            ranking = search_ids(query["query"], model, index)
            elapsed_ms = (time.perf_counter() - started) * 1000
            top_results = ranking[: config.EVAL_K]

            p_at_5 = precision_at_k(ranking, relevance, config.EVAL_K)
            ndcg_at_5 = ndcg_at_k(ranking, relevance, config.EVAL_K)

            metric_rows.append({
                "query_id": query_id,
                "query": query["query"],
                "type": query["type"],
                "model": model,
                "p_at_5": p_at_5,
                "ndcg_at_5": ndcg_at_5,
                "time_ms": elapsed_ms,
            })
            per_query_results[query_id]["top_5"][model] = top_results[:5]

    model_metrics: dict[str, dict[str, float]] = {}
    for model in config.MODELS:
        model_rows = [row for row in metric_rows if row["model"] == model]
        model_metrics[model] = {
            "p_at_5": average([row["p_at_5"] for row in model_rows]),
            "ndcg_at_5": average([row["ndcg_at_5"] for row in model_rows]),
            "time_ms": average([row["time_ms"] for row in model_rows]),
        }

        metric_rows.append({
            "query_id": "RATA-RATA",
            "query": "",
            "type": "SEMUA",
            "model": model,
            "p_at_5": model_metrics[model]["p_at_5"],
            "ndcg_at_5": model_metrics[model]["ndcg_at_5"],
            "time_ms": model_metrics[model]["time_ms"],
        })

    query_types = sorted({row["type"] for row in metric_rows if row["query_id"] != "RATA-RATA"})
    for query_type in query_types:
        for model in config.MODELS:
            type_rows = [
                row for row in metric_rows
                if row["type"] == query_type and row["model"] == model
                and row["query_id"] != "RATA-RATA"
            ]
            metric_rows.append({
                "query_id": "RATA-RATA-TIPE",
                "query": "",
                "type": query_type,
                "model": model,
                "p_at_5": average([row["p_at_5"] for row in type_rows]),
                "ndcg_at_5": average([row["ndcg_at_5"] for row in type_rows]),
                "time_ms": average([row["time_ms"] for row in type_rows]),
            })

    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fieldnames = ["query_id", "query", "type", "model", "p_at_5", "ndcg_at_5", "time_ms"]
    with METRICS_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in metric_rows:
            output_row = dict(row)
            output_row["p_at_5"] = f"{row['p_at_5']:.6f}"
            output_row["ndcg_at_5"] = f"{row['ndcg_at_5']:.6f}"
            output_row["time_ms"] = f"{row['time_ms']:.6f}"
            writer.writerow(output_row)

    md5_hash = get_documents_md5()
    experiment_log = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": get_git_commit(),
        "DATASET_VERSION": config.DATASET_VERSION,
        "jumlah_dokumen": len(documents),
        "md5_documents_json": md5_hash,
        "preprocessing": {
            "case_folding": True,
            "token_regex": "[a-z0-9]+",
            "stopword_sastrawi": True,
            "stem_sastrawi": True,
            "stem_token_angka_dinonaktifkan": True,
            "stem_cache": True,
        },
        "parameters": {
            "k1": config.BM25_K1,
            "b": config.BM25_B,
            "EVAL_K": config.EVAL_K,
        },
        "rata_rata_metrik_per_model": model_metrics,
        "hasil_per_query": {},
    }

    for query_id, query_result in per_query_results.items():
        experiment_log["hasil_per_query"][query_id] = {
            "query": query_result["query"],
            "type": query_result["type"],
            "top_5": query_result["top_5"],
        }

    LOG_FILE.write_text(json.dumps(experiment_log, indent=2, ensure_ascii=False), encoding="utf-8")

    failed_queries: list[str] = []
    for query_id, query_result in per_query_results.items():
        failed = False
        relevance = qrels.get(query_id, {})
        for model in config.MODELS:
            ranking = search_ids(query_result["query"], model, index)
            p_at_5 = precision_at_k(ranking, relevance, config.EVAL_K)
            ndcg_at_5 = ndcg_at_k(ranking, relevance, config.EVAL_K)
            if p_at_5 < 0.4 or ndcg_at_5 < 0.5:
                failed = True
        if failed:
            failed_queries.append(query_id)

    analysis_lines = [
        "# Analisis Kesalahan",
        "",
        "Petunjuk penyebab umum: stemming berlebihan, salah ketik, dokumen relevan tidak ada di koleksi, istilah teknis terpecah oleh tokenisasi, atau dokumen terlalu pendek.",
        "",
    ]

    for query_id in failed_queries:
        query_result = per_query_results[query_id]
        relevance = qrels.get(query_id, {})
        analysis_lines.extend([
            f"## {query_id} - {query_result['query']}",
            f"- Tipe: {query_result['type']}",
            "",
        ])

        for model in config.MODELS:
            ranking = search_ids(query_result["query"], model, index)
            top_results = ranking[:5]
            p_at_5 = precision_at_k(ranking, relevance, config.EVAL_K)
            ndcg_at_5 = ndcg_at_k(ranking, relevance, config.EVAL_K)
            analysis_lines.append(f"### {model.upper()} (P@5={p_at_5:.3f}, nDCG@5={ndcg_at_5:.3f})")
            if not top_results:
                analysis_lines.append("- Tidak ada hasil")
            else:
                for position, doc_id in enumerate(top_results, start=1):
                    title = documents.get(doc_id, {}).get("title", "")
                    rel = relevance.get(doc_id, 0)
                    analysis_lines.append(f"{position}. {doc_id} - relevansi {rel} - {title}")
            analysis_lines.append("")

        analysis_lines.extend(["Dugaan penyebab:", "", ""])

    if not failed_queries:
        analysis_lines.append("Tidak ada query yang memenuhi kriteria analisis kesalahan.")

    ERROR_FILE.write_text("\n".join(analysis_lines) + "\n", encoding="utf-8")

    print("Rata-rata hasil evaluasi:")
    print("Model   P@5       nDCG@5    Waktu(ms)")
    for model in config.MODELS:
        metrics = model_metrics[model]
        print(f"{model.upper():7} {metrics['p_at_5']:.4f}    {metrics['ndcg_at_5']:.4f}    {metrics['time_ms']:.4f}")

    for metric_name, label in (("p_at_5", "P@5"), ("ndcg_at_5", "nDCG@5")):
        tfidf_value = model_metrics["tfidf"][metric_name]
        bm25_value = model_metrics["bm25"][metric_name]
        if bm25_value > tfidf_value:
            winner = "BM25"
        elif tfidf_value > bm25_value:
            winner = "TF-IDF"
        else:
            winner = "seimbang"
        print(f"Model lebih baik untuk {label}: {winner}")


def main() -> None:
    """Memproses argumen baris perintah dan menjalankan evaluasi."""
    parser = argparse.ArgumentParser(description="Evaluasi mesin pencari SearchTech")
    parser.add_argument("--init-qrels", action="store_true", help="Buat template qrels.csv")
    parser.add_argument("--force", action="store_true", help="Timpa qrels yang sudah ada")
    args = parser.parse_args()

    if args.init_qrels:
        init_qrels(force=args.force)
    else:
        evaluate()


if __name__ == "__main__":
    main()
