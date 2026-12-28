# Hasil uji penuh 2025–2026

Model dilatih dengan data 2017–2023, setelannya dipilih pada 2024, lalu dinilai pada 688.360 prakiraan: 40 kabupaten/kota, terbit tiap jam,
1 Januari 2025 sampai 19 Desember 2026. Aturan penilaiannya ditulis sebelum hasilnya terlihat ([rancangan](uji_penuh_rancangan.md)).
Tabel lengkapnya ada di [uji_penuh_tabel.md](uji_penuh_tabel.md).

## Jawaban singkat

1. **XGBoost paling akurat.** Galatnya 17,7% lebih kecil daripada pembanding naif terbaik. GRU, jaringan saraf terbaik, 13,5%. Selisih XGBoost dengan
   semua model lain nyata.
2. **Cuaca tetangga di arah datangnya angin membantu.** Galat turun 2,0% pada XGBoost, 1,2% pada regresi linier, dan 0,6% pada GRU.
3. **Pelatihan ulang menambah sedikit.** Pada GRU galatnya turun 1,4% dengan R4 tiap minggu, atau 1,2% dengan R2R tiap 4 minggu. Keduanya tidak berbeda
   nyata, sedangkan R2R tiap 4 minggu 3,5 kali lebih murah.
4. **Hasilnya merata.** XGBoost paling akurat di ke-40 wilayah, ke-24 bulan, dan ke-24 jam terbit.
5. **Hujan masih lemah.** Dengan ambang yang disetel, 48% jam hujan tertangkap, tetapi 69% peringatannya salah.

Dua hal lain perlu disebut di skripsi:

- **Sumber datanya berubah.** Model IFS milik ECMWF diperbarui pada 12 Mei 2026, di tengah masa uji (bagian 7).
- **Ada pembanding yang terlewat.** Tebakan "selalu tidak hujan" tidak ada di rancangan. Kalau ikut dihitung, keunggulan XGBoost menjadi 15,0%, dan urutan
  modelnya tetap (bagian 12).

## 1. Model mana yang paling akurat?

| Model | Galat vs naif terbaik | Tiap seed | Galat XGBoost lebih kecil |
|---|---|---|---|
| **XGBoost** | **−17,7%** | −17,7; −17,7 | – |
| GRU | −13,5% | −13,2; −14,0; −13,2 | 4,9% |
| TCN | −13,1% | −13,6; −12,9; −12,7 | 5,3% |
| LSTM | −12,3% | −12,8; −11,3; −12,9 | 6,2% |
| Regresi linier | −12,0% | −12,5; −11,5; −12,1 | 6,5% |
| Nilai 24 jam lalu | +23,5% | – | 33,4% |
| Klimatologi | +26,5% | – | 35,0% |
| Nilai terakhir | +86,0% | – | 55,7% |

Semua model yang dilatih di tabel ini memakai cuaca tetangga (S4). Galat adalah MAE yang dibagi MAE pembanding naif terbaik di 16 sel (4 variabel ×
jam ke-1, 2–6, 7–12, 13–24), lalu dirata-rata.

- **XGBoost memenuhi syarat "terbaik" di rancangan.** Skornya terendah dan selisihnya dengan peringkat kedua nyata, baik pada uji harian maupun
  mingguan. Urutan model yang dilatih juga sama bila yang dipakai RMSE.
- **Urutan GRU, TCN, LSTM, dan regresi linier jangan ditonjolkan.** Selisih GRU dan TCN nyata menurut uji Diebold–Mariano, tetapi hanya 0,4 poin, lebih kecil
  daripada beda antar-seed (0,5 poin). Uji itu memperhitungkan goyangan antarhari, tidak memperhitungkan goyangan antar-latihan.
- **GRU lebih baik daripada LSTM dan regresi linier**, dengan selisih 1,3% dan 1,7%. Seed terburuk GRU pun masih di atas seed terbaik keduanya.

MAE dalam satuan asli:

