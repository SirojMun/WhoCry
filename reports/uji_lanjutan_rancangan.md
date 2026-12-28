# Rancangan uji lanjutan

Ditulis pada 28 Desember 2026, sebelum hasilnya terlihat. Aturan di bawah tidak diubah sesudahnya. Bila ada penyimpangan, penyimpangan itu
dicatat di laporan hasil.

Uji ini melengkapi [uji penuh](uji_penuh.md). Metode dan aturan penilaian di uji penuh tidak diubah. Ada tiga pertanyaan yang belum terjawab di sana:

1. Apakah WhoCry lebih akurat daripada prakiraan ECMWF sendiri, yang juga tersedia gratis?
2. Apakah urutan model tetap sama bila dinilai dengan alat ukur, bukan data ECMWF?
3. Apakah XGBoost perlu dilatih ulang, dan seberapa sering?

## Yang sudah diketahui sebelum rancangan ini ditulis

- **Percobaan kecil, 28 Desember 2026.** Prakiraan ECMWF dan prediksi uji penuh dibandingkan pada 24 waktu terbit (satu per bulan, 40 wilayah), dengan jeda 6 jam.
  Pada 19 waktu terbit yang jawabannya bukan dari prakiraan yang sama, skor MAE ECMWF −18,3% dan XGBoost −16,0% (tidak nyata), sedangkan skor RMSE −15,7% dan −22,1%.
- **Prediksi live GRU** pernah dibandingkan dengan bandara Semarang dan YIA pada Oktober–Desember 2026 ([validasi_stasiun.md](validasi_stasiun.md)).
- **Pelatihan ulang XGBoost tiap triwulan** pernah dicoba pada data sampel 2024: skornya dari −14,5% menjadi −15,5% ([seleksi_tabel.md](seleksi_tabel.md)).
- **Hujan di bandara Semarang, 2023–2024.** Arsip ECMWF hanya lemah hubungannya dengan hujan yang dilaporkan bandara pada jam yang sama (AUC 0,68).

## Istilah

- **Prakiraan ECMWF** = satu kali hitungan IFS 9 km yang dimulai pukul 00, 06, 12, atau 18 UTC. Jam mulainya disebut R.
- **Arsip ECMWF** = data yang selama ini dipakai sebagai masukan dan jawaban WhoCry. Isinya jam-jam pertama dari tiap prakiraan, disambung.
- **Masukan final** = arsip ECMWF seperti yang terlihat sekarang. Semua angka uji penuh memakai ini.
- **Masukan seperti live** = data yang benar-benar sudah ada saat prediksi dibuat. Jam-jam terakhirnya masih berasal dari prakiraan yang lebih lama.

## Uji 1. WhoCry lawan prakiraan ECMWF

**Data.** 261 prakiraan ECMWF dari Open-Meteo Single Runs API, tiap 66 jam sejak 2 Januari 2025 00 UTC sampai 18 Desember 2026 00 UTC, sehingga jam mulainya
bergantian. Jumlahnya dibatasi kuota gratis.

**Waktu terbit.** Prakiraan pukul 12 UTC pada 27 Desember 2026 baru tersedia 6 jam 35 menit kemudian. Karena itu satu prakiraan dipakai untuk waktu terbit R+7 sampai
R+12, yaitu selama prakiraan itu yang terbaru. Jumlahnya 261 × 6 jam terbit × 40 wilayah = 62.640 prakiraan, masing-masing 24 jam ke depan.

**Yang dibandingkan pada baris yang sama:**

| Kode | Isi |
|---|---|
| ECMWF | nilai prakiraan R untuk jam sasaran, tanpa diolah |
| XGBoost live, GRU live | model uji penuh, masukan seperti live: arsip sampai R+5, lalu prakiraan R untuk R+6 sampai jam terbit |
| XGBoost final, GRU final | prediksi uji penuh apa adanya |
| Gabungan | rata-rata 50:50 antara ECMWF dan XGBoost live. Bobotnya tidak disetel |
| Naif | nilai terakhir, 24 jam lalu, klimatologi, sama dengan uji penuh |

**Baris yang dikeluarkan.** Sampai 29 September 2025 arsip disambung tiap 12 jam, jadi sebagian jawabannya adalah prakiraan R itu sendiri dan galat ECMWF otomatis nol.
Pasangan seperti itu dikeluarkan untuk semua metode. Hasil tanpa pengecualian juga dilaporkan, begitu pula hasil khusus sejak 30 September 2025, saat arsip sudah
disambung tiap 6 jam seperti sekarang.

**Ukuran.** Skor MAE uji penuh (16 sel, terhadap naif terbaik) dan skor RMSE dengan rumus yang sama. Keduanya dilaporkan karena bisa berlawanan: prakiraan mentah
cenderung unggul di MAE, model yang dilatih dengan galat kuadrat cenderung unggul di RMSE. WhoCry disebut lebih baik (atau lebih buruk) daripada ECMWF hanya bila kedua
ukuran searah dan nyata. Kalau tidak, hasilnya disebut per ukuran.

