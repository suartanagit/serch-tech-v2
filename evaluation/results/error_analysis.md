# Analisis Kesalahan

Dataset: 500 dokumen, 15 query, 187 pasangan qrels, k = 5. Query dimasukkan bila P@5 < 0,4 atau nDCG@5 < 0,5 pada salah satu model: Q05, Q09, Q11, Q12, dan Q15. Penyebab yang ditulis adalah dugaan dari lima hasil teratas.


## Q05 - kecepatan RAM DDR4 3200 MHz
- Tipe: spesifik

### TFIDF (P@5=0.600, nDCG@5=0.572)
1. D106 - relevansi 0 - Intel Xeon - Dempsey
2. D155 - relevansi 2 - Memori akses acak - DRAM (Dynamic RAM)
3. D395 - relevansi 1 - DDR5 SDRAM - Pengantar
4. D499 - relevansi 0 - Athlon 64 - Latar belakang
5. D272 - relevansi 2 - DDR - Karakteristik fisik dan kelistrikan

### BM25 (P@5=0.400, nDCG@5=0.256)
1. D106 - relevansi 0 - Intel Xeon - Dempsey
2. D419 - relevansi 0 - X68000 - Pengantar
3. D109 - relevansi 0 - Windows Vista - Kebutuhan perangkat keras
4. D158 - relevansi 1 - Memori akses acak - Kemasan dan faktor bentuk modul
5. D155 - relevansi 2 - Memori akses acak - DRAM (Dynamic RAM)

Dugaan penyebab: Hasil teratas hanya cocok pada sebagian kata query dan tidak membahas kecepatan RAM DDR4. Token `3200` hanya ada di 3 dokumen dan `ddr4` di 4 dokumen.


## Q09 - berapa kapasitas RAM yang cukup untuk gaming
- Tipe: bahasa_alami

### TFIDF (P@5=0.200, nDCG@5=0.101)
1. D298 - relevansi 0 - Unit pemroses grafis - Pemrosesan grafis hybrid
2. D126 - relevansi 0 - Task Manager (Windows) - Performa
3. D418 - relevansi 1 - IPhone 16 Pro - Hardware
4. D020 - relevansi 0 - Sistem operasi - Prosesor
5. D175 - relevansi 0 - NVIDIA - Pengantar

### BM25 (P@5=0.400, nDCG@5=0.381)
1. D298 - relevansi 0 - Unit pemroses grafis - Pemrosesan grafis hybrid
2. D277 - relevansi 0 - Tablet Android Vizio - Vizio's Windows 8 tablet
3. D160 - relevansi 2 - Memori akses acak - Pemanfaatan fungsional khusus
4. D463 - relevansi 0 - MS-DOS - MS-DOS versi 3.xx
5. D418 - relevansi 1 - IPhone 16 Pro - Hardware

Dugaan penyebab: D298 (pemrosesan grafis hybrid) berada di posisi 1 pada kedua model meski tidak relevan. Diduga kata umum seperti "berapa" dan "cukup" ikut memengaruhi skor.


## Q11 - prosesor apa yang cocok untuk desain grafis
- Tipe: bahasa_alami

### TFIDF (P@5=0.600, nDCG@5=0.358)
1. D407 - relevansi 0 - Pencatu daya komputer - Faktor bentuk lainnya
2. D498 - relevansi 1 - Athlon 64 - Pengantar
3. D242 - relevansi 0 - Socket-2 - Pengantar
4. D023 - relevansi 1 - Arsitektur ARM - Pengantar
5. D118 - relevansi 2 - Desain prosesor - Pengantar

### BM25 (P@5=0.600, nDCG@5=0.626)
1. D118 - relevansi 2 - Desain prosesor - Pengantar
2. D407 - relevansi 0 - Pencatu daya komputer - Faktor bentuk lainnya
3. D023 - relevansi 1 - Arsitektur ARM - Pengantar
4. D339 - relevansi 0 - VGA - Pengantar
5. D024 - relevansi 1 - Arsitektur ARM - Sejarah

Dugaan penyebab: D407 (faktor bentuk catu daya) tidak relevan tetapi berada di posisi teratas TF-IDF. BM25 lebih baik karena menaruh D118 (desain prosesor, nilai 2) di posisi 1.


## Q12 - kapan sebaiknya pengguna melakukan upgrade RAM
- Tipe: bahasa_alami

### TFIDF (P@5=0.200, nDCG@5=0.161)
1. D139 - relevansi 1 - Kartu grafis - Grafis khusus vs terintegrasi
2. D268 - relevansi 0 - Socket-6 - Pengantar
3. D245 - relevansi 0 - RISC - RISC dan MIPS
4. D281 - relevansi 0 - Samsung Galaxy A10 - Pengantar
5. D129 - relevansi 0 - Sejarah Microsoft Windows - Kesuksesan dengan Windows 3.0

### BM25 (P@5=0.400, nDCG@5=0.403)
1. D139 - relevansi 1 - Kartu grafis - Grafis khusus vs terintegrasi
2. D268 - relevansi 0 - Socket-6 - Pengantar
3. D160 - relevansi 2 - Memori akses acak - Pemanfaatan fungsional khusus
4. D245 - relevansi 0 - RISC - RISC dan MIPS
5. D281 - relevansi 0 - Samsung Galaxy A10 - Pengantar

Dugaan penyebab: Sebagian besar hasil teratas tidak membahas upgrade RAM. Kata umum seperti "guna" (344 dokumen) kurang membedakan dokumen.


## Q15 - kartu grafis rysen 5
- Tipe: sulit

### TFIDF (P@5=0.800, nDCG@5=0.808)
1. D143 - relevansi 2 - Kartu grafis - Unit Pemrosesan Grafik
2. D137 - relevansi 2 - Kartu grafis - Pengantar
3. D298 - relevansi 1 - Unit pemroses grafis - Pemrosesan grafis hybrid
4. D145 - relevansi 1 - Kartu grafis - Video BIOS
5. D179 - relevansi 0 - NVIDIA - Kontroversi driver web Apple/Nvidia

### BM25 (P@5=0.800, nDCG@5=0.441)
1. D142 - relevansi 1 - Kartu grafis - Industri
2. D179 - relevansi 0 - NVIDIA - Kontroversi driver web Apple/Nvidia
3. D108 - relevansi 1 - Windows Vista - Antarmuka grafis
4. D137 - relevansi 2 - Kartu grafis - Pengantar
5. D002 - relevansi 1 - AMD - Sejarah

Dugaan penyebab: "rysen" (seharusnya "ryzen") tidak ada di kosakata sehingga diabaikan; hasil hanya mengandalkan kata "kartu", "grafis", dan "5". BM25 menaruh dokumen bernilai 2 (D137) baru di posisi 4.