| | | 1 jam | 2–6 jam | 7–12 jam | 13–24 jam |
|---|---|---|---|---|---|
| Suhu (°C) | XGBoost | 0,32 | 0,56 | 0,68 | 0,72 |
| | GRU | 0,42 | 0,63 | 0,72 | 0,75 |
| | Naif terbaik | 0,71 | 0,82 | 0,82 | 0,82 |
| Kelembapan (poin) | XGBoost | 2,0 | 3,6 | 4,4 | 4,6 |
| | GRU | 2,4 | 3,9 | 4,5 | 4,7 |
| | Naif terbaik | 3,3 | 5,3 | 5,3 | 5,3 |
| Awan (poin) | XGBoost | 9,8 | 16,5 | 19,8 | 21,2 |
| | GRU | 10,5 | 16,8 | 20,0 | 21,2 |
| | Naif terbaik | 9,7 | 17,3 | 22,1 | 22,9 |
| Hujan (mm/jam) | XGBoost | 0,231 | 0,289 | 0,304 | 0,308 |
| | GRU | 0,249 | 0,290 | 0,303 | 0,306 |
| | Naif terbaik | 0,314 | 0,318 | 0,318 | 0,318 |

![Galat menurut jam ke depan](figures/uji_penuh_jam_ke_depan.png)

- **Keunggulan XGBoost terbesar di jam-jam pertama**, terutama suhu dan kelembapan. Untuk 13–24 jam ke depan beda suhunya tinggal 0,03 °C.
- **Tidak semua sel dimenangkan XGBoost.** Ia terbaik di 11 dari 16 sel. TCN lebih akurat untuk awan 13–24 jam, dan GRU untuk hujan 13–24 jam. Pada hujan
  2–12 jam dan awan 7–12 jam, selisih dua model teratas tidak nyata.
- **Awan 1 jam ke depan belum terkalahkan.** Menyalin nilai terakhir masih sedikit lebih baik daripada semua model.
- **MAE hujan punya catatan.** Sesudah jam pertama, tebakan "selalu tidak hujan" (0,283) malah lebih kecil daripada semua model. Alasannya di bagian 12.

## 2. Apakah cuaca tetangga membantu?

Ya, pada ketiga model yang diuji (semuanya nyata).

| Model | Perubahan galat, dengan tetangga (S4) dibanding tanpa (S0) |
|---|---|
| XGBoost | −2,0% |
| Regresi linier | −1,2% |
| GRU | −0,6% |

- **Paling terasa pada awan** 1 jam ke depan: −4,9% di XGBoost dan −4,0% di GRU. Pada XGBoost, tetangga membantu di 15 dari 16 sel.
- **Pada GRU manfaatnya campuran.** Awan dan hujan membaik, tetapi suhu 1 jam ke depan memburuk 3,7% dan kelembapan 2,6%. Selisih totalnya juga hanya sebesar
  goyangan antar-seed, jadi sebut manfaatnya kecil.

## 3. Apakah hasilnya merata?

![Per musim](figures/uji_penuh_musim.png)

| | Hujan (Des–Feb) | Mar–Mei | Kemarau (Jun–Agu) | Sep–Nov |
|---|---|---|---|---|
| XGBoost | −15,6% | −16,7% | −19,5% | −17,8% |
| GRU | −12,0% | −13,3% | −14,2% | −13,0% |
| Regresi linier | −10,8% | −11,8% | −12,3% | −11,9% |

- **Musim:** semua model yang dilatih mengalahkan pembanding naif di keempat musim. Pada model yang memakai cuaca tetangga, keunggulannya paling kecil di
  musim hujan dan paling besar di kemarau.
- **Awan di musim hujan** adalah pengecualian. Langit tertutup rata-rata 94%, sehingga pembanding naif sulit dikalahkan. XGBoost setara (+0,5%), sedangkan
  GRU 9,6% dan regresi linier 11,4% lebih buruk.
