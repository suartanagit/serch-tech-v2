import json, re, time, requests
from src import config

API = "https://id.wikipedia.org/w/api.php"
S = requests.Session()
S.headers["User-Agent"] = "SearchTechBot/1.0 (tugas kuliah; email-kalian@contoh.com)"  # isi email asli

TERMS = {
    "RAM": r"\b(RAM|DRAM|SRAM|SDRAM|DDR\d?|memori akses acak)\b",
    "CPU": r"\b(CPU|prosesor|mikroprosesor|unit pemroses(?:an)? (?:pusat|sentral)|Ryzen|Pentium)\b",
    "GPU": r"\b(GPU|VGA|kartu grafis|unit pemroses(?:an)? grafis|GeForce|Radeon)\b",
}
QUERIES = ["prosesor", "mikroprosesor", "CPU", "Intel Core", "Pentium", "AMD Ryzen",
           "arsitektur komputer", "kartu grafis", "GPU", "GeForce", "Radeon", "Nvidia",
           "RAM", "DRAM", "DDR SDRAM", "memori komputer", "cache CPU", "chipset"]
SKIP = {"referensi", "pranala luar", "lihat pula", "lihat juga", "catatan", "daftar pustaka", "bacaan lanjutan"}

def api(**params):
    for attempt in range(4):
        time.sleep(1 + attempt * 5)
        r = S.get(API, params={"action": "query", "format": "json", **params}, timeout=30)
        if r.ok:
            return r.json().get("query", {})
    r.raise_for_status()

def count(text):
    return {k: len(re.findall(p, text, re.I)) for k, p in TERMS.items()}

docs, seen = [], set()
for q in QUERIES:
    for offset in range(0, 150, 50):
        for hit in api(list="search", srsearch=q, srlimit=50, sroffset=offset).get("search", []):
            pid = hit["pageid"]
            if len(docs) >= 500 or pid in seen:
                continue
            seen.add(pid)
            page = api(prop="extracts|info", inprop="url", explaintext=1,
                       exsectionformat="wiki", pageids=pid)["pages"][str(pid)]
            text = page.get("extract", "")
            if sum(count(text).values()) < 3:   # artikel tidak membahas RAM/CPU/GPU
                continue
            parts = ["Pengantar"] + re.split(r"\n=+ *(.+?) *=+(?=\n)", text)
            for head, body in zip(parts[::2], parts[1::2]):
                body = body.strip()
                score = count(f"{head} {body}")
                if (len(docs) >= 500 or head.lower() in SKIP
                        or len(body) < config.MIN_CONTENT_CHARS or not any(score.values())):
                    continue
                url = page["fullurl"]
                if head != "Pengantar":
                    url += "#" + head.replace(" ", "_")
                docs.append({"doc_id": f"D{len(docs)+1:03d}",
                             "title": f"{page['title']} - {head}", "content": body, "source": url,
                             "metadata": {"category": max(score, key=score.get),
                                          "domain": "id.wikipedia.org",
                                          "content_length": len(body)}})
    print(q, "->", len(docs), "dokumen")

config.DOCUMENTS_FILE.write_text(json.dumps(docs, indent=2, ensure_ascii=False), encoding="utf-8")
config.URLS_FILE.write_text("\n".join(d["source"] for d in docs) + "\n", encoding="utf-8")