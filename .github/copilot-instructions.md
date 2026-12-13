# Aturan Proyek SearchTech

SearchTech adalah mini search engine untuk tugas mata kuliah Information Retrieval.
Topik: spesifikasi hardware komputer (RAM, CPU, GPU). Koleksi: 30 dokumen web berbahasa Indonesia.

## Teknologi
- Python 3.10+ dan Flask untuk backend. Tampilan memakai HTML, CSS, dan JavaScript biasa (tanpa framework frontend, tanpa CDN).
- Library: requests, beautifulsoup4, Sastrawi, numpy, langdetect, flask.
- Lingkungan: Windows, memakai virtual environment `venv`.

## Gaya kode
- Semua teks yang tampil di antarmuka dan semua komentar kode memakai bahasa Indonesia.
- Nama variabel, fungsi, dan file memakai bahasa Inggris (snake_case).
- Setiap fungsi punya docstring singkat berbahasa Indonesia dan type hints.
- Kode sederhana dan mudah dijelaskan di laporan mahasiswa. Hindari abstraksi berlebihan.
- Semua path dan parameter ditaruh di `src/config.py`. Jangan menulis angka atau path langsung di modul lain.
- Gunakan `pathlib.Path` untuk path agar jalan di Windows.
- Baca dan tulis file teks dengan `encoding="utf-8"`.

## Keputusan desain (jangan diubah tanpa diminta)
- Dokumen: 30 URL dari `data/urls.txt`, ditempel manual oleh pengguna. Crawler tidak mengikuti tautan.
- Skema dokumen: `doc_id`, `title`, `content`, `source`, `metadata` (kategori, tanggal akses, domain, panjang teks).
- Preprocessing: case folding, tokenisasi, stopword removal Sastrawi, stemming Sastrawi.
- Model ranking: TF-IDF (baseline) dan BM25 (pembanding). BM25 memakai k1=1.5 dan b=0.75.
- Evaluasi: Precision@5 dan nDCG@5 (EVAL_K = 5). Relevansi 0/1/2 dinilai manual di `qrels.csv`.
- Antarmuka: gaya Google yang sederhana, 10 hasil per halaman, ada pilihan model (TF-IDF/BM25).
- Antarmuka TIDAK punya filter kategori, mode gelap, atau halaman evaluasi.
- Indeks disimpan ke `index/index.pkl` dan dimuat sekali saat Flask berjalan.

## Perilaku
- Jangan memakai data buatan (dummy) sebagai pengganti dokumen asli.
- Jika sebuah operasi gagal (misalnya satu URL), catat ke log dan lanjutkan, jangan menghentikan program.
- Setelah membuat file, jelaskan singkat cara menjalankan dan mengujinya.
- Jangan mengubah file di luar tugas prompt yang sedang dikerjakan.