- **Bulan:** XGBoost paling lemah pada Februari 2026 (−10,4%) dan paling kuat pada Agustus 2025 dan Agustus 2026 (−19,2%).
- **Wilayah:** dari −14,5% di Cilacap sampai −19,8% di Klaten.
- **Jam terbit:** dari −10,0% untuk prakiraan pukul 00.00 WIB sampai −22,2% untuk pukul 16.00 WIB.
- **Jam yang paling sulit ditebak** adalah siang sampai sore. Untuk pukul 14.00 WIB, suhu XGBoost meleset 1,07 °C, dua kali lipat malam hari (0,48 °C).
- **Tahun:** XGBoost −17,2% pada 2025 dan −18,0% pada 2026. GRU tetap (−13,4% dan −13,3%), sedangkan regresi linier membaik (−11,3% ke −12,6%). Sejak Juli 2026
  GRU dan regresi linier hampir sama (bagian 7).

![Per wilayah](figures/uji_penuh_wilayah.png)

![Per bulan](figures/uji_penuh_bulan.png)

## 4. Seberapa baik hujan terdeteksi?

Hujan berarti sedikitnya 1 mm dalam satu jam.

| | Ambang tebakan | Tertangkap (POD) | Peringatan salah (FAR) | CSI |
|---|---|---|---|---|
| XGBoost | 1 mm | 13% | 52% | 0,12 |
| Nilai 24 jam lalu | 1 mm | 24% | 76% | 0,14 |
| XGBoost | 0,45 mm | 48% | 69% | 0,23 |
| GRU | 0,47 mm | 45% | 68% | 0,23 |
| Regresi linier | 0,43 mm | 46% | 71% | 0,22 |
| Nilai 24 jam lalu | 0,20 mm | 44% | 81% | 0,15 |

- **Ambang harus disetel.** Pada ambang 1 mm XGBoost kalah dari sekadar menyalin nilai kemarin. Dengan ambang yang dipilih pada 2024 (0,45 mm), CSI-nya naik dua
  kali lipat dan melampaui nilai kemarin.
- **Untuk hujan, pilihan modelnya hampir tidak berpengaruh.** Setelah ambang disetel, CSI semua model yang dilatih 0,21–0,23.
- **Paling lemah di kemarau** (CSI XGBoost 0,11, musim lain 0,22–0,25), saat hujan hanya terjadi di 2% jam.
- **Hujan deras tidak tertebak.** Dari kejadian 5 mm/jam atau lebih, XGBoost hanya menebak sederas itu pada 0,4%.

## 5. SARIMA

Karena lambat, SARIMA hanya dinilai di 4 wilayah (3.280 prakiraan). Semua model dibandingkan pada baris yang sama.

| Model | Galat vs naif terbaik | Dibanding SARIMA |
|---|---|---|
| XGBoost | −17,0% | lebih baik |
| GRU | −12,5% | lebih baik |
| TCN | −12,4% | lebih baik |
| LSTM | −11,0% | tidak berbeda nyata |
| Regresi linier | −10,9% | tidak berbeda nyata |
| SARIMA | −10,1% | – |

## 6. Strategi pelatihan ulang mana yang layak?

Simulasi 103 minggu pada GRU S4, rata-rata 3 seed. R0 adalah model yang tidak pernah dilatih ulang.

| Strategi | Galat vs R0 | Galat vs kontrol | Minggu terburuk | Pembaruan | Biaya (juta contoh) |
|---|---|---|---|---|---|
| R4 tiap minggu | −1,4% * | −0,9% * | +3,3% | 21 dari 103 diterima | 9,3 |
| R2R tiap 4 minggu | −1,2% * | −0,7% * | +10,0% | 25 | 2,6 |
| R2R tiap minggu | −0,9% * | −0,4% | +7,6% | 103 | 10,9 |
| Kontrol: latihan tambahan dengan data lama saja | −0,4% * | – | +2,2% | 103 | 10,9 |
| ONLINE (harian, langkah kecil) | 0,0% | +0,4% | +14,6% | 718 | 0,7 |
| R1 tiap 4 minggu, jendela 52 minggu | +3,6% * | +4,1% * | +23,3% | 25 | 15,0 |