**Pemeriksaan simulasi.** Selisih masukan seperti live dan final pada Oktober–Desember 2026 dibandingkan dengan selisih yang tercatat di sistem berjalan
([masukan_realtime.md](masukan_realtime.md)): suhu 0,52 °C, kelembapan 3,15, awan 12,9, hujan 0,25 mm.

## Uji 2. Lawan alat ukur bandara

**Data.** Laporan METAR bandara Ahmad Yani, Semarang (WAHS, 2023–2026), dan Yogyakarta International Airport (WAHI, sejak 28 Oktober 2025) dari Iowa Environmental
Mesonet: suhu, kelembapan, dan kode hujan. Solo, Cilacap, dan Adisutjipto tidak tersedia.

**Yang dibandingkan.** Semua model uji penuh (masukan final) di Kota Semarang dan Kulon Progo pada seluruh waktu terbit, ditambah:
- nilai alat ukur 24 jam sebelum jam sasaran (pembanding paling sederhana yang memakai alat ukur);
- arsip ECMWF, yaitu batas terbaik yang bisa dicapai model yang dilatih untuk menebaknya;
- ECMWF, XGBoost live, dan Gabungan pada waktu terbit Uji 1.

**Koreksi bias.** Satu titik alat ukur berbeda tetap dari kotak 9 km. Tiap prediksi dikurangi rata-rata selisih arsip ECMWF dan alat ukur pada jam yang sama selama N hari
terakhir sebelum prediksi dibuat. Koreksinya sama persis untuk semua sumber. N dipilih dari 7, 14, 30, 60, dan 90 hari dengan galat XGBoost terendah pada 2024 di
Semarang. Hasil tanpa koreksi juga dilaporkan.

**Suhu dan kelembapan.** Ukurannya MAE pada baris yang sama untuk semua sumber. Pertanyaan utamanya: apakah urutan XGBoost, GRU, LSTM, TCN, dan regresi linier sama dengan
urutan di uji penuh, dan apakah XGBoost mengalahkan nilai alat ukur 24 jam sebelumnya.

**Hujan.** Satu jam disebut hujan bila sedikitnya satu dari dua laporan pada jam itu memuat kode RA atau DZ di bandara (bukan "di sekitar" atau "baru saja"). Ukurannya AUC,
yaitu peluang model memberi angka hujan lebih besar pada jam hujan daripada pada jam kering: 0,5 sama dengan menebak acak, 1 sempurna. AUC dipakai karena tidak perlu ambang.
Dihitung per jam dan per 6 jam (jam ke-1–6, 7–12, 13–18, 19–24), sesuai cara aplikasi menampilkan hujan.

## Uji 3. Pelatihan ulang XGBoost

**Cara.** XGBoost S4 kedalaman 6 dilatih dari awal dengan semua data sejak 2017 sampai 24 jam sebelum tanggal pembaruan. Setelannya sama dengan uji penuh. Jumlah pohonnya
diambil dari model uji penuh, jadi tidak ada setelan yang dipilih dari 2025–2026. Agar cukup semalam, hanya jam ke-1, 3, 6, 9, 12, 18, dan 24 yang dilatih (28 model per
tanggal), dan pembandingnya dinilai pada jam yang sama.

| Kode | Data latih | Diperbarui |
|---|---|---|
| R0 | 2017–2023 (model uji penuh) | tidak pernah |
| K0 | 2017–2024 | tidak pernah |
| T12 | 2017 sampai tanggal pembaruan | 1 Januari 2025 dan 2026 |
| T6 | sama | tiap 1 Januari dan 1 Juli |
| T3 | sama | tiap 1 Januari, April, Juli, dan Oktober |

K0 memisahkan dua hal: manfaat menambah data 2024 (K0 lawan R0) dan manfaat memperbarui sepanjang masa uji (T12, T6, T3 lawan K0).

**Ukuran.** Perubahan MAE terhadap R0 dan K0, dirata-rata atas 4 variabel × 4 kelompok jam: jam 1; jam 3 dan 6; jam 9 dan 12; jam 18 dan 24. Dilaporkan juga per variabel,
per setengah tahun, serta sebelum dan sesudah ECMWF memperbarui IFS ke siklus 50r1 (12 Mei 2026). Jadwal yang disarankan adalah yang paling jarang di antara jadwal yang
tidak kalah nyata dari T3.

## Uji statistik

Diebold–Mariano dua sisi dengan koreksi Harvey, taraf 5%, dan koreksi Benjamini–Hochberg untuk semua pasangan dalam satu tabel, sama dengan uji penuh. Satuan ulangannya:
satu prakiraan ECMWF pada Uji 1, satu hari terbit pada Uji 2, dan satu minggu pada Uji 3. Untuk AUC dipakai bootstrap blok 7 hari, 1.000 ulangan. Selisih yang tidak nyata
disebut setara.
