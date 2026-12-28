# Seleksi metode pada data sampel

Tujuannya memilih pembanding mana yang layak dijalankan penuh di Kaggle. Angka di sini bukan hasil akhir skripsi.
Tabel lengkap ada di [seleksi_tabel.md](seleksi_tabel.md).
Hasil akhirnya, dengan data penuh dan diuji pada 2025–2026, ada di [uji_penuh.md](uji_penuh.md).

## Rancangan

| | |
|---|---|
| Data latih | 247.840 sampel dari potongan acak 2017–2022, 40 kabupaten/kota |
| Pemilihan setelan | 2023 (2–3 setelan per model, lalu 2 seed) |
| Penilaian | 2024 penuh, waktu terbit tiap 7 jam |
| Tidak disentuh | 2025 dan sesudahnya, disimpan untuk uji akhir |
| Ukuran utama | MAE dibanding pembanding naif terbaik, rata-rata 4 variabel × 4 kelompok horizon |
| Uji statistik | Diebold–Mariano pada galat harian (model) dan mingguan (strategi), FDR 5% |

Aturan lolos ditetapkan sebelum hasil dilihat. Model lolos bila selisihnya paling jauh 2% dari yang terbaik, atau paling akurat
di salah satu variabel/horizon dengan selisih minimal 1%. Strategi lolos bila lebih baik dari R0 secara signifikan dan tidak ada
strategi lain yang sekaligus lebih akurat dan lebih murah.

## 1. Model

| Model | Galat vs naif terbaik | Terhadap regresi linier |
|---|---|---|
| XGBoost | −15,2% | lebih baik |
| Regresi linier (S4) | −10,3% | – |
| NLinear | −8,8% | lebih buruk |
| GRU + bobot nilai terakhir | −8,6% | lebih buruk |
| TCN | −7,9% | lebih buruk |
| DLinear | −7,2% | lebih buruk |
| GRU (S4) | −6,2% | lebih buruk |
| GNN arah angin (S4) | −5,9% | lebih buruk |
| CNN-GRU, Transformer | −5,7%, −5,6% | lebih buruk |
| CNN-LSTM | −4,3% | lebih buruk |
| LSTM (S4) | −1,8% | lebih buruk |
| LSTM seq2seq | +0,6% | lebih buruk |

SARIMA diuji terpisah di 4 lokasi karena lambat. Pada baris yang sama hasilnya −10,1%, di antara XGBoost (−14,5%) dan regresi
linier (−8,9%).

**Peringkat jaringan saraf belum bisa dipegang.** Galat GRU turun dari +3,3% ke −2,7% lalu −6,8% ketika data latih dinaikkan dari
25% ke 50% lalu 100% sampel (seed 0). Regresi linier sudah mentok (−9,4%, −10,5%, −10,6%). Pada pelatihan penuh yang sudah ada
([dm_tests.csv](dm_tests.csv)), GRU S4 justru lebih baik dari regresi linier S4 di 9 dari 16 uji, dan kalah di 3 uji yang semuanya 1 jam
ke depan. Jadi GRU, LSTM, dan TCN tetap perlu diuji dengan data penuh.

## 2. Apakah hanya bagus di musim tertentu?

![Per musim](figures/seleksi_musim.png)

Tidak. XGBoost, regresi linier, TCN, dan GRU mengalahkan pembanding naif di keempat musim. Keunggulan XGBoost justru paling kecil di
musim hujan (−12,4%) dan paling besar di kemarau (−16,6%). Yang benar-benar melemah di musim hujan adalah NLinear dan DLinear,
yang hanya melihat riwayat satu variabel.

Galat XGBoost dalam satuan asli:

| | Hujan (Des–Feb) | Mar–Mei | Kemarau (Jun–Agu) | Sep–Nov |
|---|---|---|---|---|
| Suhu (°C) | 0,62 | 0,57 | 0,59 | 0,64 |
| Kelembapan (poin) | 3,5 | 3,3 | 3,7 | 4,0 |
| Awan (poin) | 8,9 | 18,4 | 25,5 | 18,8 |
| Hujan (mm/jam) | 0,53 | 0,33 | 0,09 | 0,26 |

- **Suhu dan kelembapan** stabil sepanjang tahun.
- **Awan** tampak mudah di musim hujan karena langit hampir selalu tertutup (rata-rata 93%). Di musim itu semua model yang dilatih
  masih kalah dari pembanding naif. Awan adalah variabel terlemah sepanjang tahun.
- **Hujan** galatnya kecil di kemarau karena memang jarang hujan, bukan karena modelnya lebih pintar.
- **Bulan terlemah** XGBoost adalah Desember (−8,0%) dan bulan terkuatnya Juli (−17,5%). GRU sempat kalah dari pembanding naif di Agustus (+1,7%).
- **Jam tersulit** adalah siang sampai sore (12.00–15.00 WIB) untuk suhu, kelembapan, dan hujan.
- **Wilayah:** XGBoost merata, dari −13,7% di pegunungan sampai −16,2% di pedalaman rendah.

![Per bulan](figures/seleksi_bulan.png)

## 3. Deteksi hujan

