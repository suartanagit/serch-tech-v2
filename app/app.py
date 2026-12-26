"""Aplikasi Flask untuk mesin pencari SearchTech."""

import html
import math
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, jsonify, redirect, render_template, request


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

# Stopword Bahasa Indonesia & umum agar co-occurrence fokus pada istilah bermakna.
STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "pada", "untuk", "dengan", "atau", "juga",
    "ini", "itu", "adalah", "sebagai", "dalam", "tidak", "bisa", "dapat", "akan",
    "lebih", "saat", "jika", "karena", "oleh", "seperti", "antara", "serta", "telah",
    "sudah", "belum", "baru", "masih", "sangat", "hanya", "hingga", "sampai", "setiap",
    "semua", "banyak", "agar", "ketika", "namun", "tapi", "tetapi", "sedangkan", "maupun",
    "secara", "menjadi", "memiliki", "membuat", "membantu", "melalui", "digunakan",
    "menggunakan", "biasanya", "merupakan", "tersebut", "berbagai", "beberapa", "lain",
    "lainnya", "yaitu", "yakni", "bahkan", "tanpa", "paling", "baik", "besar", "kecil",
    "tinggi", "rendah", "cepat", "lama", "sebelum", "sesudah", "tentang", "mengenai",
    "apa", "siapa", "mana", "bagaimana", "kenapa", "mengapa", "baca", "read", "more",
    "com", "www", "http", "https", "html", "php", "detik", "detikinet", "viva", "merdeka",
    "telkomsel", "idntimes", "fortuneidn", "erablue", "medcom", "kompas", "tech", "gadget",
    "teknologi", "artikel", "berita", "pengertian", "fungsi", "cara", "kerja", "kerjanya",
    "jenis", "jenisnya", "tips", "memilih", "memilihnya", "mengenal", "memahami", "pahami",
    "perbedaan", "apa", "saja", "kamu", "anda", "kita", "mereka", "nya", "lah", "kah",
    "ada", "jadi", "harus", "perlu", "bila", "kalau", "saat", "waktu", "kali", "satu",
    "dua", "tiga", "tahun", "bulan", "hari", "sep", "okt", "nov", "des", "jan", "feb",
    "mar", "apr", "mei", "jun", "jul", "agu", "min", "take", "deeper", "serba", "serbi",
    "penting", "diketahui", "wajib", "cocok", "sebaiknya", "terbaik", "siap", "makin",
}

# Kamus mini istilah hardware ringkas.
HARDWARE_GLOSSARY = [
    ("SODIMM", ("sodimm", "ram", "laptop", "ddr4", "ddr5"), "Modul RAM berukuran kecil yang dipakai pada laptop dan mini PC."),
    ("DDR5", ("ddr5", "ram", "memori", "sodimm"), "Generasi RAM terbaru dengan bandwidth lebih besar dan konsumsi daya lebih efisien."),
    ("DDR4", ("ddr4", "ram", "memori", "sodimm"), "Standar RAM populer sebelumnya yang menawarkan keseimbangan harga dan performa."),
    ("Dual-Channel", ("dual", "channel", "ram", "slot"), "Konfigurasi dua keping RAM identik agar jalur transfer data dua kali lebih lebar."),
    ("VRAM", ("vram", "gpu", "grafis", "nvidia", "radeon", "geforce", "vga"), "Memori khusus pada kartu grafis untuk menyimpan tekstur dan frame sebelum ditampilkan."),
    ("Ray Tracing", ("gpu", "grafis", "nvidia", "rtx", "geforce"), "Teknik rendering cahaya realistis secara real-time untuk pantulan dan bayangan."),
    ("VGA", ("vga", "gpu", "grafis", "kartu"), "Sebutan umum kartu grafis diskret atau konektor video analog lama pada komputer."),
    ("Core & Thread", ("cpu", "prosesor", "intel", "ryzen", "core", "amd"), "Core adalah inti pemroses fisik; thread adalah jalur tugas paralel di dalam tiap core."),
    ("Clock Speed", ("cpu", "prosesor", "kecepatan", "ghz", "intel", "ryzen"), "Frekuensi kerja prosesor (GHz) yang menunjukkan siklus eksekusi instruksi per detik."),
    ("Cache CPU", ("cpu", "prosesor", "intel", "amd", "ryzen"), "Memori ultra-cepat di dalam chip prosesor agar data yang sering dipakai cepat diakses."),
]


def get_domain(url):
    """Mengambil nama domain singkat dari URL sumber."""
    if not url:
        return "Artikel"
    try:
        host = urlparse(url).netloc.lower()
        return host[4:] if host.startswith("www.") else host or "Artikel"
    except Exception:
        return "Artikel"


