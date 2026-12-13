"""Konfigurasi path dan parameter untuk proyek SearchTech."""

from pathlib import Path


BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
RAW_DIR: Path = DATA_DIR / "raw"
INDEX_DIR: Path = BASE_DIR / "index"
RESULTS_DIR: Path = BASE_DIR / "evaluation" / "results"

URLS_FILE: Path = DATA_DIR / "urls.txt"
DOCUMENTS_FILE: Path = DATA_DIR / "documents.json"
CRAWL_LOG_FILE: Path = DATA_DIR / "crawl_log.txt"
INDEX_FILE: Path = INDEX_DIR / "index.pkl"
QUERIES_FILE: Path = DATA_DIR / "queries.json"
QRELS_FILE: Path = DATA_DIR / "qrels.csv"

TARGET_DOCS: int = 30
MIN_CONTENT_CHARS: int = 300
REQUEST_TIMEOUT: int = 15
USER_AGENT: str = "SearchTechBot/1.0 (tugas kuliah IR)"
REQUEST_DELAY: float = 1.5

BM25_K1: float = 1.5
BM25_B: float = 0.75

EVAL_K: int = 5
RESULTS_PER_PAGE: int = 10
SNIPPET_LENGTH: int = 200

DEFAULT_MODEL: str = "bm25"
MODELS: list[str] = ["tfidf", "bm25"]

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "RAM": ["ram", "memori", "ddr", "dimm"],
    "CPU": ["cpu", "prosesor", "processor", "core", "thread", "ryzen", "intel"],
    "GPU": ["gpu", "vga", "grafis", "graphics", "geforce", "radeon", "nvidia"],
}

DATASET_VERSION: str = "v1"
