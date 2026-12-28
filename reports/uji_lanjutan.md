# Hasil uji lanjutan

Tiga pertanyaan yang belum terjawab di [uji penuh](uji_penuh.md): apakah WhoCry lebih akurat daripada prakiraan ECMWF sendiri, apakah hasilnya tetap sama bila dinilai
dengan alat ukur, dan apakah XGBoost perlu dilatih ulang. Aturan penilaiannya ditulis sebelum hasilnya terlihat ([rancangan](uji_lanjutan_rancangan.md)). Tabel lengkapnya
ada di [uji_lanjutan_tabel.md](uji_lanjutan_tabel.md).

## Jawaban singkat

1. **WhoCry sendirian tidak mengalahkan ECMWF, tetapi gabungan keduanya mengalahkan masing-masing.** Bila dinilai dengan data ECMWF, MAE XGBoost 6,4% lebih besar daripada
   prakiraan ECMWF, sedangkan RMSE-nya 2,7% lebih kecil. Rata-rata sederhana dari keduanya 5,2% (MAE) dan 11,5% (RMSE) lebih akurat daripada ECMWF.
2. **Dinilai dengan alat ukur bandara, XGBoost tetap model terbaik dan tidak kalah dari ECMWF.** Untuk kelembapan XGBoost lebih baik, untuk suhu keduanya kurang lebih setara.
   Gabungan keduanya lebih baik daripada ECMWF di keempat kasus (5,5–10,3%).
3. **Pelatihan ulang XGBoost membantu, tetapi sedikit.** Dengan pembaruan tiap 3 bulan galatnya turun 1,0%, dan separuhnya sudah didapat hanya dengan menambahkan data 2024
   ke data latih awal. Menurut aturan di rancangan jadwal yang disarankan tiap 3 bulan, tetapi pembaruan setahun sekali sudah memberi empat perlima manfaatnya.

Dua hal lain yang penting untuk skripsi dan aplikasi:

- **Angka uji penuh terlalu bagus untuk pemakaian nyata.** Uji penuh memakai data yang sudah final. Dengan data yang benar-benar ada saat prediksi dibuat, galat XGBoost
  9,5% lebih besar, dan keunggulannya terhadap naif turun dari 17,6% menjadi 9,8%.
- **Peluang hujan di aplikasi terlalu yakin.** Angkanya cocok dengan data ECMWF, tetapi tidak dengan hujan di bandara: saat disebut 71%, hujan dilaporkan pada 41–48% kasus.

## Istilah

- **Prakiraan ECMWF**: satu kali hitungan IFS yang dimulai pukul 00, 06, 12, atau 18 UTC dan tersedia sekitar 6,5 jam kemudian.
- **Arsip ECMWF**: data masukan dan jawaban WhoCry selama ini, yaitu jam-jam pertama tiap prakiraan yang disambung.
- **XGBoost live**: model uji penuh yang hanya diberi data yang sudah ada saat prediksi dibuat. **XGBoost final** diberi arsip yang sudah lengkap, seperti di uji penuh.
- **Gabungan**: rata-rata 50:50 antara ECMWF dan XGBoost live. Bobotnya ditetapkan di rancangan, tidak disetel.

## 1. WhoCry lawan prakiraan ECMWF

261 prakiraan ECMWF tersebar dari Januari 2025 sampai Desember 2026, masing-masing dipakai untuk 6 jam terbit di 40 wilayah: 62.640 prakiraan. Jawabannya arsip ECMWF.

| | Skor MAE | Skor RMSE |
|---|---|---|
| **Gabungan** | **−19,7%** | **−20,6%** |
| ECMWF | −15,2% | −10,3% |
| XGBoost live | −9,8% | −12,7% |
| GRU live | −7,0% | −11,1% |
| *XGBoost final* | *−17,6%* | *−19,3%* |
| *GRU final* | *−13,3%* | *−16,4%* |

Skor dihitung seperti di uji penuh: galat dibanding tebakan naif terbaik, dirata-rata atas 16 sel (4 variabel × 4 kelompok jam). Dua baris miring tidak bisa dicapai saat
berjalan langsung.

