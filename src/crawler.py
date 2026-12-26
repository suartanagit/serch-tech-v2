"""Crawler sederhana untuk mengumpulkan dokumen dari daftar URL SearchTech."""

import json
import re
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse
from urllib import robotparser

import requests
from bs4 import BeautifulSoup
from langdetect import DetectorFactory, LangDetectException, detect

from src import config


# Membuat hasil deteksi bahasa tetap konsisten pada setiap eksekusi.
DetectorFactory.seed = 0


# Dicatat agar jeda hanya diterapkan antara permintaan halaman.
_last_request_time: Optional[float] = None


def load_urls(file_path: Path) -> list[str]:
    """Memuat URL unik dari file sambil mengabaikan komentar dan baris kosong."""
    urls: list[str] = []
    seen: set[str] = set()

    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            url = line.strip()
            if not url or url.startswith("#"):
                continue
            if url not in seen:
                seen.add(url)
                urls.append(url)

    return urls


def can_fetch(url: str, robots_cache: dict[str, robotparser.RobotFileParser]) -> tuple[bool, str]:
    """Memeriksa izin pengambilan URL berdasarkan robots.txt domain."""
    domain = urlparse(url).netloc.lower()
    if not domain:
        return False, "URL tidak memiliki domain"

    parser = robots_cache.get(domain)
    if parser is None:
        parser = robotparser.RobotFileParser()
        robots_url = urljoin(f"{urlparse(url).scheme}://{domain}", "/robots.txt")
        parser.set_url(robots_url)
        try:
            parser.read()
        except Exception as error:
            # Jika robots.txt tidak dapat dibaca, periksa tetap dapat dilanjutkan.
            # RobotFileParser umumnya mengizinkan semua halaman jika robots.txt kosong atau 404.
            return True, ""
        robots_cache[domain] = parser

    try:
        allowed = parser.can_fetch(config.USER_AGENT, url)
    except Exception as error:
        return True, ""

    if allowed:
        return True, ""
    return False, f"Dilarang robots.txt untuk {urlparse(url).scheme}://{domain}/robots.txt"


def fetch_page(url: str) -> tuple[Optional[str], Optional[str]]:
    """Mengunduh satu halaman dan mengembalikan HTML beserta pesan gagal."""
    global _last_request_time

    if _last_request_time is not None:
        elapsed = time.monotonic() - _last_request_time
        if elapsed < config.REQUEST_DELAY:
            time.sleep(config.REQUEST_DELAY - elapsed)

    try:
        headers = {"User-Agent": config.USER_AGENT}
        response = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT)
        _last_request_time = time.monotonic()
        response.raise_for_status()
        return response.text, None
    except requests.RequestException as error:
        _last_request_time = time.monotonic()
        return None, f"Gagal mengunduh: {error}"
    except Exception as error:
        _last_request_time = time.monotonic()
        return None, f"Gagal mengunduh: {error}"


def extract_text(html: str) -> tuple[str, str]:
    """Mengekstrak judul dan teks isi yang bersih dari HTML."""
    soup = BeautifulSoup(html, "html.parser")

    for tag_name in ("script", "style", "nav", "header", "footer", "aside", "form", "noscript", "iframe"):
        for tag in soup.find_all(tag_name):
            tag.decompose()

    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""
    if not title:
        heading = soup.find("h1")
        title = heading.get_text(" ", strip=True) if heading else ""

    content_container = soup.find("article") or soup.find("main") or soup.find("body")
    if content_container is None:
        content_container = soup

    text_parts: list[str] = []
    for tag in content_container.find_all(["p", "h1", "h2", "h3", "h4", "li", "td"]):
        text = tag.get_text(" ", strip=True)
        if text:
            text_parts.append(text)

    if not text_parts:
        fallback_text = content_container.get_text(" ", strip=True)
        if fallback_text:
            text_parts.append(fallback_text)

    content = re.sub(r"[\r\n]+", "\n", " ".join(text_parts))
    content = re.sub(r"[ \t]+", " ", content)
    content = re.sub(r"\n\s*\n+", "\n", content).strip()

    title = re.sub(r"\s+", " ", title).strip()
    return title, content


