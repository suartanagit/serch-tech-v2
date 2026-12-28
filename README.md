# SearchTech

SearchTech adalah mini search engine untuk tugas mata kuliah *Information Retrieval*. Sistem ini mencari informasi spesifikasi hardware komputer berbahasa Indonesia, khususnya mengenai RAM, CPU, dan GPU. Koleksi yang ditargetkan berisi 30 dokumen web yang URL-nya ditambahkan secara manual pengguna.

## Fitur

- Pencarian menggunakan model TF-IDF sebagai baseline dan BM25 sebagai pembanding.
- Pemilihan model TF-IDF atau BM25 pada beranda dan halaman hasil.
- Snippet teks dengan kata kunci yang disorot.
- Informasi waktu pencarian dan jumlah hasil.
- Paginasi dengan 10 hasil per halaman.
- Penilaian relevansi dan evaluasi memakai Precision@5 serta nDCG@5.

## Struktur Folder

```text
SearchTech/
├── app/
│   ├── app.py                  # Backend Flask dan rute pencarian
│   ├── static/
│   │   ├── style.css           # Tampilan responsif antarmuka
│   │   └── script.js           # Validasi form dan perilaku antarmuka
│   └── templates/
│       ├── index.html          # Halaman beranda
│       └── results.html        # Halaman hasil pencarian
├── data/
│   ├── raw/                    # HTML mentah hasil crawler
│   ├── urls.txt                # Daftar 30 URL sumber
│   ├── documents.json          # Dokumen hasil ekstraksi
│   ├── queries.json            # Query set evaluasi
│   └── qrels.csv               # Penilaian relevansi manual
├── evaluation/
│   ├── evaluate.py             # Skrip evaluasi TF-IDF dan BM25
│   └── results/                # Tabel, log eksperimen, dan analisis kesalahan
├── index/
│   └── index.pkl               # Inverted index hasil pemrosesan
├── src/
│   ├── config.py               # Path dan parameter konfigurasi
│   ├── crawler.py              # Pengambilan dan ekstraksi dokumen
│   ├── preprocessing.py        # Case folding, tokenisasi, stopword, stemming
│   ├── indexer.py              # Pembentukan inverted index
│   ├── ranking.py              # Implementasi TF-IDF dan BM25
│   └── search.py               # Fungsi pencarian, snippet, dan highlight
├── requirements.txt
└── README.md
```

## Persiapan di Windows

Buka PowerShell dari folder proyek, lalu buat dan aktifkan virtual environment `venv`:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

Jika PowerShell menolak aktivasi karena *execution policy*, jalankan salah satu pilihan berikut:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
venv\Scripts\Activate.ps1
```

Alternatif untuk Command Prompt:

```bat
venv\Scripts\activate.bat
```

Pasang dependency:

```powershell
pip install -r requirements.txt
```

## Urutan Menjalankan

1. Isi `data/urls.txt` dengan 30 URL dokumen asli, satu URL per baris.
2. Jalankan crawler(pilih crawler dari url.txt menggunakan `src.crawler` atau menggunakan wiki API `wiki.py` ):

```powershell
python -m src.crawler
```
atau menggunakan API dari wikipedia
```
python -m src.wiki
```


3. Bangun indeks:

```powershell
python -m src.indexer
```

4. Jalankan aplikasi Flask:

```powershell
python app/app.py
```

5. Buka `http://127.0.0.1:5000` pada browser.

6. Buat template penilaian relevansi:

```powershell
python -m evaluation.evaluate --init-qrels
```

Isi kolom `relevance` pada `data/qrels.csv` dengan nilai `0`, `1`, atau `2`, lalu jalankan evaluasi:

```powershell
python -m evaluation.evaluate
```

Hasil evaluasi disimpan di `evaluation/results/` sebagai `metrics_table.csv`, `experiment_log.json`, dan `error_analysis.md`.

## Keputusan Desain

### Preprocessing

Teks melalui *case folding*, tokenisasi regex `[a-z0-9]+`, penghapusan stopword Sastrawi beserta stopword web ringan, dan stemming Sastrawi. Token yang mengandung angka tidak di-stem supaya istilah seperti `ddr5`, `rtx4060`, dan `16gb` tetap utuh. Judul digabung dengan isi sebagai field indeks agar kata pada judul dapat memengaruhi pencarian.