| Perbandingan | MAE | RMSE |
|---|---|---|
| XGBoost live terhadap ECMWF | +6,4% * | −2,7% * |
| Gabungan terhadap ECMWF | −5,2% * | −11,5% * |
| Gabungan terhadap XGBoost live | −10,9% * | −9,0% * |
| XGBoost live terhadap GRU live | −3,1% * | −1,8% * |
| XGBoost live terhadap XGBoost final | +9,5% * | +8,3% * |

\* = nyata (Diebold–Mariano per prakiraan ECMWF, FDR 5%). Negatif berarti yang disebut pertama lebih akurat.

![Galat menurut jam ke depan](figures/uji_lanjutan_ecmwf.png)

- **Kedua ukuran berlawanan, jadi jangan tulis WhoCry menang atau kalah secara keseluruhan.** ECMWF lebih sering dekat dengan jawaban, tetapi kalau meleset, melesetnya jauh.
  XGBoost sebaliknya.
- **Per variabel lebih jelas.** WhoCry unggul untuk **hujan** di semua jam (MAE 9–15% lebih kecil, RMSE 13–18%). ECMWF unggul untuk **suhu dan kelembapan** sesudah
  jam pertama (MAE WhoCry 8–26% lebih besar). Untuk **awan**, ECMWF unggul di MAE, sedangkan RMSE keduanya sama atau WhoCry sedikit lebih baik.
- **Gabungan unggul hampir di mana-mana.** Menurut RMSE, gabungan lebih baik daripada ECMWF di ke-16 sel. Menurut MAE, gabungan lebih baik di 12 sel, setara di 3, dan kalah di 1
  (awan 7–12 jam, 6,1%). Sebabnya, kesalahan ECMWF dan XGBoost hanya setengah mirip (korelasi 0,51–0,65), jadi sebagian saling menghapus saat dirata-rata.
- **Selisih terbesar ada di kemarau.** ECMWF −26,9% dan XGBoost live −14,2%. Di musim hujan keduanya lemah (−2,5% dan −1,5%), sedangkan gabungan masih −8,8%.
- **Kesimpulannya tahan uji.** Dengan data sejak 30 September 2025 saja, saat arsip sudah disusun seperti sekarang, polanya sama: XGBoost terhadap ECMWF +5,9% dan −3,5%,
  gabungan −5,5% dan −11,8%.

**Hujan ≥ 1 mm/jam:** CSI ECMWF 0,22 (ambang 1 mm), XGBoost live 0,24, dan GRU live 0,23 (ambang keduanya disetel di 2024). Ketiganya masih lemah.

### Seberapa besar pengaruh masukan live?

Pengaruhnya paling besar di jam pertama, lalu cepat mengecil:

| MAE XGBoost | Final | Live |
|---|---|---|
| Suhu, 1 jam (°C) | 0,32 | 0,52 |
| Suhu, 2–6 jam | 0,55 | 0,61 |
| Suhu, 13–24 jam | 0,72 | 0,73 |
| Kelembapan, 1 jam (poin) | 2,0 | 3,1 |
| Awan, 1 jam (poin) | 10,0 | 13,1 |
| Hujan, 1 jam (mm/jam) | 0,222 | 0,265 |

Keunggulan XGBoost atas GRU juga menyusut, tetapi tetap nyata.

### Tambahan, tidak ada di rancangan

- **Gabungan dengan GRU hampir sama baiknya.** GRU adalah model yang berjalan di HP. Rata-ratanya dengan ECMWF 4,3% (MAE) dan 11,3% (RMSE) lebih akurat daripada ECMWF, dan
  hanya 1,0% di belakang gabungan dengan XGBoost.
- **Bobotnya tidak peka.** Skor MAE antara −18,8% dan −20,0% untuk bobot XGBoost 0,25 sampai 0,6, jadi 50:50 bukan kebetulan yang menguntungkan.

## 2. Lawan alat ukur bandara