def get_source_short(url):
    """Mengambil nama penerbit singkat (mis. 'Telkomsel', 'Detik')."""
    domain = get_domain(url)
    base = domain.split(".")[0] if domain else "Artikel"
    if base == "inet":
        base = "detik"
    if base == "gadget":
        base = "viva"
    return base.capitalize()


def format_display_url(url):
    """Mempersingkat URL menjadi format domain › segmen agar mudah dibaca."""
    if not url:
        return ""
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            return host
        first = parts[0]
        if len(parts) > 1:
            second = parts[1]
            if len(second) > 26:
                second = second[:23].rstrip("-_") + "..."
            return f"{host} › {first} › {second}"
        if len(first) > 26:
            first = first[:23].rstrip("-_") + "..."
        return f"{host} › {first}"
    except Exception:
        return url


def clean_snippet_boundaries(snippet_html):
    """Merapikan potongan '...' di awal/akhir snippet agar tidak memotong kata di tengah."""
    if not snippet_html:
        return ""
    text = snippet_html.strip()

    if text.endswith("..."):
        body = text[:-3].rstrip()
        last_open = body.rfind("<mark>")
        last_close = body.rfind("</mark>")
        if last_open > last_close:
            body = body[:last_open].rstrip()
        if " " in body:
            last_space = body.rfind(" ")
            if body[-1] not in ".!?\"'”’)" and (len(body) - last_space) <= 12:
                body = body[:last_space].rstrip(" ,;:-")
        text = body + "..."

    if text.startswith("..."):
        body = text[3:].lstrip()
        if " " in body:
            first_space = body.find(" ")
            first_chunk = body[:first_space]
            if "<mark>" not in first_chunk and not first_chunk[:1].isupper() and first_space <= 12:
                body = body[first_space:].lstrip(" ,;:-")
        text = "..." + body

    return re.sub(r"\s{2,}", " ", text).strip()


def count_term_hits(text, query_words):
    """Menghitung total kemunculan kata-kata query pada teks."""
    if not text or not query_words:
        return 0
    lower = text.lower()
    total = 0
    for word in query_words:
        if not word:
            continue
        total += len(re.findall(rf"\b{re.escape(word.lower())}\b", lower))
    return total


def extract_cooccurrence(matched_doc_ids, query_words, limit=9):
    """Menghitung kata yang paling sering muncul berdampingan di dokumen hasil."""
    query_set = {w.lower() for w in query_words if w}
    doc_freq = Counter()

    for doc_id in matched_doc_ids:
        doc = DOCUMENTS.get(doc_id)
        if not doc:
            continue
        raw = f"{doc.get('title', '')} {doc.get('content', '')}"
        tokens = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,15}", raw)
        unique_terms = set()
        for tok in tokens:
            low = tok.lower().strip("-")
            if len(low) < 3 or low in STOPWORDS or low in query_set or low.isdigit():
                continue
            unique_terms.add(low)
        for term in unique_terms:
            doc_freq[term] += 1

    if not doc_freq:
        return []

    # Format kapitalisasi istilah hardware yang rapi.
    upper_terms = {"ddr4", "ddr5", "ddr3", "ssd", "hdd", "ram", "cpu", "gpu", "vga", "vram", "pc", "sodimm", "nvme", "pcie", "tdp", "ai", "amd", "fps", "ghz", "mhz", "usb"}
    proper_terms = {"nvidia": "Nvidia", "intel": "Intel", "ryzen": "Ryzen", "geforce": "GeForce", "radeon": "Radeon", "macbook": "MacBook", "windows": "Windows", "dual-channel": "Dual-Channel"}

    top_items = doc_freq.most_common(limit)
    max_count = top_items[0][1] if top_items else 1

    result = []
    for term, count in top_items:
        if term in upper_terms:
            label = term.upper()
        elif term in proper_terms:
            label = proper_terms[term]
        else:
            label = term

        ratio = count / max_count if max_count > 0 else 0
        if ratio >= 0.85:
            tier = "lg"
        elif ratio >= 0.55:
            tier = "md"
        else:
            tier = "sm"

        result.append({"term": label, "query_term": label, "count": count, "tier": tier})

    return result


def pick_glossary_item(query_words, cooccurrence_terms):
    """Memilih 1 istilah kamus mini yang relevan dengan query atau kata terkait."""
    tokens = {w.lower() for w in query_words}
    tokens.update(item["term"].lower() for item in cooccurrence_terms)

    best_entry = HARDWARE_GLOSSARY[0]
    best_score = -1
    for term, triggers, desc in HARDWARE_GLOSSARY:
        score = sum(2 if t in {w.lower() for w in query_words} else 1 for t in triggers if t in tokens)
        if score > best_score:
            best_score = score
            best_entry = (term, triggers, desc)

    return {"term": best_entry[0], "definition": best_entry[2]}


