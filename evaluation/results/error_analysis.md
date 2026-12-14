# Analisis Kesalahan SearchTech

Kriteria query gagal: P@5 kurang dari 0,4 atau nDCG@5 kurang dari 0,5 pada salah satu model. Ditambah Q13 yang tidak menghasilkan dokumen sama sekali.
Sumber data: `metrics_table.csv`, `experiment_log.json` (commit 3671df8, dataset v1), dan `qrels.csv`. Angka relevansi: 2 = sangat relevan, 1 = relevan sebagian, 0 = tidak relevan, "-" = tidak ada di qrels (dianggap 0).

Catatan penting: D026, D027, dan D030 berisi teks identik (halaman HP "Apa itu Kecepatan Prosesor dan Seberapa Penting?").

Query gagal: **Q09** (TF-IDF), **Q10** (kedua model), **Q13** (tanpa hasil), **Q15** (BM25).

## Q09 - berapa kapasitas RAM yang cukup untuk gaming
- Tipe: bahasa_alami

### TFIDF (P@5=0,400, nDCG@5=0,466)
1. D001 - relevansi 1 - Memahami Fungsi RAM Pada Perangkat Komputer dan Cara Kerjanya
2. D021 - relevansi 2 - 8GB, 16GB, atau 32GB? Segini RAM MacBook yang Sebaiknya Dibeli
3. D026 - relevansi 0 - Apa itu Kecepatan Prosesor dan Seberapa Penting? | HP® Indonesia
4. D027 - relevansi 0 - Apa itu Kecepatan Prosesor dan Seberapa Penting? | HP® Indonesia
5. D030 - relevansi 0 - Apa itu Kecepatan Prosesor dan Seberapa Penting? | HP® Indonesia

### BM25 (P@5=1,000, nDCG@5=0,958)
1. D021 - relevansi 2 - 8GB, 16GB, atau 32GB? Segini RAM MacBook yang Sebaiknya Dibeli
2. D001 - relevansi 1 - Memahami Fungsi RAM Pada Perangkat Komputer dan Cara Kerjanya
3. D019 - relevansi 2 - Serba-serbi RAM: Fungsi, Cara Kerja, Jenis & Tips Memilihnya | Telkomsel
4. D005 - relevansi 1 - RAM: Pengertian, Fungsi, Struktur dan Jenisnya
5. D004 - relevansi 1 - RAM: Fungsi, Cara Kerja, dan Jenis-jenisnya yang Penting Diketahui - merdeka.com

Dugaan penyebab (TF-IDF): posisi 3 sampai 5 diisi D026, D027, dan D030, yaitu tiga salinan identik halaman HP tentang kecepatan prosesor yang semuanya bernilai 0. Halaman itu memuat kata "berapa" 7 kali dan "gaming" 3 kali, tetapi "ram" hanya 1 kali. Kata "berapa" hanya muncul di 6 dokumen sehingga idf-nya tinggi, dan itu cukup untuk mengangkat halaman tersebut. BM25 lolos (P@5 = 1,000) karena menekan dokumen panjang (D026 = 1.619 token) lewat normalisasi panjang dan lebih menghargai "ram" yang sering muncul di dokumen RAM (mis. D001: 49 kali). Penyebab utama: kata tanya umum bernilai idf tinggi, diperparah dokumen duplikat yang memenuhi tiga slot.

## Q10 - bagaimana cara memilih GPU untuk laptop editing video
- Tipe: bahasa_alami

### TFIDF (P@5=0,600, nDCG@5=0,367)
1. D011 - relevansi 1 - Mengenal GPU dan Perkembanganya dalam Dunia Komputer
2. D019 - relevansi 0 - Serba-serbi RAM: Fungsi, Cara Kerja, Jenis & Tips Memilihnya | Telkomsel
3. D021 - relevansi 0 - 8GB, 16GB, atau 32GB? Segini RAM MacBook yang Sebaiknya Dibeli
4. D013 - relevansi 1 - Apa itu VGA? Pengertian, Fungsi dan Jenisnya
5. D024 - relevansi 1 - 20 Urutan Prosesor Laptop Terbaik 2025, Siap Libas Game AAA! | erablue.id

### BM25 (P@5=0,600, nDCG@5=0,390)
1. D011 - relevansi 1 - Mengenal GPU dan Perkembanganya dalam Dunia Komputer
2. D019 - relevansi 0 - Serba-serbi RAM: Fungsi, Cara Kerja, Jenis & Tips Memilihnya | Telkomsel
3. D013 - relevansi 1 - Apa itu VGA? Pengertian, Fungsi dan Jenisnya
4. D024 - relevansi 1 - 20 Urutan Prosesor Laptop Terbaik 2025, Siap Libas Game AAA! | erablue.id
5. D021 - relevansi 0 - 8GB, 16GB, atau 32GB? Segini RAM MacBook yang Sebaiknya Dibeli