Suhu dan kelembapan dari laporan cuaca bandara Ahmad Yani, Semarang (dua tahun), dan Yogyakarta International Airport (sejak akhir Oktober 2025). Satu titik alat ukur
berbeda tetap dari kotak 9 km, jadi semua sumber dikoreksi dengan rata-rata selisih arsip ECMWF pada jam yang sama selama 14 hari terakhir. Jendela 14 hari dipilih dari
data 2024.

![Galat terhadap alat ukur](figures/uji_lanjutan_stasiun.png)

**Pada waktu terbit Uji 1**, dengan data yang sama-sama sudah ada saat terbit:

| Selisih MAE | Semarang, suhu | Semarang, kelembapan | YIA, suhu | YIA, kelembapan |
|---|---|---|---|---|
| XGBoost live terhadap ECMWF | −0,4% | −5,5% * | −5,7% * | −6,6% |
| Gabungan terhadap ECMWF | −5,5% * | −8,7% * | −7,7% * | −10,3% * |
| Gabungan terhadap XGBoost live | −5,1% * | −3,4% * | −2,2% | −4,0% |
| XGBoost live terhadap XGBoost final | +2,3% * | +0,7% | +0,9% | +1,4% |

**Pada seluruh masa uji:**

| Selisih MAE | Semarang, suhu | Semarang, kelembapan | YIA, suhu | YIA, kelembapan |
|---|---|---|---|---|
| XGBoost terhadap GRU | −4,7% * | −0,6% | −3,5% * | −4,7% * |
| XGBoost terhadap regresi linier | −2,6% * | −2,7% * | −5,4% * | −5,7% * |
| XGBoost terhadap alat ukur 24 jam sebelumnya | −10,1% * | −14,1% * | −7,1% * | −1,3% |

\* = nyata (FDR 5%). Negatif berarti yang disebut pertama lebih akurat.

- **Pilihan modelnya terbukti dengan alat ukur.** XGBoost nomor satu dari lima model di keempat kasus. Urutan model di bawahnya pun mirip dengan urutan menurut arsip ECMWF
  (korelasi peringkat 0,7–1,0). Jadi menilai dengan arsip ECMWF, seperti di uji penuh, bisa dipertanggungjawabkan untuk membandingkan model.
- **Keunggulan ECMWF di Uji 1 sebagian besar karena "bermain di kandang sendiri".** Pada pasangan yang sama, galat XGBoost live 8–27% lebih besar daripada ECMWF bila jawabannya
  arsip ECMWF, tetapi 0–7% lebih kecil bila jawabannya alat ukur. Arsip dan prakiraan dibuat oleh model yang sama, jadi kebiasaannya sama.
- **Keunggulan XGBoost atas ECMWF hanya kokoh untuk kelembapan.** Bila tiap sumber dikoreksi dengan biasnya sendiri, bukan bias arsip, XGBoost dan ECMWF setara untuk suhu
  (−3,1% sampai +3,5%, tidak nyata), sedangkan untuk kelembapan XGBoost tetap 4–8% lebih baik (nyata di 5 dari 6 hitungan). Gabungan tetap lebih baik daripada ECMWF di keempat kasus (4–10%, semuanya nyata).
  Pemeriksaan ini tambahan, tidak ada di rancangan.
- **Pengaruh masukan live lebih kecil menurut alat ukur**: galat XGBoost naik 1–2%, sedangkan pada pasangan yang sama menurut arsip ECMWF 2–5%.
- **WhoCry mengalahkan "sama seperti kemarin"** di tiga dari empat kasus. Untuk kelembapan di YIA keduanya setara. Pemeriksaan sebelumnya ([validasi_stasiun.md](validasi_stasiun.md))
  menyebut WhoCry kalah, tetapi yang dinilai waktu itu GRU, selama dua bulan, dan tanpa koreksi bias. Koreksi bias paling menentukan: tanpa koreksi, XGBoost pun kalah untuk suhu
  di kedua bandara (1,18 lawan 1,10 °C dan 1,06 lawan 0,85 °C).

### Hujan