Dengan ambang 1 mm/jam, model hanya menangkap sekitar 1 dari 10 jam hujan. Skor CSI XGBoost 0,09, lebih rendah daripada sekadar
memakai nilai 24 jam lalu (0,15). Penyebabnya, loss MSE membuat prediksi hujan terlalu halus.

Bila hujan dinyatakan sejak prediksi mencapai sekitar 0,45 mm, CSI XGBoost naik ke 0,23 dan jam hujan yang tertangkap menjadi 46%.
Biayanya, 69% peringatannya meleset. Ambang dipilih di hari ganjil dan dinilai di hari genap. Sesudah ambang disetel, hampir semua model setara
(0,23), dengan 0,25 di musim hujan dan 0,10 di kemarau.

## 4. Strategi pelatihan ulang (GRU S4)

![Biaya dan ketepatan](figures/seleksi_retrain_biaya.png)

| Strategi | Perubahan galat vs R0 | Pembaruan setahun | Biaya (juta sampel) |
|---|---|---|---|
| R2R tiap minggu | −3,6% | 53 | 1,38 |
| R2R tiap 2 minggu | −3,0% | 26 | 0,68 |
| R1 tiap 4 minggu, jendela 52 minggu | −2,9% | 13 | 1,95 |
| ONLINE (harian, langkah kecil) | −2,8% | 365 | 0,35 |
| R4 tiap minggu | −2,6% | 11–12 diterima | 1,35 |
| R2R tiap 4 minggu | −2,4% | 13 | 0,34 |
| EWC tiap 4 minggu | −2,0% | 13 | 0,34 |
| DRIFT, COST | −1,6% | 8 | 0,21 |
| R1 tiap minggu, semua data | −0,6% | 53 | 7,95 |
| R2 tiap minggu (tanpa data lama) | −0,2%, tidak signifikan | 53 | 1,38 |
| R3 | +0,2%, tidak signifikan | 11–12 | 0,30 |
| **Kontrol: latihan tambahan dengan data lama saja** | −0,3%, tidak signifikan | 53 | 1,38 |

- **Manfaatnya berasal dari data baru.** Kontrol dengan jumlah langkah yang sama tetapi tanpa data baru tidak membaik.
- **Data lama tetap perlu dicampurkan.** Fine-tune data baru saja (R2) hampir tidak berguna, sedangkan R2R dengan data lama paling baik.
- **Manfaatnya ada di semua musim.** Yang terbesar pada September–November, saat peralihan ke musim hujan (R2R mingguan −4,7%).
- **Berlaku juga untuk XGBoost, tetapi lebih kecil.** Dilatih ulang tiap triwulan dengan semua data, hasilnya membaik dari −14,5% ke
  −15,5%. Dengan jendela 52 minggu saja justru memburuk ke −13,3%.

## 5. Usulan untuk pelatihan penuh

| Bagian | Dijalankan penuh | Alasan |
|---|---|---|
| Baseline | Nilai terakhir, nilai 24 jam lalu, klimatologi, regresi linier | Batas minimum yang harus dikalahkan |
| Model utama | LSTM, GRU | Fokus skripsi |
| Pembanding | XGBoost, TCN | Lolos seleksi; TCN masih membaik dengan data lebih banyak |
| Pembanding terbatas | SARIMA di 4 lokasi | Pembanding statistik klasik yang kuat |
| Strategi | R0, R2R (1 dan 4 minggu), R4, ONLINE, R1 jendela geser, kontrol | Mewakili pilihan akurat, murah, dan aman |

DLinear, NLinear, seq2seq, CNN-LSTM, CNN-GRU, dan Transformer cukup dilaporkan sebagai hasil seleksi. GNN tanpa fitur spasial sebenarnya lolos aturan,
tetapi hanya karena unggul tipis di satu sel (hujan 7–12 jam), jadi disarankan sebagai cadangan.

## Batasan

- Data latih sampel jauh lebih kecil daripada data penuh, sehingga merugikan jaringan saraf dan kemungkinan membesarkan manfaat pelatihan ulang.
- Penilaian hanya satu tahun. "Musim hujan" di sini adalah Januari, Februari, dan Desember 2024, jadi bukan satu musim yang utuh.
- Targetnya data model IFS, bukan pengamatan stasiun, dan masukannya data final. Hasil 1 jam ke depan akan lebih buruk saat live
  (lihat [masukan_realtime.md](masukan_realtime.md)).
- COST dan ENS adalah versi sederhana dari gagasan di artikelnya. FSNet tidak dijalankan; keluarga metode daring diwakili ONLINE dan ENS.
- R1 dibatasi 3 epoch × 50 ribu sampel per pelatihan, sehingga mungkin belum mencapai hasil terbaiknya.
- Suhu dan titik embun 2023–2024 sudah dikoreksi Open-Meteo ke ketinggian wilayah, sedangkan data latih 2017–2022 belum. Bedanya tetap per
  wilayah, rata-rata 0,16 °C dan paling besar 0,6 °C ([koreksi_suhu.csv](../config/koreksi_suhu.csv)). Setelah aturannya disamakan dan model dinilai
  ulang, skor bergeser paling banyak 0,1 poin untuk model yang dilatih dan urutannya tetap. Uji penuh memakai satu aturan untuk semua tahun.