def detect_category(title: str, content: str) -> str:
    """Menentukan kategori berdasarkan kemunculan kata kunci pada judul dan isi."""
    combined_text = f"{title} {content}".lower()
    scores: dict[str, int] = {}

    for category, keywords in config.CATEGORY_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            pattern = rf"(?<!\w){re.escape(keyword.lower())}(?!\w)"
            score += len(re.findall(pattern, combined_text))
        scores[category] = score

    if not scores or max(scores.values(), default=0) == 0:
        return "Lainnya"

    highest_score = max(scores.values())
    for category in ("RAM", "CPU", "GPU"):
        if scores.get(category, 0) == highest_score:
            return category
    return "Lainnya"


def print_progress(url_number: int, total_urls: int, status: str, detail: str = "") -> None:
    """Menampilkan progres pemrosesan satu URL ke terminal."""
    message = f"[{url_number}/{total_urls}] {status}"
    if detail:
        message += f": {detail}"
    print(message, flush=True)


def load_existing_documents() -> dict[str, dict]:
    """Memuat dokumen lama dan mengelompokkannya berdasarkan URL sumber."""
    if not config.DOCUMENTS_FILE.exists():
        return {}

    try:
        with config.DOCUMENTS_FILE.open("r", encoding="utf-8") as file:
            documents = json.load(file)
        return {document["source"]: document for document in documents if document.get("source")}
    except Exception:
        return {}


def load_existing_raw_html() -> dict[str, str]:
    """Memuat HTML mentah lama ke memori sebelum folder raw dibersihkan."""
    raw_html: dict[str, str] = {}
    for raw_file in config.RAW_DIR.glob("D*.html"):
        try:
            raw_html[raw_file.stem] = raw_file.read_text(encoding="utf-8")
        except Exception:
            continue
    return raw_html


def save_raw_html(doc_id: str, html: str) -> Optional[str]:
    """Menyimpan HTML mentah dan mengembalikan pesan jika penyimpanan gagal."""
    try:
        raw_file = config.RAW_DIR / f"{doc_id}.html"
        raw_file.write_text(html, encoding="utf-8")
        return None
    except Exception as error:
        return f"Gagal menyimpan HTML mentah: {error}"