### TF-IDF

Bobot term dokumen adalah:

```text
(1 + log10(tf)) × log10(N / df)
```

Bobot query dihitung dengan frekuensi term pada query dengan rumus yang sama. Skor akhir adalah *cosine similarity* antara vektor query dan vektor dokumen.

### BM25

Skor BM25 setiap term adalah:

```text
idf × tf × (k1 + 1) / (tf + k1 × (1 - b + b × dl / avgdl))
```

Nilai parameter tetap:

- `k1 = 1.5`
- `b = 0.75`

Skor akhir dokumen adalah penjumlahan kontribusi seluruh term query.

### Evaluasi

- Precision@5 menghitung proporsi dokumen relevan pada lima hasil teratas; relevan berarti nilai relevansi 1 atau 2.
- nDCG@5 memakai gain $2^{rel}-1$ dan diskon `log2(posisi + 1)`, kemudian dibandingkan dengan ranking ideal dari qrels.
- Nilai `k = 5` dipilih karena prompt mendesain evaluasi utama pada lima hasil teratas. Koleksi target hanya 30 dokumen, sehingga posisi relevan umumnya terbatas dan 5 hasil sudah cukup untuk perbandingan ringkas.

Skala relevansi manual:

- `2`: sangat relevan dan menjawab kebutuhan utama.
- `1`: relevan sebagian.
- `0`: tidak relevan.

Dokumen yang tidak tercantum pada qrels diperlakukan relevansinya 0.

## Prosedur Eksperimen yang Dapat Diulang

1. Bekukan koleksi dokumen pada `data/documents.json` agar perbandingan memakai data yang sama.
2. Bekukan query set dan parameter preprocessing pada versi yang sedang diuji.
3. Buat qrels dengan pooling 10 hasil TF-IDF dan 10 hasil BM25.
4. Nilai seluruh relevansi pada qrels sebelum melihat dan membandingkan hasil ranking model.
5. Jalankan evaluasi untuk TF-IDF dan BM25 pada qrels yang sama.
6. Catat versi dataset, commit Git, hash MD5 dokumen, parameter BM25, dan keluaran waktu pencarian.
7. Bandingkan Precision@5 dan nDCG@5 rata-rata serta analisis query gagal.

Kelompok dapat mengubah query setelah melihat isi dokumen, tetapi qrels harus dinilai sebelum parameter model diubah. Untuk menjaga validitas perbandingan, ubah satu keputusan utama per eksperimen, misalnya parameter BM25 saja atau proses stemming saja. Pertahankan koleksi dan qrels yang sama ketika menguji perubahan tersebut.

## Batas Penggunaan

- Sistem hanya ditargetkan untuk sekitar 30 dokumen web berbahasa Indonesia.
- Koleksi tidak mencakup seluruh informasi atau seluruh merk hardware.
- Informasi spesifikasi pada sumber dapat berubah atau menjadi kedaluwarsa.
- Hasil pencarian tidak menggantikan pemeriksaan dokumentasi resmi atau sumber asli.
- Pencarian tidak mendukung filter kategori, mode gelap, atau tautan yang diramban otomatis di dalam halaman.

## Pemecahan Masalah

### URL gagal di-crawl

Periksa `data/crawl_log.txt`. Ganti URL yang diblokir robots.txt, terkena HTTP 403, atau menghasilkan teks terlalu pendek, lalu jalankan ulang crawler.

### Sastrawi pertama kali terasa lambat

Sastrawi dapat memerlukan waktu lebih lama saat stemming pertama kali dilakukan. Proses akan lebih cepat pada eksekusi berikutnya karena hasil stemming disimpan dalam cache.

### Pesan "Indeks belum dibuat"

Buat indeks terlebih dahulu:

```powershell
python -m src.indexer
```

Pastikan `index/index.pkl` telah terbentuk sebelum menjalankan aplikasi Flask.

### Hasil pencarian kosong

Coba query yang lebih umum, periksa pengejaan, atau gunakan kata seperti `RAM`, `CPU`, `GPU`, `prosesor`, `grafis`, atau `Ryzen`. Query yang tidak memiliki term pada kosakata indeks dapat menghasilkan 0 hasil.
