# Rancangan uji penuh

Ditulis pada 26 Desember 2026, sebelum data cuaca 2025–2026 diunduh ke komputer ini. Aturan di bawah tidak diubah setelah hasilnya
terlihat. Bila ada penyimpangan, penyimpangan itu dicatat di laporan hasil.

Daftar metodenya berasal dari [seleksi_metode.md](seleksi_metode.md) bagian 5.

## Data

| Bagian | Rentang (UTC) | Dipakai untuk |
|---|---|---|
| Latih | 1 Januari 2017 – 31 Desember 2023 | mencari bobot model, rerata, dan simpangan baku |
| Validasi | 1 Januari – 31 Desember 2024 | memilih kedalaman pohon, menghentikan latihan, memilih ambang hujan |
| Uji | 1 Januari 2025 – 20 Desember 2026 | menilai, satu kali di akhir |

- Sumber: Open-Meteo, model ECMWF IFS, 40 kabupaten/kota, per jam.
- Semua jam terbit dipakai, baik untuk melatih maupun menguji.
- Uji berakhir 20 Desember karena nilai hari-hari terakhir masih bisa berubah.

## Model

| Model | Masukan | Setelan | Diulang |
|---|---|---|---|
| Nilai terakhir, nilai 24 jam lalu, klimatologi | – | klimatologi dari 2017–2023: jendela 3 bulan, per jam, per wilayah | – |
| Regresi linier | S0, S4 | paling banyak 20 epoch | 3 seed |
| GRU | S0, S4 | 1 lapis, 128 angka memori, tanpa dropout, laju belajar 0,001 | 3 seed |
| LSTM | S4 | sama dengan GRU | 3 seed |
| TCN | S4 | 128 saluran, dilatasi 1, 2, 4, 8 | 3 seed |
| XGBoost | S0, S4 | 96 model (24 jam × 4 variabel), kedalaman 4, 6, atau 8 dipilih pada 2024 | S4: 2 seed; S0: 1 seed |
| SARIMA | variabel itu sendiri | (2,0,1)(0,1,1,24), dicocokkan ulang tiap bulan, 4 wilayah, terbit tiap 21 jam | – |

- S0 hanya melihat cuaca wilayah sendiri. S4 menambah letak wilayah dan cuaca tetangga di arah datangnya angin.
- GRU, LSTM, TCN, dan regresi linier dilatih dengan 1 juta contoh acak per epoch, batch 1.024, dan berhenti setelah 5 epoch tanpa perbaikan.
- Setelan GRU dan LSTM berasal dari pencarian acak 12 kombinasi pada data validasi, yang sudah dilakukan sebelumnya.
- Kedalaman XGBoost dipilih dari rata-rata galat kuadrat validasi pada jam ke-1, 3, 6, 12, dan 24.

## Pelatihan ulang

Simulasi mingguan sepanjang masa uji, mulai dari GRU S4 hasil pelatihan di atas. Tiap minggu model menebak dulu, dinilai, lalu diperbarui
hanya dengan data yang jawabannya sudah diketahui.

| Kode | Cara |
|---|---|
| R0 | tidak pernah diperbarui (patokan) |
| R2R-1, R2R-4 | 8 minggu terakhir dicampur data lama sama banyak, tiap 1 atau 4 minggu |
| R4-1 | seperti R2R-1, tetapi model baru dipakai hanya bila sedikitnya 1% lebih baik pada minggu yang disisihkan |
| ONLINE | langkah kecil tiap hari dari data hari itu |
| R1-4-jendela | dilatih dari nol tiap 4 minggu dengan 52 minggu terakhir (3 × 200 ribu contoh) |
| KONTROL-1 | jumlah latihan sama dengan R2R-1, tetapi hanya memakai data lama |

## Pertanyaan dan cara menjawabnya

**Ukuran utama.** MAE model dibagi MAE pembanding naif terbaik, di 16 sel (4 variabel × jam ke-1, 2–6, 7–12, 13–24), lalu dirata-rata. Sama dengan
ukuran pada seleksi. RMSE, R², dan galat dalam satuan asli dilaporkan sebagai pelengkap.

1. **Model mana yang paling akurat?** Sebuah model disebut terbaik hanya bila skornya terendah dan selisihnya dengan peringkat kedua nyata.
   Kalau tidak nyata, keduanya disebut setara.
2. **Apakah tetangga di arah angin membantu?** S4 dibandingkan dengan S0 pada regresi linier, GRU, dan XGBoost.
3. **Strategi pelatihan ulang mana yang layak dipakai?** Tiap strategi dibandingkan dengan R0, beserta jumlah contoh yang dilatih. KONTROL-1 menunjukkan
   apakah perbaikannya berasal dari data baru.
4. **Apakah hasilnya merata?** Skor dihitung per musim, bulan, wilayah, jam, dan tahun.
5. **Seberapa baik hujan terdeteksi?** Hujan berarti sedikitnya 1 mm/jam. CSI, POD, dan FAR dihitung dengan ambang tebakan 1 mm dan dengan ambang
   yang dipilih pada 2024.

**Uji statistik.** Diebold–Mariano dua sisi dengan koreksi Harvey pada rata-rata galat harian semua wilayah, taraf 5%, dikoreksi Benjamini–Hochberg untuk
semua pasangan dalam satu tabel. Strategi pelatihan ulang diuji pada galat mingguan. Sebagai pemeriksaan, uji antarmodel diulang dengan blok mingguan karena
galat beberapa hari berturut-turut bisa saling mirip.

## Yang sudah diketahui sebelumnya

- Hasil GRU, LSTM, dan regresi linier pada 2025 sampai 7 Oktober 2026 pernah dihitung dari pelatihan di Kaggle ([dm_tests.csv](dm_tests.csv)). Angkanya
  dipakai untuk memeriksa apakah pelatihan di sini memberi hasil yang mirip.
- Model GRU yang berjalan di pipeline realtime pernah dinilai pada 13 Oktober – 23 Desember 2026 ([masukan_realtime.md](masukan_realtime.md)). Model itu
  tidak dipakai di uji ini.
- XGBoost, TCN, SARIMA, dan klimatologi belum pernah dinilai pada data uji.

## Catatan tambahan, 26 Desember 2026

Ditulis setelah data 2017–2024 diperiksa, tetapi masih sebelum data 2025–2026 diunduh.

- **XGBoost.** Laju belajarnya 0,1 seperti pada seleksi, dan latihannya berhenti bila galat 2024 tidak turun selama 15 pohon. Batas pohonnya 2.000, karena
  dengan data penuh model jam ke-1 masih membaik saat mencapai 1.000 pohon (di data sampel rata-ratanya 122). Laju 0,3 sempat dicoba pada data
  2024 untuk menghemat waktu, tetapi galat kuadratnya lebih tinggi 3,4% di jam ke-6 dan 1,7% di jam ke-24, jadi tidak dipakai.
- **Suhu.** Sejak 16 Desember 2026 Open-Meteo mengoreksi suhu dan titik embun ke ketinggian wilayah. Semua tahun di uji ini diunduh sesudah tanggal itu, jadi
  aturannya sama. Data di Kaggle diunduh sebelumnya, sehingga suhunya berbeda tetap per wilayah, sampai 0,6 °C ([koreksi_suhu.csv](../config/koreksi_suhu.csv)).
  Variabel lain sama persis.