Ukurannya AUC: peluang model memberi angka hujan lebih besar pada jam yang benar-benar hujan daripada pada jam kering. Menebak acak bernilai 0,5 dan tebakan sempurna 1.

| Per 6 jam, seluruh masa uji | Jam 1–6 | 7–12 | 13–18 | 19–24 |
|---|---|---|---|---|
| Semarang: XGBoost | 0,74 | 0,73 | 0,71 | 0,71 |
| Semarang: klimatologi | 0,69 | 0,69 | 0,69 | 0,69 |
| Semarang: arsip ECMWF | 0,72 | 0,72 | 0,73 | 0,73 |
| YIA: XGBoost | 0,81 | 0,77 | 0,76 | 0,77 |
| YIA: klimatologi | 0,78 | 0,78 | 0,78 | 0,78 |
| YIA: arsip ECMWF | 0,80 | 0,80 | 0,80 | 0,80 |

- **"Jawaban" hujan di data ECMWF bukan hujan sungguhan.** Arsip itu sendiri hanya mencapai 0,72–0,80. Semua angka hujan di uji penuh, termasuk CSI, berarti kemampuan menebak
  hujan versi ECMWF.
- **Di Semarang XGBoost lebih baik daripada klimatologi di semua jam** (nyata). Di YIA keunggulannya hanya nyata di 6 jam pertama bila dihitung per jam. Untuk 13–24 jam klimatologi
  malah lebih baik.
- **Dibanding prakiraan ECMWF**, XGBoost live lebih baik untuk 1–6 jam ke depan di kedua bandara (nyata). Gabungan nyata lebih baik daripada ECMWF pada semua jam di Semarang dan
  hampir semua jam di YIA.

**Tambahan, tidak ada di rancangan: peluang hujan di aplikasi.** Peluang itu dikalibrasi terhadap arsip ECMWF 2024, bukan terhadap hujan sungguhan.

| Disebut aplikasi | Menurut arsip ECMWF | Dilaporkan di Semarang | Dilaporkan di YIA |
|---|---|---|---|
| sekitar 4% | 4–5% | 12% | 4% |
| sekitar 27% | 29–36% | 37% | 30% |
| sekitar 57% | 56–64% | 46% | 38% |
| sekitar 71% | 71–75% | 48% | 41% |
| sekitar 87% | 85–87% | 67% | 52% |

Sebagian selisihnya wajar: bandara hanya satu titik, sedangkan peluang itu untuk kotak 9 km, dan laporan tiap 30 menit bisa melewatkan hujan singkat. Tetapi arahnya jelas. Angka di
atas 50% sebaiknya tidak dibaca sebagai peluang hujan di satu tempat.

Karena temuan ini, pada 28 Desember 2026 aplikasi diganti: angkanya memakai rata-rata GRU dan prakiraan ECMWF, dan peluang hujannya dikalibrasi ulang terhadap laporan bandara
Semarang tahun 2024. Tabel di atas menilai kurva yang lama. Hasil kurva yang baru ada di `docs/kebutuhan_aplikasi.md` bagian 5.4.

## 3. Pelatihan ulang XGBoost

XGBoost dilatih dari awal pada delapan tanggal, masing-masing dengan semua data sejak 2017 sampai sehari sebelumnya. Yang dinilai 7 jam ke depan (1, 3, 6, 9, 12, 18, 24) pada
688.360 prakiraan di 2025–2026. R0 adalah model uji penuh, yang hanya melihat data 2017–2023.

| Jadwal | Pembaruan selama masa uji | Skor terhadap naif | MAE terhadap R0 | MAE terhadap K0 | RMSE terhadap R0 |
|---|---|---|---|---|---|
| R0: data 2017–2023 | – | −17,1% | – | +0,5% * | – |
| K0: data 2017–2024 | – | −17,5% | −0,5% * | – | −0,4% * |
| T12: tiap 12 bulan | 1 | −17,7% | −0,8% * | −0,3% * | −0,6% * |
| T6: tiap 6 bulan | 3 | −17,8% | −0,9% * | −0,4% * | −0,7% * |
| **T3: tiap 3 bulan** | 7 | **−17,8%** | **−1,0%** * | −0,5% * | −0,8% * |