Dugaan penyebab (kedua model): hanya satu dokumen bernilai 2 (D012, penjelasan umum GPU) dan dokumen itu tidak masuk lima teratas kedua model. Kata umum pada query ("cara", "pilih", "laptop", "video") sangat sering muncul di D019 (tips memilih RAM: "cara" 13 kali, "pilih" 17 kali) dan D021 (RAM MacBook), sehingga dua dokumen RAM bernilai 0 naik ke lima teratas. D012 tidak memuat "cara", "pilih", maupun "editing", walaupun membahas GPU ("gpu" 46 kali). Penyebab utama: query bahasa alami dengan banyak kata umum yang tidak dibuang oleh stopword Sastrawi ("bagaimana", "cara"), ditambah koleksi yang tampaknya tidak memiliki dokumen khusus tentang memilih GPU untuk editing video.

## Q13 - prosessor
- Tipe: sulit

### TFIDF (tidak ada hasil)
- Tidak ada hasil

### BM25 (tidak ada hasil)
- Tidak ada hasil

Dugaan penyebab: token hasil preprocessing "prosessor" tidak ada di kosakata (document frequency = 0), sedangkan ejaan benar "prosesor" muncul di 19 dokumen. Stemming Sastrawi tidak memperbaiki salah ketik dan sistem belum memiliki koreksi ejaan atau pencocokan fuzzy. Karena tidak ada hasil, pooling qrels kosong dan query ini tidak ikut dihitung pada rata-rata (evaluasi memakai 14 query). Penyebab utama: salah ketik pada query dengan pencocokan kata yang eksak.

## Q15 - kartu grafis rysen 5
- Tipe: sulit

### TFIDF (P@5=0,800, nDCG@5=0,737)
1. D012 - relevansi 2 - Semua tentang unit pemrosesan grafik (GPU) | Microsoft Support
2. D003 - relevansi 0 - Apa itu RAM? Ini Pengertian, Fungsi, dan Jenisnya
3. D014 - relevansi 2 - Mengenal Pengertian Serta Perbedaan GPU dan VGA | erablue.id
4. D016 - relevansi 1 - AMD Radeon Salip Penjualan Nvidia GeForce, Lonjakan Harga GPU Jadi Penentu
5. D013 - relevansi 1 - Apa itu VGA? Pengertian, Fungsi dan Jenisnya

### BM25 (P@5=0,800, nDCG@5=0,475)
1. D013 - relevansi 1 - Apa itu VGA? Pengertian, Fungsi dan Jenisnya
2. D016 - relevansi 1 - AMD Radeon Salip Penjualan Nvidia GeForce, Lonjakan Harga GPU Jadi Penentu
3. D015 - relevansi 1 - Mengenal NVIDIA GeForce: Fungsi, Fitur, dan Daftar Laptopnya | erablue.id
4. D014 - relevansi 2 - Mengenal Pengertian Serta Perbedaan GPU dan VGA | erablue.id
5. D003 - relevansi 0 - Apa itu RAM? Ini Pengertian, Fungsi, dan Jenisnya

Dugaan penyebab (BM25): "rysen" (seharusnya "ryzen") tidak ada di kosakata dan diabaikan, sehingga pencarian bertumpu pada "kartu", "grafis", dan "5". Penilai memberi nilai 2 pada tiga penjelasan umum GPU (D012, D014, D011), sedangkan BM25 menaikkan dokumen GPU panjang D013 dan D015 (1.221 dan 1.324 token, bernilai 1) di atas D014. TF-IDF dengan cosine similarity menempatkan D012 dan D014 di posisi 1 dan 3 sehingga nDCG-nya lebih tinggi (0,737 vs 0,475), meskipun P@5 keduanya sama (0,800). Maksud query juga ambigu (kartu grafis terintegrasi pada Ryzen 5 atau kartu grafis terpisah). Penyebab utama: salah ketik pada istilah kunci dan perbedaan perlakuan dokumen panjang oleh kedua model.

## Ringkasan penyebab

1. Dokumen duplikat (D026, D027, D030) mengisi beberapa slot ranking dan memengaruhi Q09 dan Q03.
2. Salah ketik (Q13, Q15): kosakata hanya mencocokkan kata eksak, tanpa koreksi ejaan.
3. Kata umum pada query bahasa alami (Q09, Q10): kata seperti "berapa", "cara", dan "pilih" mengangkat dokumen yang topiknya berbeda.
4. Isi koleksi: sedikit dokumen yang memuat angka spesifikasi ("ddr5" di 2 dokumen, "4060" di 1 dokumen, "3200" tidak ada), dan beberapa dokumen berisi banyak teks navigasi situs (D011 hanya 157 token, D023 hanya 99 token).