\* = nyata (Diebold–Mariano mingguan, FDR 5%).

![Biaya dan ketepatan](figures/uji_penuh_retrain_biaya.png)

- **Yang layak dipakai R4 tiap minggu atau R2R tiap 4 minggu.** Ketepatannya tidak berbeda nyata. R4 lebih aman karena model baru yang lebih buruk ditolak.
  R2R tiap 4 minggu lebih murah.
- **Manfaatnya kecil dalam satuan asli.** Dengan R4, MAE suhu GRU turun dari 0,70 ke 0,69 °C.
- **Sekitar sepertiga perbaikannya bukan dari data baru.** Kontrol, yang hanya mengulang data lama, juga membaik 0,4%. R4 dan R2R tiap 4 minggu nyata lebih baik
  daripada kontrol. R2R tiap minggu, yang jumlah latihannya persis sama dengan kontrol, tidak.
- **Lebih sering tidak berarti lebih baik.** R2R tiap minggu empat kali lebih mahal daripada tiap 4 minggu, tanpa hasil yang lebih baik.
- **Setahun data tidak menggantikan tujuh tahun.** R1 yang dilatih dari nol dengan 52 minggu terakhir memburuk di semua musim. Jatah latihannya dibatasi 3 × 200
  ribu contoh, jadi ini belum tentu berlaku untuk R1 dengan jatah penuh.
- **Manfaatnya berubah-ubah menurut waktu.** Yang terbesar pada paruh kedua 2026 (−2,4% sampai −2,5% untuk R4 dan R2R). Pada paruh kedua 2025 tidak ada yang nyata
  lebih baik dari R0, kecuali kontrol. Penjelasannya ada di bagian 7.

![Menurut waktu](figures/uji_penuh_retrain_waktu.png)

**Tambahan, tidak ada di rancangan: apakah pelatihan ulang bisa mengejar XGBoost?** Belum. XGBoost yang tidak pernah dilatih ulang masih 1,2% lebih akurat daripada
GRU dengan R4 (nyata; MAE semua jam ke depan). Keunggulannya di suhu (4,3%) dan kelembapan (1,7%). Untuk awan, GRU yang dilatih ulang justru 1,6% lebih akurat.

## 7. Sumber datanya berubah di tengah masa uji

Bagian ini tambahan, tidak ada di rancangan.

