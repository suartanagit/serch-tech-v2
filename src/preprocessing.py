"""Fungsi preprocessing teks untuk proyek SearchTech."""

import re
from functools import lru_cache

from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory


TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

stopword_factory = StopWordRemoverFactory()
CUSTOM_STOPWORDS = {"klik", "baca", "juga", "ini", "itu", "ya", "lebih"}
STOPWORDS = set(stopword_factory.get_stop_words()) | CUSTOM_STOPWORDS

_stemmer = None


def case_folding(text: str) -> str:
    """Mengubah seluruh teks menjadi huruf kecil."""
    return text.lower()


def tokenize(text: str) -> list[str]:
    """Mengambil token huruf dan angka, termasuk token seperti ddr5 dan 16gb."""
    return TOKEN_PATTERN.findall(text)


def remove_stopwords(tokens: list[str]) -> list[str]:
    """Menghapus kata umum serta beberapa kata khusus untuk halaman web."""
    return [token for token in tokens if token not in STOPWORDS]


def _get_stemmer():
    """Membuat stemmer Sastrawi sekali saja dan menyimpannya secara global."""
    global _stemmer
    if _stemmer is None:
        _stemmer = StemmerFactory().create_stemmer()
    return _stemmer


@lru_cache(maxsize=None)
def stem(token: str) -> str:
    """Melakukan stemming pada token tanpa angka dan memakai cache hasil."""
    if any(character.isdigit() for character in token):
        return token
    return _get_stemmer().stem(token)


def preprocess(text: str) -> list[str]:
    """Menjalankan case folding, tokenisasi, penghapusan stopword, dan stemming."""
    folded = case_folding(text)
    tokens = tokenize(folded)
    filtered = remove_stopwords(tokens)
    return [stem(token) for token in filtered]


def preprocess_verbose(text: str) -> dict[str, list[str]]:
    """Mengembalikan hasil tiap tahap preprocessing untuk keperluan laporan."""
    folded = case_folding(text)
    tokens = tokenize(folded)
    filtered = remove_stopwords(tokens)
    stemmed = [stem(token) for token in filtered]
    return {
        "case_folding": [folded],
        "tokenize": tokens,
        "remove_stopwords": filtered,
        "stem": stemmed,
    }