def get_featured_docs(documents):
    """Memilih 3 artikel asli dari documents.json untuk kategori CPU, RAM, dan GPU."""
    doc_list = list(documents.values()) if isinstance(documents, dict) else list(documents)
    categories = [
        ("CPU", ("cpu", "prosesor", "ryzen", "intel"), "cpu"),
        ("RAM", ("ddr5", "ddr4", "sodimm", "ram"), "ram"),
        ("GPU", ("gpu", "radeon", "geforce", "nvidia", "vga"), "gpu"),
    ]

    picked = []
    used_ids = set()

    for label, keywords, icon in categories:
        chosen = None
        for kw in keywords:
            for doc in doc_list:
                doc_id = doc.get("doc_id")
                title = html.unescape(str(doc.get("title") or "")).strip()
                if doc_id in used_ids or not title:
                    continue
                if kw in title.lower():
                    chosen = doc
                    break
            if chosen:
                break

        if not chosen:
            for doc in doc_list:
                if doc.get("doc_id") not in used_ids:
                    chosen = doc
                    break

        if chosen:
            used_ids.add(chosen.get("doc_id"))
            source = chosen.get("source") or ""
            raw_title = html.unescape(str(chosen.get("title") or "Artikel Hardware")).strip()
            clean_title = raw_title.split(" | ")[0].strip()
            if len(clean_title) > 64:
                clean_title = clean_title[:61].rsplit(" ", 1)[0] + "..."
            picked.append(
                {
                    "category": label,
                    "icon": icon,
                    "source_label": get_domain(source),
                    "title": clean_title,
                    "full_title": raw_title,
                    "url": source or f"/search?q={label}&model={config.DEFAULT_MODEL}",
                    "query": label,
                }
            )

    return picked


@app.route("/")
def index():
    """Menampilkan halaman beranda SearchTech."""
    return render_template(
        "index.html",
        total_docs=len(DOCUMENTS),
        featured_docs=get_featured_docs(DOCUMENTS),
    )


@app.route("/search")
def search_page():
    """Menampilkan hasil pencarian beserta paginasi, X-Ray Skor, Kata Terkait, dan Kamus Mini."""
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

    # Hitung kedua model agar X-Ray Skor dapat membandingkan BM25 vs TF-IDF secara akurat.
    search_result = search(query, model, INDEX, DOCUMENTS)
    alt_model = "tfidf" if model == "bm25" else "bm25"
    alt_result = search(query, alt_model, INDEX, DOCUMENTS)

    alt_scores = {item["doc_id"]: float(item.get("score") or 0.0) for item in alt_result["results"]}
    bm25_map = (
        {item["doc_id"]: float(item.get("score") or 0.0) for item in search_result["results"]}
        if model == "bm25"
        else alt_scores
    )
    tfidf_map = (
        {item["doc_id"]: float(item.get("score") or 0.0) for item in search_result["results"]}
        if model == "tfidf"
        else alt_scores
    )

    total = search_result["total"]
    total_pages = math.ceil(total / config.RESULTS_PER_PAGE) if total > 0 else 1

    if page < 1:
        page = 1
    if page > total_pages:
        page = total_pages

    start = (page - 1) * config.RESULTS_PER_PAGE
    end = start + config.RESULTS_PER_PAGE
    query_words = re.findall(r"[a-z0-9]+", query.lower())

    page_results = []
    for idx, item in enumerate(search_result["results"][start:end], start=start + 1):
        doc_id = item["doc_id"]
        doc = DOCUMENTS.get(doc_id, {})
        raw_title = html.unescape(str(item.get("title") or ""))
        raw_content = str(doc.get("content") or "")
        word_count = len(raw_content.split())

        if word_count < 250:
            length_tag = "ringkas"
        elif word_count <= 900:
            length_tag = "ideal"
        else:
            length_tag = "panjang"

        bm25_val = bm25_map.get(doc_id, 0.0)
        tfidf_val = tfidf_map.get(doc_id, 0.0)
        active_score = float(item.get("score") or 0.0)

        short_title = raw_title.split(" | ")[0].strip()
        if len(short_title) > 42:
            short_title = short_title[:39].rsplit(" ", 1)[0] + "..."

        page_results.append(
            {
                **item,
                "rank": idx,
                "title": raw_title,
                "short_title": short_title,
                "source_short": get_source_short(item.get("url", "")),
                "display_url": format_display_url(item.get("url", "")),
                "snippet": clean_snippet_boundaries(item.get("snippet", "")),
                "score_label": f"{active_score:.2f}" if model == "bm25" else f"{active_score:.3f}",
                "bm25_label": f"{bm25_val:.2f}",
                "tfidf_label": f"{tfidf_val:.3f}",
                "title_hits": count_term_hits(raw_title, query_words),
                "body_hits": count_term_hits(raw_content, query_words),
                "word_count": word_count,
                "length_tag": length_tag,
                "category_label": (item.get("category") or "Artikel").strip(),
            }
        )

    matched_ids = [item["doc_id"] for item in search_result["results"]]
    cooccurrence = extract_cooccurrence(matched_ids, query_words, limit=9)
    glossary_item = pick_glossary_item(query_words, cooccurrence)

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
        total_docs=len(DOCUMENTS),
        cooccurrence=cooccurrence,
        glossary=glossary_item,
    )