Pada 12 Mei 2026 ECMWF memperbarui IFS ke siklus 50r1
([Haiden dkk., 2026](https://www.ecmwf.int/sites/default/files/elibrary/092026/81748-evaluation-of-ecmwf-forecasts.pdf)). Perubahannya mencakup cara IFS menghitung
konveksi dan mikrofisika awan ([Polichtchouk dkk., 2025](https://doi.org/10.21957/ea40-q144)). Open-Meteo memakai siklus itu sejak
[tanggal yang sama](https://open-meteo.com/en/docs/single-runs-api). Karena masukan dan jawaban WhoCry berasal dari IFS, keduanya ikut berubah.

| Juni–September | 2019 | 2023 | 2026 |
|---|---|---|---|
| Hujan (mm/hari) | 0,5 | 1,2 | 0,7 |
| Radiasi matahari (W/m²) | 242 | 238 | 245 |
| Awan (%) | 54 | 55 | **40** |
| Awan tinggi (%) | 41 | 40 | **26** |

Hujan dan radiasi kemarau 2026 mirip kemarau kering 2019 dan 2023, tetapi awannya 14–15 poin lebih sedikit, terendah dari sepuluh tahun data. Penyebabnya
belum bisa dipastikan, karena pada saat yang sama terjadi El Niño kuat (juga disebut di Haiden dkk.).

Pengaruhnya pada hasil, dibandingkan pada tanggal yang sama (12 Mei – 19 Desember):

| | 2025 | 2026 |
|---|---|---|
| XGBoost, terhadap naif | −17,5% | −18,3% |
| Regresi linier, terhadap naif | −11,1% | −12,4% |
| TCN, terhadap naif | −13,1% | −13,2% |
| GRU, terhadap naif | −13,7% | −12,7% |
| LSTM, terhadap naif | −12,8% | −11,3% |
| GRU dengan R4 tiap minggu, terhadap R0 | −0,4% * | −1,9% * |
| GRU dengan R2R tiap 4 minggu, terhadap R0 | −0,2% | −2,0% * |

- **GRU dan LSTM melemah, XGBoost dan regresi linier tidak.**
- **Pelatihan ulang hampir tidak berguna pada 2025, tetapi menurunkan galat sekitar 2% pada 2026.** Ini sejalan dengan gagasan bahwa pelatihan ulang berguna saat
  datanya bergeser. Belum membuktikannya, karena manfaat yang nyata juga muncul pada paruh pertama 2025 (−1,3% sampai −1,5%).

## 8. Dibanding seleksi pada data sampel

| | Seleksi (sampel, 2024) | Uji penuh (2025–2026) |
|---|---|---|
| XGBoost | −15,2% | −17,7% |
| GRU | −6,2% | −13,5% |
| TCN | −7,9% | −13,1% |
| LSTM | −1,8% | −12,3% |
| Regresi linier | −10,3% | −12,0% |
| R2R tiap minggu, terhadap R0 | −3,6% | −0,9% |
| R1 jendela 52 minggu, terhadap R0 | −2,9% | +3,6% |

- **XGBoost tetap pertama, tetapi urutan di bawahnya berubah.** Dengan data penuh, GRU, TCN, dan LSTM menyusul regresi linier. Dugaan pada seleksi benar:
  data sampel merugikan jaringan saraf.
- **Manfaat pelatihan ulang menyusut.** Model yang hanya melihat data sampel terbantu banyak oleh data baru. Model yang sudah melihat tujuh tahun penuh hanya
  terbantu sedikit.

Tahun ujinya berbeda, jadi bandingkan urutannya, jangan angkanya.

## 9. Biaya

| | XGBoost S4 | GRU S4 |
|---|---|---|
| Isi | 96 model, 30.476 pohon | 1 jaringan, 77.280 bobot |
| Ukuran berkas | 140 MB | 0,3 MB |
| Waktu latih di laptop (CPU, 4–6 utas, tiga proses bersamaan) | 4 jam 42 menit | 41 menit |
| Waktu menebak 1,04 juta prakiraan | sekitar 4 menit | sekitar 1 menit |

GRU cukup kecil untuk dihitung di HP. XGBoost sebesar ini lebih cocok dijalankan di server, lalu HP mengunduh hasilnya.

## 10. Pemeriksaan

- Data uji lengkap: 40 wilayah, tanpa jam kosong. Jawaban yang dipakai menilai dicocokkan dengan data mentah pada 400 prakiraan acak.
- Galat GRU, LSTM, dan regresi linier dibandingkan dengan pelatihan lama di Kaggle pada rentang yang sama: 80 angka, semuanya dalam ±3%.
- R0 di simulasi pelatihan ulang menghasilkan galat yang sama dengan prediksi GRU yang dinilai terpisah.
- Pada 28 Desember 2026 semua rata-rata galat dihitung ulang dengan ketelitian ganda. Hanya digit terakhir beberapa angka yang bergeser, dan tidak ada kesimpulan
  yang berubah.
- Tidak ada data masa depan yang bocor. Semua jam sesudah waktu terbit dirusak pada 40 waktu terbit acak, lalu masukannya dihitung ulang: masukan XGBoost dan GRU
  tetap sama persis. Tes tetapnya ada di `tests/test_features.py`.
- Model XGBoost bisa dibuat ulang sama persis, asalkan jumlah utasnya sama. Pustakanya mengacak baris menurut jumlah utas: jam ke-1 dan ke-3 dilatih dengan 4 utas, dan jam
  lain yang diperiksa (2, 6, 9, 12, 18, 24) dengan 6 utas. Jumlah utas yang lain menghasilkan model yang sedikit berbeda.

## 11. Penyimpangan dari rancangan

Tidak ada aturan yang diubah. Yang ditambahkan setelah hasil terlihat: skor tiap seed, uji antar-strategi dan per setengah tahun, perbandingan XGBoost dengan GRU
yang dilatih ulang, dan bagian 7, 12, dan 13. Perlakukan semuanya sebagai pengamatan tambahan, tidak sekuat jawaban lima pertanyaan utama.

## 12. Pembanding "selalu tidak hujan"

Bagian ini tambahan, tidak ada di rancangan.

Rancangan melewatkan tebakan paling sederhana untuk hujan, yaitu selalu 0 mm. Padahal 68% jam di masa uji memang tanpa hujan.

| Hujan (mm/jam) | | 1 jam | 2–6 jam | 7–12 jam | 13–24 jam |
|---|---|---|---|---|---|
| MAE | Selalu 0 mm | 0,283 | 0,283 | 0,283 | 0,283 |
| | XGBoost | 0,231 | 0,289 | 0,304 | 0,308 |
| | GRU | 0,249 | 0,290 | 0,303 | 0,306 |
| RMSE | Selalu 0 mm | 1,086 | 1,086 | 1,086 | 1,086 |
| | XGBoost | 0,830 | 0,962 | 0,986 | 0,992 |
| | GRU | 0,879 | 0,971 | 0,990 | 0,996 |

- **Menurut MAE, semua model kalah sesudah jam pertama.** XGBoost 2–9% lebih buruk daripada selalu 0 mm, dan selisihnya nyata. Pada jam pertama XGBoost 18% lebih
  baik.
- **Penyebabnya cara MAE menilai.** MAE terkecil dicapai dengan menebak nilai tengah. Karena 68% jam kering, nilai tengah hujan per jam adalah 0. Model dilatih
  dengan galat kuadrat, jadi tebakannya cenderung ke rata-rata.
- **Menurut RMSE, semua model menang di semua jam.** Tebakan selalu 0 mm juga tidak pernah menangkap hujan, jadi CSI-nya 0.

Skor keseluruhan bila tebakan itu ikut menjadi pembanding naif:

| Model | Skor resmi | Dengan selalu 0 mm | Tanpa variabel hujan |
|---|---|---|---|
| XGBoost | −17,7% | −15,0% | −20,0% |
| GRU | −13,5% | −10,8% | −14,8% |
| TCN | −13,1% | −10,3% | −14,5% |
| LSTM | −12,3% | −9,5% | −13,5% |
| Regresi linier | −12,0% | −9,2% | −14,2% |

- **Kesimpulannya tetap.** Urutan model sama dan selisih XGBoost dengan semua model lain masih nyata. Skor menurut RMSE tidak berubah, karena klimatologi lebih baik
  daripada selalu 0 mm.
- **Cara menuliskannya:** skor utama tetap −17,7%, karena aturannya ditetapkan sebelum hasil terlihat. Sebutkan −15,0% di sampingnya. Untuk hujan, bahas RMSE dan
  CSI, jangan MAE saja.

## 13. Uji rekayasa fitur dari penelitian lain

Bagian ini tambahan, dikerjakan pada 28 Desember 2026. Data 2025–2026 tidak dipakai.

[Widoyono dkk. (2026)](https://doi.org/10.24014/ijaidm.v9i1.39110) juga memakai XGBoost dan data Open-Meteo untuk hujan per jam. Menurut data lampirannya, fiturnya
nilai sekarang dan 1, 3, serta 6 jam sebelumnya, ditambah nilai terkecil, rata-rata, dan terbesar selama 3, 6, dan 12 jam terakhir. Fitur itu lalu disaring, antara
lain dengan SHAP. Pertanyaannya: apakah cara itu memperbaiki XGBoost WhoCry?

- **Data:** 420.320 contoh dari 2017–2022 untuk latihan, 2023 untuk menghentikan latihan, dan 69.920 prakiraan di 2024 untuk penilaian.
- **Kasus:** 14, yaitu suhu, kelembapan, dan awan untuk 1, 6, dan 24 jam ke depan, serta hujan untuk 1, 3, 6, 12, dan 24 jam ke depan.
- **Fitur gabungan** dibuat lebih luas daripada resep mereka: semua variabel, juga dari wilayah tetangga, dengan jendela sampai 24 jam.

Perubahan galat terhadap XGBoost yang sekarang, dengan bobot sama untuk keempat variabel:

| Yang dicoba | Jumlah fitur | MAE | RMSE |
|---|---|---|---|
| Fitur gabungan disaring SHAP, setelan WhoCry | 131 dari 625 | −0,26% * | −0,25% * |
| Fitur WhoCry disaring SHAP, setelan WhoCry | 56 dari 131 | −0,27% * | −0,12% * |
| Fitur WhoCry disaring SHAP, setelan WhoCry | 20 dari 131 | +0,70% * | +1,22% * |
| Fitur WhoCry, setelan mereka (100 pohon) | 131 | +5,88% * | +0,82% * |
| Fitur mereka ditambah waktu dan letak, setelan mereka | 100 | +11,43% * | +5,65% * |

\* = nyata (Diebold–Mariano harian, 5%).

- **Fitur gabungan hanya membantu di jam-jam awal.** Untuk 1 jam ke depan, MAE turun 1,0% pada suhu, 1,6% pada kelembapan, dan 0,9% pada hujan. Untuk 24 jam ke
  depan perubahannya −0,4% sampai +0,5%.
- **Dengan seluruh contoh 2017–2022 (2,1 juta) polanya sama.** Pada empat kasus yang diulang, MAE berubah −1,0% sampai +0,3%.
- **Setelan mereka merugikan.** 100 pohon terlalu sedikit untuk suhu dan kelembapan (MAE naik 2,3% dan 1,8%). MAE hujan naik 20%, karena hujan dilatih dalam mm,
  bukan dalam skala log.
- **Kesimpulan: model tidak diganti.** Perbaikan 0,3% terlalu kecil untuk mengulang seluruh pelatihan. Menyaring fitur sampai 56 tidak merugikan, tetapi manfaatnya
  juga kecil.

Galat di artikel itu tidak bisa dibandingkan langsung dengan WhoCry. Mereka menaksir hujan pada jam yang sama di satu titik, sedangkan WhoCry meramal sampai 24 jam ke
depan. Skrip dan tabel lengkapnya ada di `outputs/uji_fitur/` di laptop ini, tidak ikut ke GitHub.

## Batasan

- **Jawabannya data model IFS, bukan alat ukur.** Selisih IFS dengan alat ukur dibahas di [validasi_stasiun.md](validasi_stasiun.md). Dinilai dengan alat ukur di dua bandara,
  XGBoost tetap nomor satu ([uji_lanjutan.md](uji_lanjutan.md), bagian 2).
- **Masukannya data final.** Dengan data yang benar-benar ada saat prediksi dibuat, galat XGBoost rata-rata 9,5% lebih besar dan GRU 7,3%. XGBoost tetap lebih baik daripada GRU,
  tetapi sendirian belum mengalahkan prakiraan ECMWF ([uji_lanjutan.md](uji_lanjutan.md), bagian 1).
- **Pelatihan ulang di laporan ini hanya diuji pada GRU.** XGBoost diuji terpisah: pembaruan tiap 3 bulan menurunkan galatnya 1,0% ([uji_lanjutan.md](uji_lanjutan.md), bagian 3).
- **Masa ujinya hanya dua tahun**, dan tujuh bulan terakhirnya memakai IFS yang sudah diperbarui (bagian 7).
- **Ulangan XGBoost sedikit:** 2 seed dengan tetangga dan 1 seed tanpa tetangga. Dua seed itu hampir sama (beda 0,02 poin).
- **Setelan yang dicoba terbatas:** kedalaman pohon untuk XGBoost dan 12 kombinasi untuk GRU dan LSTM. Panjang masukan selalu 24 jam.