\* = nyata (Diebold–Mariano per minggu, FDR 5%). Skor R0 di sini −17,1%, bukan −17,7% seperti di uji penuh, karena hanya 7 dari 24 jam yang dinilai.

![Perubahan galat menurut waktu](figures/uji_lanjutan_retrain.png)

- **Jadwal yang disarankan: tiap 3 bulan.** Aturannya, pilih yang paling jarang di antara jadwal yang tidak kalah nyata dari T3. T12 dan T6 sama-sama kalah nyata, jadi yang
  tersisa T3. Tetapi selisihnya hanya 0,2% dan 0,1%. Bila waktu melatih jadi pertimbangan, setahun sekali sudah cukup masuk akal.
- **Separuh manfaatnya bukan dari memperbarui, melainkan dari menambah data.** Memasukkan 2024 ke data latih menurunkan galat 0,5%. Memperbarui tiap 3 bulan sesudah itu
  menurunkannya 0,5% lagi.
- **Manfaatnya di kelembapan (−1,9%) dan suhu (−1,7%).** Dalam satuan asli, MAE suhu turun dari 0,615 ke 0,606 °C dan kelembapan dari 3,96 ke 3,89 poin. Awan tidak berubah
  (−0,1%). Hujan membaik 0,5%, dan hampir semuanya dari data 2024.
- **Paling terasa di jam terdekat:** −1,5% untuk 1 jam ke depan, −0,5% untuk 18 dan 24 jam.
- **Bukan kebetulan acak.** Model R0 dengan bilangan acak berbeda hanya berselisih 0,02% dan tidak nyata.
- **Manfaatnya sama sebelum dan sesudah IFS 50r1** (T3: −1,0% dan −1,0%), tidak seperti GRU, yang jauh lebih terbantu sesudah sumber datanya berubah.
- **Lebih kecil daripada di data sampel.** Di sana pelatihan ulang tiap 3 bulan memperbaiki skor dari −14,5% ke −15,5%. Model yang sudah melihat tujuh tahun penuh memang
  tidak banyak terbantu data tambahan. Pada GRU polanya sama.

**Waktu melatih.** Satu pembaruan lengkap (96 model) diperkirakan memakan 5–6,5 jam di laptop ini, dihitung dari 28 model yang dilatih dengan dua proses sekaligus. Dalam dua tahun,
T3 membutuhkan tujuh kali pembaruan dan T12 satu kali.

**Tambahan, tidak ada di rancangan: apakah data sesudah 50r1 memperbaiki tebakan awan?** Belum. Sejak 1 Juli 2026 T3 sudah melihat data 50r1, sedangkan T12 belum. T3 memang 0,4%
lebih akurat (nyata), tetapi untuk suhu dan kelembapan. Tebakan awan R0 rata-rata 4,2 poin terlalu tinggi, padahal sebelum 50r1 0,5 poin terlalu rendah, dan T3 masih 4,3 poin
terlalu tinggi. Kemungkinan sebabnya, sampai Oktober 2026 data 50r1 baru sekitar 4% dari data latih dan bobotnya sama dengan data lama.

## 4. Temuan tentang data

Perlu ditulis di bab data, karena memengaruhi cara membaca hasil.

- **Arsip ECMWF di Open-Meteo adalah sambungan jam-jam awal prakiraan**, bukan pengamatan. Sampai 29 September 2025 yang dipakai jam ke-1 sampai ke-12 dari prakiraan 00 dan 12 UTC.
  Sejak 30 September 2025 yang dipakai jam ke-0 sampai ke-5 dari prakiraan 00, 06, 12, dan 18 UTC. Dicek dengan mencocokkan ke-261 prakiraan dengan arsip.
- **Akibatnya sebagian jawaban sebelum 30 September 2025 berasal dari prakiraan yang sedang dinilai.** Pasangan seperti itu (2,0%) dikeluarkan. Kalau tidak, ECMWF terlihat lebih
  baik daripada seharusnya: skornya −20,2%, bukan −15,2%.