# ================= Indeks Saran Pencarian Otomatis (Autocomplete) =================
def _build_suggest_index(documents):
    topic_candidates = [
        ("RAM", "Topik"),
        ("CPU", "Topik"),
        ("GPU", "Topik"),
        ("Intel", "Topik"),
        ("Ryzen", "Topik"),
        ("AMD", "Topik"),
        ("Nvidia", "Topik"),
        ("DDR4", "Topik"),
        ("DDR5", "Topik"),
        ("SODIMM", "Topik"),
        ("VGA", "Topik"),
        ("Prosesor", "Topik"),
        ("Kartu Grafis", "Topik"),
        ("Laptop", "Topik"),
        ("Komputer", "Topik"),
        ("Cache", "Topik"),
        ("Overclock", "Topik"),
        ("Core", "Topik"),
        ("VRAM", "Topik"),
    ]
    doc_items = documents.values() if isinstance(documents, dict) else documents
    corpus_lower = " ".join(
        html.unescape(f"{d.get('title', '')} {d.get('content', '')}").lower()
        for d in doc_items
    )

    topics = [
        (label, kind)
        for label, kind in topic_candidates
        if label.lower() in corpus_lower
    ]

    titles = []
    seen_titles = set()
    term_df = Counter()

    for doc in doc_items:
        raw_title = html.unescape(str(doc.get("title", "") or "")).strip()
        if raw_title and raw_title.lower() not in seen_titles:
            seen_titles.add(raw_title.lower())
            titles.append(raw_title)

        raw_text = html.unescape(f"{raw_title} {doc.get('content', '')}").lower()
        doc_terms = set(re.findall(r"[a-z][a-z0-9]{2,}", raw_text))
        for tok in doc_terms:
            if tok not in STOPWORDS and not tok.isdigit():
                term_df[tok] += 1

    terms = [word for word, _ in term_df.most_common(400)]
    return topics, titles, terms


SUGGEST_TOPICS, SUGGEST_TITLES, SUGGEST_TERMS = _build_suggest_index(DOCUMENTS)


def get_suggestions(query, limit=6):
    q = (query or "").strip().lower()
    if not q:
        return []

    results = []
    seen = set()

    def add_item(text, label, kind):
        key = text.strip().lower()
        if not key or key in seen:
            return
        seen.add(key)
        results.append({"text": text, "type": label, "kind": kind})

    # 1. Topik (prioritas awalan lalu substring)
    topic_prefix = [t for t, _ in SUGGEST_TOPICS if t.lower().startswith(q)]
    topic_sub = [t for t, _ in SUGGEST_TOPICS if q in t.lower() and not t.lower().startswith(q)]
    for t in (topic_prefix + topic_sub)[:2]:
        add_item(t, "Topik", "topic")

    # 2. Judul Artikel (awalan kata dulu lalu substring)
    title_prefix = [
        ti for ti in SUGGEST_TITLES
        if ti.lower().startswith(q) or f" {q}" in ti.lower()
    ]
    title_sub = [
        ti for ti in SUGGEST_TITLES
        if q in ti.lower() and ti not in title_prefix
    ]
    for ti in (title_prefix + title_sub)[:2]:
        short_title = ti if len(ti) <= 62 else ti[:59].rstrip() + "..."
        add_item(short_title, "Artikel", "article")

    # 3. Istilah / Kata dari korpus
    term_prefix = [w for w in SUGGEST_TERMS if w.startswith(q)]
    term_sub = [w for w in SUGGEST_TERMS if q in w and not w.startswith(q)]
    for w in term_prefix + term_sub:
        if len(results) >= limit:
            break
        add_item(w, "Kata", "term")

    return results[:limit]


@app.route("/api/suggest")
def api_suggest():
    q = request.args.get("q", "").strip()
    return jsonify({"suggestions": get_suggestions(q, limit=6)})


@app.errorhandler(404)
def not_found(error):
    """Menampilkan pesan 404 sederhana berbahasa Indonesia."""
    return "Halaman yang Anda cari tidak ditemukan.", 404


if __name__ == "__main__":
    app.run(debug=True)