def main() -> None:
    """Menjalankan proses crawler dari awal sampai penyimpanan dokumen dan log."""
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    urls = load_urls(config.URLS_FILE)
    existing_documents = load_existing_documents()
    existing_raw_html = load_existing_raw_html()

    for raw_file in config.RAW_DIR.glob("D*.html"):
        try:
            raw_file.unlink()
        except Exception:
            continue

    robots_cache: dict[str, robotparser.RobotFileParser] = {}
    documents: list[dict] = []
    log_lines: list[str] = []
    category_counts: Counter[str] = Counter()

    print(f"Memulai crawler untuk {len(urls)} URL...", flush=True)
    print("URL yang masih ada pada data lama akan dipakai dari cache.", flush=True)

    for url_number, url in enumerate(urls, start=1):
        print_progress(url_number, len(urls), "MEMPROSES", url)

        cached_document = existing_documents.get(url)
        if cached_document is not None:
            new_doc_id = f"D{len(documents) + 1:03d}"
            document = dict(cached_document)
            document["doc_id"] = new_doc_id
            document["metadata"] = dict(cached_document.get("metadata", {}))
            documents.append(document)

            category = document["metadata"].get("category", "Lainnya")
            category_counts[category] += 1

            old_doc_id = cached_document.get("doc_id")
            raw_error: Optional[str] = None
            if old_doc_id in existing_raw_html:
                raw_error = save_raw_html(new_doc_id, existing_raw_html[old_doc_id])
            else:
                allowed, reason = can_fetch(url, robots_cache)
                if allowed:
                    cached_html, fetch_error = fetch_page(url)
                    if cached_html is not None:
                        raw_error = save_raw_html(new_doc_id, cached_html)
                    else:
                        raw_error = fetch_error or "HTML mentah tidak berhasil diunduh"
                else:
                    raw_error = reason

            log_detail = (
                f"{url} | BERHASIL | dipakai dari cache, kategori {category}, dokumen {new_doc_id}"
            )
            if raw_error:
                log_detail += f" | RAW GAGAL | {raw_error}"
            log_lines.append(log_detail)

            print_progress(url_number, len(urls), "BERHASIL-DARI-CACHE", f"kategori {category}, dokumen {new_doc_id}")
            continue

        allowed, reason = can_fetch(url, robots_cache)
        if not allowed:
            log_lines.append(f"{url} | GAGAL | {reason}")
            print_progress(url_number, len(urls), "GAGAL", reason)
            continue

        html, fetch_error = fetch_page(url)
        if fetch_error:
            log_lines.append(f"{url} | GAGAL | {fetch_error}")
            print_progress(url_number, len(urls), "GAGAL", fetch_error)
            continue

        try:
            title, content = extract_text(html or "")
        except Exception as error:
            log_lines.append(f"{url} | GAGAL | Gagal mengekstrak teks: {error}")
            print_progress(url_number, len(urls), "GAGAL", f"Gagal mengekstrak teks: {error}")
            continue

        if len(content) < config.MIN_CONTENT_CHARS:
            reason = f"Teks terlalu pendek ({len(content)} karakter, minimum {config.MIN_CONTENT_CHARS})"
            log_lines.append(f"{url} | GAGAL | {reason}")
            print_progress(url_number, len(urls), "GAGAL", reason)
            continue

        try:
            language = detect(content)
        except LangDetectException as error:
            log_lines.append(f"{url} | GAGAL | Gagal mendeteksi bahasa: {error}")
            print_progress(url_number, len(urls), "GAGAL", f"Gagal mendeteksi bahasa: {error}")
            continue
        except Exception as error:
            log_lines.append(f"{url} | GAGAL | Gagal mendeteksi bahasa: {error}")
            print_progress(url_number, len(urls), "GAGAL", f"Gagal mendeteksi bahasa: {error}")
            continue

        if language != "id":
            reason = f"Bahasa terdeteksi {language}, bukan id"
            log_lines.append(f"{url} | GAGAL | {reason}")
            print_progress(url_number, len(urls), "GAGAL", reason)
            continue

        category = detect_category(title, content)
        domain = urlparse(url).netloc
        document = {
            "doc_id": f"D{len(documents) + 1:03d}",
            "title": title,
            "content": content,
            "source": url,
            "metadata": {
                "category": category,
                "domain": domain,
                "accessed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "content_length": len(content),
            },
        }
        raw_error = save_raw_html(document["doc_id"], html or "")
        documents.append(document)
        category_counts[category] += 1
        log_detail = f"{url} | BERHASIL | kategori {category}, dokumen {document['doc_id']}"
        if raw_error:
            log_detail += f" | RAW GAGAL | {raw_error}"
        log_lines.append(log_detail)
        print_progress(
            url_number,
            len(urls),
            "BERHASIL",
            f"kategori {category}, dokumen D{len(documents):03d}",
        )

    print("\nMemproses selesai.", flush=True)

    config.DOCUMENTS_FILE.write_text(
        json.dumps(documents, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    config.CRAWL_LOG_FILE.write_text("\n".join(log_lines) + ("\n" if log_lines else ""), encoding="utf-8")

    successful = len(documents)
    failed = len(urls) - successful
    print(f"Jumlah URL: {len(urls)}")
    print(f"Berhasil: {successful}")
    print(f"Gagal: {failed}")

    print("Sebaran kategori:")
    for category in ("RAM", "CPU", "GPU", "Lainnya"):
        print(f"- {category}: {category_counts[category]}")

    if successful < config.TARGET_DOCS:
        print(
            f"Hanya {successful} dokumen berhasil, ganti URL yang gagal di data/urls.txt "
            "lalu jalankan ulang."
        )


if __name__ == "__main__":
    main()