- **Prakiraan baru tersedia sekitar 6,5 jam setelah dimulai** (6 jam 27 menit dan 6 jam 35 menit pada dua prakiraan terakhir). Catatan sistem live Oktober–Desember 2026 sejalan:
  nilai jam ke-7 sampai ke-11 hampir selalu berasal dari prakiraan yang dimaksud.

## 5. Pemeriksaan

- **Simulasi masukan live cocok dengan sistem yang berjalan.** Selisih masukan pada jam terbit, simulasi dibanding catatan live Oktober–Desember 2026: suhu 0,55 dan 0,52 °C, kelembapan
  3,3 dan 3,2, awan 13,8 dan 12,9, hujan 0,26 dan 0,25 mm.
- **Kode simulasinya benar.** Bila bagian live diganti arsip, prediksinya kembali sama dengan prediksi uji penuh. Data sesudah jam terbit tidak berpengaruh sama sekali.
- **Angka utama dihitung dua kali.** MAE dan RMSE ECMWF dan XGBoost, serta galat terhadap alat ukur, dihitung ulang langsung dari berkas mentah tanpa memakai kode laporan. Hasilnya sama.
  Seluruh tabel utama Uji 3 juga dihitung ulang dari prediksi mentah dengan kode terpisah, dan angkanya sama.
- **Ke-224 model Uji 3 lengkap.** Jumlah dan urutan barisnya cocok dengan jawaban, tanpa nilai kosong.
- **Contohnya mewakili.** Skor XGBoost final di 62.640 prakiraan ini −17,6%, sedangkan di 688.360 prakiraan uji penuh −17,7%.
- Tesnya ada di `tests/test_follow_up.py` dan `tests/test_stations.py`.

## 6. Penyimpangan dari rancangan

Tidak ada aturan yang diubah. Yang ditambahkan setelah hasil terlihat ditandai "tambahan": gabungan dengan GRU, kepekaan bobot, koreksi dengan bias masing-masing, peluang hujan
di aplikasi, R0 dengan bilangan acak lain, dan pemeriksaan sesudah 1 Juli 2026.

## Cara menuliskannya di skripsi

- **Boleh:** "XGBoost paling akurat di antara model yang diuji, baik menurut data ECMWF maupun alat ukur di dua bandara" dan "rata-rata XGBoost dan prakiraan ECMWF lebih akurat
  daripada masing-masing".
- **Jangan:** "WhoCry mengalahkan ECMWF". Tulis per ukuran atau per variabel.
- **Sebut angka live di samping angka final.** Yang dirasakan pemakai adalah angka live.
- **Sebut jawabannya data ECMWF**, terutama untuk hujan.
- **Pelatihan ulang:** "memperbarui XGBoost tiap 3 bulan menurunkan galat 1,0%, nyata tetapi kecil". Jangan menulisnya sebagai temuan besar.

## Batasan

- **Alat ukurnya hanya dua, keduanya bandara di dataran rendah dekat pantai.** Hasilnya belum tentu berlaku di pegunungan.
- **Awan dan jumlah hujan tidak bisa dicek**, karena laporan bandara tidak memuat jumlah hujan per jam dan tutupan awannya hanya taksiran.
- **Bobot gabungan tidak dilatih.** Prakiraan ECMWF per jam mulai yang disimpan Open-Meteo sebelum November 2024 adalah hitungan ulang dengan versi baru, bukan prakiraan aslinya.
  Bobot yang berbeda per variabel dan jam mungkin lebih baik lagi.
- **Uji 3 memakai masukan final dan 7 dari 24 jam ke depan.** Manfaat pelatihan ulang dengan masukan live belum diukur.
- **Uji 3 hanya mencoba menambah data.** Memberi bobot lebih besar pada data baru, atau membuang data lama, belum diuji pada XGBoost dengan data penuh.
- **Koreksi bias memakai alat ukur**, jadi di wilayah tanpa alat ukur galat terhadap cuaca sebenarnya lebih besar daripada angka di bagian 2.
