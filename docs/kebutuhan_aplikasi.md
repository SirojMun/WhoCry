# Kebutuhan dan Rancangan Aplikasi Cuaca WhoCry

Dokumen ini merinci kebutuhan, rancangan, dan rencana pengujian aplikasi yang menerapkan model prediksi cuaca hasil penelitian. Isinya disiapkan sebagai bahan Bab 3.

Keadaan per 27 Desember 2026:

| Bagian | Keadaan |
|---|---|
| Data aplikasi: prediksi per wilayah, peluang hujan, waktu terbaik, akurasi, pembaca peringatan BMKG | Sudah dibuat dan lulus uji unit; dijalankan di laptop, belum di server |
| Tampilan web (F1–F7 dan F9) | Sudah dibuat dan berjalan di laptop dengan data nyata; F7.2 belum dipasang, modelnya sudah dilatih |
| Aplikasi Android | Sudah dibuat dan sudah dicoba di satu ponsel. Berjalan tanpa server karena prediksinya dihitung di ponsel. |
| Bot Telegram (F8) dan penempatan daring | Belum dibuat |
| Pengujian pada bagian 6 | Baru pemeriksaan awal (bagian 6.4) |

## 1. Tujuan dan ruang lingkup

### 1.1 Tujuan

Aplikasi menerapkan model GRU dengan masukan spasial (varian S4) supaya hasil penelitian dapat dipakai untuk keputusan sehari-hari, misalnya kapan menjemur pakaian atau kapan berangkat naik motor. Aplikasi juga menampilkan ketepatan model secara terbuka, sehingga mutu model dapat dinilai pada kondisi nyata.

### 1.2 Pengguna

Penggunanya adalah warga 35 kabupaten/kota di Jawa Tengah dan 5 kabupaten/kota di DIY. Aplikasi dirancang untuk ponsel dengan kuota internet dan baterai yang terbatas.

### 1.3 Batasan

1. Prediksi mencakup 24 jam ke depan pada tingkat kabupaten/kota.
2. Aplikasi hanya dibuka untuk undangan, paling banyak 50 orang. UU Nomor 31 Tahun 2009 Pasal 36 ayat (1) menempatkan pelayanan informasi cuaca pada BMKG, dan Pasal 72 ayat (2) mewajibkan persetujuan tertulis Kepala BMKG untuk hasil penelitian yang diinformasikan kepada publik. Rilis umum menunggu persetujuan tersebut. Aturan pelaksana dan perubahan undang-undang ini masih perlu diperiksa.
3. Peringatan cuaca hanya diteruskan dari BMKG. Aplikasi tidak membuat peringatan sendiri.
4. Aplikasi Android dibagikan langsung kepada undangan sebagai berkas APK, tidak lewat Play Store.
5. Prediksi tingkat kecamatan dan prediksi lebih dari 24 jam berada di luar cakupan.

## 2. Temuan yang mendasari kebutuhan

Kebutuhan disusun dari pemeriksaan terhadap prediksi realtime yang berjalan sejak 5 Oktober 2026 dan terhadap data validasi tahun 2024.

| No. | Temuan | Kebutuhan yang dihasilkan |
|---|---|---|
| 1 | Prediksi yang dijadwalkan tiap jam hanya terbit 306 kali dalam 1.911 jam (16%). Jarak antarterbit median 6 jam, terpanjang 26 jam. | M1; jadwal dipicu dari luar GitHub |
| 2 | Hujan per jam sulit ditebak: 49% jam hujan tertangkap dan 68% dugaan hujan keliru. Untuk rentang 6 jam, 75% tertangkap dan 38% keliru. (a) | F1: hujan disajikan sebagai peluang per 6 jam |
| 3 | Peluang hujan yang dikalibrasi terhadap data ECMWF terlalu tinggi bila dibandingkan dengan laporan bandara: saat disebut sekitar 71%, hujan dilaporkan pada 48% kejadian di Semarang dan 41% di YIA. | F1, F2: peluang dikalibrasi terhadap laporan bandara (Tabel 5.1) |
| 4 | Hujan ≥10 mm/jam tercatat 65 kali pada data ECMWF selama masa berjalan, sedangkan nilai tertinggi dari seluruh prediksi hanya 9,6 mm/jam. (b) | F5, F8: peringatan diambil dari BMKG |
| 5 | Di dua bandara, galat suhu WhoCry lebih kecil daripada prakiraan BMKG (Semarang 1,31 dan 1,62 °C; YIA 0,98 dan 1,58 °C), tetapi lebih besar daripada nilai stasiun 24 jam sebelumnya (1,05 dan 0,72 °C). (c) | F6, F7: tebakan "sama seperti kemarin" selalu ikut ditampilkan |
| 6 | Sejak 11 Desember 2026, prakiraan BMKG tidak lagi memuat jumlah hujan. | F5, F7: pembanding BMKG memakai suhu, kelembapan, dan keadaan cuaca |
| 7 | Berkas data untuk dasbor memuat semua wilayah sekaligus, 46 KB terkompresi tiap pembaruan. | M3: satu berkas kecil per wilayah |
| 8 | Animasi angin pada dasbor berjalan terus selama halaman terbuka. | M4, M5: animasi dibatasi |

Keterangan:

- (a) Model GRU S4 pada data tahun 2024 terhadap data ECMWF IFS, bukan alat ukur. Hujan berarti ≥1 mm dalam rentang yang dinilai. Hujan diduga turun bila prediksi per jam ≥0,5 mm (ambang dengan *critical success index* terbaik) atau peluang per 6 jam ≥35% (ambang yang dipakai aplikasi).
- (b) Periode 5 Oktober–24 Desember 2026, dihitung per jam dan per wilayah.
- (c) Terhadap laporan cuaca bandara (METAR), 12 Oktober–12 Desember 2026. Rinciannya ada di [validasi_stasiun.md](../reports/validasi_stasiun.md).

## 3. Kebutuhan fungsional

Setiap kebutuhan memiliki kriteria penerimaan bernomor yang dirujuk oleh kasus uji pada bagian 6.

### F1. Beranda wilayah

Menampilkan cuaca sekarang dan 24 jam ke depan untuk satu wilayah.

- F1.1 Suhu sekarang, suhu terasa, keadaan langit, nama wilayah, dan jam terbit data terlihat tanpa menggulir layar.
- F1.2 Satu atau dua kalimat ringkasan menyebut hujan lebih dahulu, lalu panas atau dingin bila di luar kebiasaan.
- F1.3 Peluang hujan tampil untuk empat rentang 6 jam.
- F1.4 Grafik suhu mencakup 24 jam ke depan.
- F1.5 Kata "hari ini", "besok", dan "kemarin" mengikuti tanggal saat layar dibaca, termasuk setelah lewat tengah malam.
- F1.6 Setiap bagian diberi keterangan singkat, dan arti angka serta gambarnya dapat dibaca di halaman yang sama.

### F2. Waktu terbaik untuk kegiatan

Menyarankan waktu untuk menjemur, berolahraga, dan naik motor.

- F2.1 Tiap kegiatan menampilkan rentang waktu terbaik dalam 24 jam ke depan beserta alasannya.
- F2.2 Bila tidak ada waktu yang memenuhi syarat, aplikasi menyatakannya dan tetap menyebut pilihan dengan peluang hujan terkecil.

### F3. Wilayah dan favorit

- F3.1 Wilayah dapat dipilih lewat pencarian nama atau lewat lokasi ponsel.
- F3.2 Posisi dibaca setelah diminta pengguna, lalu dicocokkan dengan batas wilayah di dalam ponsel. Pembacaan berhenti begitu wilayahnya pasti, paling lama 8 detik setelah posisi pertama diperoleh.
- F3.3 Bila izin lokasi ditolak atau pengguna berada di luar 40 wilayah, aplikasi mengarahkan ke pemilihan manual.
- F3.4 Paling banyak lima wilayah favorit tersimpan di ponsel.
- F3.5 Bila posisi terlalu dekat dengan perbatasan untuk dipastikan, aplikasi menampilkan wilayah yang mungkin dan pengguna yang memilih.

### F4. Peta

- F4.1 Peta mewarnai 40 wilayah menurut suhu, peluang hujan, kelembapan, atau tutupan awan, serta menampilkan angka tiap wilayah.
- F4.2 Penggeser waktu mengubah isi peta dari jam terbit sampai 24 jam ke depan.
- F4.3 Mengetuk wilayah menampilkan nama dan nilainya, serta membuka beranda wilayah tersebut.
- F4.4 Animasi angin berhenti setelah 20 detik atau saat peta tidak terlihat, dan dapat diputar lagi.
- F4.5 Arti warna, tanda, dan penggeser waktu dijelaskan di halaman yang sama.

### F5. Informasi BMKG

- F5.1 Prakiraan BMKG untuk 24 jam yang sama tampil di samping prediksi WhoCry.
- F5.2 Peringatan dini yang berlaku untuk wilayah tersebut tampil dengan teks resmi yang utuh, sumber, dan masa berlakunya.
- F5.3 Peringatan yang masa berlakunya habis tidak tampil, termasuk yang tersimpan di ponsel.
- F5.4 Bila layanan BMKG tidak dapat dihubungi, aplikasi menyatakan bahwa peringatan belum bisa diperiksa. Keadaan ini tidak boleh tampil sebagai "tidak ada peringatan".

### F6. Akurasi

- F6.1 Galat mutlak rata-rata (MAE) 7 dan 30 hari terakhir tampil per wilayah, bersama galat tebakan "sama seperti kemarin".
- F6.2 Prediksi terakhir yang seluruh 24 jamnya sudah lewat tampil dalam satu grafik dengan kenyataannya.
- F6.3 Perbandingan dengan BMKG hanya tampil untuk Bandara Ahmad Yani dan YIA, dinilai terhadap METAR pada jam yang sama.
- F6.4 Peluang hujan yang disebut tampil berdampingan dengan seberapa sering hujan benar-benar turun.

Perbandingan pada F6.3 memerlukan alat ukur, sebab menilai BMKG dengan data ECMWF tidak adil: WhoCry dilatih untuk meniru data tersebut. Di wilayah penelitian, hanya dua bandara ini yang laporan METAR-nya masih masuk ke arsip terbuka IEM per Desember 2026.

### F7. Perbandingan model

- F7.1 Grafik menampilkan GRU, tebakan "sama seperti kemarin", dan BMKG pada sumbu waktu yang sama.
- F7.2 Regresi linier dan XGBoost ditambahkan. Keduanya sudah dilatih dan dinilai (`reports/uji_penuh.md`). Berkas XGBoost berukuran 140 MB, sehingga prediksinya lebih cocok dihitung di server daripada di ponsel.

### F8. Bot Telegram

- F8.1 Pengguna mendaftar dengan kode undangan dan memilih satu wilayah.
- F8.2 Ringkasan cuaca dikirim setiap pukul 05.30 WIB dengan kalimat yang sama seperti di aplikasi.
- F8.3 Peringatan BMKG untuk wilayah tersebut diperiksa tiap 10 menit, dan setiap peringatan dikirim satu kali.
- F8.4 Perintah `/berhenti` menghapus semua data pelanggan.

### F9. Tentang aplikasi

- F9.1 Halaman memuat sumber data, lisensi, batas kemampuan, dan cara kerja singkat. Di dalamnya dijelaskan bahwa nilai "sekarang" berasal dari data model, bukan alat ukur di lokasi.
- F9.2 Label "hasil penelitian, bukan prakiraan resmi" juga tampil di beranda.
- F9.3 Halaman Tentang memuat nomor versi. Versi Android yang lebih baru menggantikan versi lama tanpa menghapus pilihan pengguna.

## 4. Kebutuhan nonfungsional

| Kode | Aspek | Ukuran | Cara mengukur |
|---|---|---|---|
| M1 | Kesegaran data | Prediksi baru terbit di ≥90% jam. Umur data selalu tampil, dan data berumur lebih dari 3 jam diberi tanda "data lama". | Hitung berkas terbit selama 7 hari; uji dengan data lama |
| M2 | Kecepatan | Isi beranda terlihat ≤3 detik setelah dibuka pada jaringan 4G, termasuk gerak pembukanya | Alat uji Lighthouse dengan simulasi 4G, median 5 kali |
| M3 | Kuota internet | Unduhan pertama ≤200 KB; sesudahnya ≤5 MB per bulan untuk 10 kali buka sehari. Data yang belum berubah tidak diunduh ulang. | Ukuran hasil build; catatan pemakaian data ponsel selama 7 hari |
| M4 | Baterai | Tidak ada kegiatan saat aplikasi ditutup maupun saat beranda diam | Rekaman kinerja browser selama 10 detik; uji baterai (bagian 6.2) |
| M5 | Mode hemat | Aplikasi tampil tanpa animasi bila penghemat data aktif, pengguna memilih mengurangi animasi, atau mode hemat dinyalakan | Uji tiap pemicu |
| M6 | Tanpa sinyal | Data terakhir tetap tampil beserta umurnya | Uji dengan jaringan dimatikan |
| M7 | Kenyamanan baca | Dapat dipakai mulai lebar layar 360 piksel, tersedia mode gelap, kontras teks memenuhi pedoman WCAG 2.1 tingkat AA, dan arti tidak hanya bergantung pada warna | Pemeriksaan kontras otomatis dan daftar periksa |
| M8 | Daya tarik | Skor keseluruhan User Experience Questionnaire versi singkat (UEQ-S) ≥1,02, batas kategori "di atas rata-rata" pada tolok ukur Hinderks dkk. (2018) | Kuesioner (bagian 6.3) |
| M9 | Bahasa | Bahasa Indonesia sehari-hari, waktu dalam WIB, tanpa istilah teknis di beranda | Daftar periksa dan tanggapan responden |
| M10 | Privasi | Koordinat lokasi tidak keluar dari ponsel. Bot hanya menyimpan id percakapan dan wilayah. | Pemeriksaan lalu lintas jaringan dan isi penyimpanan |
| M11 | Biaya | Nol rupiah; seluruhnya memakai layanan gratis | Tagihan layanan |

Aplikasi tidak meminta pengguna membuat akun. Selama uji terbatas, alamat email undangan tetap diperlukan untuk menerima kode akses dan tersimpan di layanan Cloudflare. Hal ini perlu disampaikan kepada responden.

## 5. Rancangan

### 5.1 Use case

![Diagram use case](gambar/use_case.png)

*Gambar 5.1 Diagram use case*

| Aktor | Peran |
|---|---|
| Pengguna | Warga yang membuka aplikasi atau berlangganan bot |
| Penjadwal | Memicu prediksi, penghitungan akurasi, pemeriksaan peringatan, dan pesan pagi |
| Penyedia data | Open-Meteo menyediakan data ECMWF IFS; arsip METAR Iowa Environmental Mesonet (IEM) menyediakan pengamatan bandara |
| BMKG | Menyediakan prakiraan cuaca dan peringatan dini |
| Telegram | Menyampaikan pesan bot kepada pengguna |

### 5.2 Arsitektur

Aplikasi disiapkan dalam dua bentuk. Halaman dan rumusnya sama; yang berbeda adalah tempat prediksi dihitung.

| | Versi web | Versi Android |
|---|---|---|
| Cara memakai | Dibuka lewat browser dan dapat dipasang di layar utama | Dipasang dari berkas APK |
| Tempat prediksi dihitung | Server, tiap jam | Ponsel, saat aplikasi dibuka |
| Yang diperlukan | Server penelitian yang terus berjalan | Sambungan internet ke Open-Meteo dan BMKG |
| Ringkasan akurasi | Diperbarui tiap hari | Mengikuti pemeriksaan terakhir sebelum APK dibuat |
| Cocok untuk | Uji terbatas dengan banyak pengguna dan bot Telegram | Pemakaian sehari-hari oleh sedikit pengguna |

![Arsitektur versi web dan bot](gambar/arsitektur.png)

*Gambar 5.2 Arsitektur versi web dan bot. Garis putus-putus menunjukkan peringatan dini BMKG.*

**Versi web.** Perhitungan berat berjalan di GitHub Actions, sehingga ponsel hanya menampilkan hasil. Tiga alur kerja menulis ke dua cabang penyimpanan pada repositori: `data-live` untuk prediksi dan akurasi, serta `data-bmkg` untuk prakiraan BMKG. Alur prediksi dan akurasi juga membaca prakiraan BMKG dari penyimpanan yang sama.

Dua program kecil (Worker) berjalan di Cloudflare:

- **Worker aplikasi** menyajikan halaman web dan meneruskan berkas data dengan simpanan sementara 5 menit, karena GitHub membatasi jumlah unduhan anonim. Akses dibatasi untuk undangan dengan kode lewat email.
- **Worker bot** memicu alur prediksi tiap jam, memeriksa peringatan BMKG tiap 10 menit, dan mengirim pesan Telegram. Program ini dipisah supaya Telegram dapat menghubunginya tanpa melewati pembatasan undangan.

Kalimat ringkasan, peluang hujan, dan waktu terbaik dihitung satu kali di server. Dengan cara ini isi web dan Telegram selalu sama.

**Versi Android.** Aplikasi ini berdiri sendiri, sehingga dapat dipakai sebelum server tersedia.

![Arsitektur versi Android](gambar/arsitektur_mandiri.png)

*Gambar 5.3 Arsitektur versi Android. Garis putus-putus menunjukkan isi yang dibawa di dalam berkas APK.*

Bobot model, kurva peluang hujan, dan batas wilayah dibawa di dalam APK. Aplikasi mengambil data cuaca 40 wilayah sekaligus karena varian S4 memerlukan cuaca wilayah tetangga, lalu menghitung prediksi di ponsel dan merata-ratakannya dengan prakiraan ECMWF untuk 24 jam ke depan (bagian 5.4). Hasil hitungannya diuji terhadap program Python yang dipakai penelitian; pada 40 wilayah, selisih terbesarnya 0,01 dalam satuan tiap variabel.

Data cuaca disimpan di ponsel, dan yang diunduh hanya bagian yang berubah. ECMWF memperbarui hitungannya tiap 6 jam, dan pembaruan itu hanya mengubah nilai sejak jam mulai hitungan yang baru. Aplikasi menanyakan waktu pembaruan terakhir, lalu mengunduh jam yang berubah beserta beberapa jam berikutnya. Sampai pembaruan berikutnya terbit, data cuaca tidak perlu diunduh lagi.

Open-Meteo membatasi pemakaian gratis untuk tiap alamat internet, yaitu 600 panggilan per menit, 5.000 per jam, dan 10.000 per hari ([ketentuan Open-Meteo](https://open-meteo.com/en/terms)). Satu unduhan cuaca 40 wilayah dihitung sebagai 56 panggilan, prakiraan ECMWF-nya 40 panggilan, dan data angin 192 panggilan. Batas ini dapat terlampaui bila banyak responden memakai WiFi yang sama, sehingga uji terbatas sebaiknya memakai versi web.

Pengamanan versi Android dirancang sebagai berikut.

| Risiko | Penanganan |
|---|---|
| Posisi pengguna bocor | Posisi hanya dibaca setelah tombol "Pakai lokasi saya" diketuk. Posisi dipakai di dalam ponsel, tidak disimpan, dan tidak dikirim. |
| Aplikasi menghubungi alamat lain | Halaman hanya dapat menghubungi Open-Meteo dan BMKG lewat HTTPS. Pembatasnya dua lapis, yaitu di halaman (Content Security Policy) dan di kode Android. |
| Izin berlebihan | Izin yang diminta hanya internet dan lokasi. Aplikasi tetap dapat dipakai bila izin lokasi ditolak. |
| Pembaruan palsu | Setiap versi ditandatangani dengan kunci yang hanya ada di komputer peneliti. Android menolak pembaruan yang tanda tangannya berbeda. |
| Data pribadi tersebar | Tidak ada akun, iklan, atau pelacak. Pilihan wilayah hanya tersimpan di ponsel dan tidak ikut dicadangkan. |

Seperti saat situs biasa dibuka, Open-Meteo dan BMKG tetap dapat melihat alamat internet ponsel. BMKG juga dapat mengetahui wilayah yang dipilih, karena prakiraannya diminta per wilayah. Kedua hal ini dicantumkan di halaman Tentang.

### 5.3 Alur utama

![Alur membuka aplikasi](gambar/buka_aplikasi.png)

*Gambar 5.4 Diagram urutan saat aplikasi dibuka*

Beranda langsung tampil dari data tersimpan, lalu diperbarui bila ada data baru. Data diperiksa saat aplikasi dibuka, saat kembali ke layar, dan saat sinyal pulih. Bila layar terus menyala, pemeriksaan hanya terjadi sekali pada tiap pergantian jam.

![Alur menentukan wilayah](gambar/tentukan_wilayah.png)

*Gambar 5.5 Diagram alir penentuan wilayah*

Ketelitian posisi ikut diperhitungkan: wilayah dianggap pasti bila lingkaran ketelitiannya tidak melewati batas. Batas wilayah di aplikasi mengikuti data aslinya secara rinci. Pada versi awal, batas yang disederhanakan menempatkan 6,4% luas Kota Surakarta di kabupaten tetangganya.

![Alur peringatan](gambar/peringatan.png)

*Gambar 5.6 Diagram urutan pengiriman peringatan BMKG*

BMKG menggambarkan daerah peringatan sebagai poligon kecamatan. Suatu kabupaten/kota dianggap terdampak bila sedikitnya 15% luas poligon berada di dalamnya, atau sedikitnya 15% luas kabupaten/kota tertutup poligon. Cara ini dicocokkan dengan daftar kecamatan pada teks resmi dua peringatan Jawa Tengah, yaitu tanggal 24 Desember 2026 (22 poligon, tujuh kabupaten) dan 25 Desember 2026 (18 poligon, enam kabupaten). Hasilnya sama persis pada keduanya. Bila sebuah peringatan tidak memuat poligon, seluruh provinsi dianggap terdampak.

### 5.4 Perhitungan

**Prediksi yang ditampilkan.** Angka di aplikasi adalah rata-rata prediksi model GRU dan prakiraan ECMWF untuk jam yang sama, dengan bobot sama besar. Pada uji lanjutan 2025–2026, rata-rata ini lebih akurat daripada GRU sendiri (MAE 12,8% dan RMSE 10,5% lebih rendah) maupun prakiraan ECMWF sendiri (4,3% dan 11,3%). Rinciannya ada di `reports/uji_lanjutan.md`. Bila prakiraan ECMWF tidak lengkap, prediksi baru tidak dibuat dan data terakhir tetap tampil.

**Peluang hujan.** Curah hujan per jam dijumlahkan per 6 jam, lalu diubah menjadi peluang dengan regresi logistik terhadap logaritma jumlah hujan, satu kurva untuk tiap rentang. Kejadian yang diramalkan adalah adanya laporan hujan di satu tempat dalam 6 jam itu, berapa pun jumlahnya. Kurva disusun dari laporan Bandara Ahmad Yani, Semarang, pada 14 Maret–31 Desember 2024. Bentuk ini dipilih karena nilai Brier-nya paling rendah pada uji silang antarbulan (0,1390), dibandingkan dengan satu kurva logistik bersama (0,1394), regresi isotonik (Zadrozny & Elkan, 2002; 0,1403), dan peluang tetap (0,1538). Hasilnya dibulatkan ke kelipatan 5 dan dibatasi antara 5% dan 95%.

*Tabel 5.1 Peluang yang disebut dan hujan yang dilaporkan bandara, Januari 2025–Desember 2026*

| Kelompok peluang | Disebut | Dilaporkan, kedua bandara | Semarang | YIA | Banyak rentang |
|---|---|---|---|---|---|
| <15% | 9% | 10% | 13% | 5% | 4.279 |
| 15–30% | 21% | 31% | 35% | 24% | 2.899 |
| 30–45% | 36% | 41% | 42% | 40% | 1.005 |
| 45–60% | 52% | 48% | 54% | 40% | 406 |
| ≥60% | 69% | 62% | 65% | 58% | 320 |

Data tahun 2025–2026 tidak dipakai saat menyusun kurva. Selisih terbesar 10 poin, yaitu pada kelompok 15–30% yang disebut terlalu rendah. Kurva sebelumnya, yang dikalibrasi terhadap data ECMWF, lebih meleset: nilai Brier turun dari 0,1854 menjadi 0,1783 di Semarang dan dari 0,1573 menjadi 0,1352 di YIA.

Ada tiga batasan. Kurva hanya disusun dari satu bandara, data Januari sampai awal Maret 2024 tidak tersedia, dan kedua bandara berada di dataran rendah sehingga hasilnya belum tentu berlaku di pegunungan. Batasan terakhir dicantumkan di halaman Tentang, dan keandalan peluang ditampilkan di halaman Akurasi (F6.4). Bila model diganti lewat pelatihan ulang, kurva dihitung ulang dengan `scripts/fit_rain_chance_station.py`.

**Suhu terasa.** Dihitung dari suhu dan kelembapan dengan rumus indeks panas National Weather Service (Rothfusz, 1990), yang diturunkan dari model Steadman (1979).

**Kalimat ringkasan.** Disusun dengan aturan berikut.

| Keadaan | Kalimat |
|---|---|
| Ada rentang dengan peluang ≥60% | "Kemungkinan besar hujan …" |
| Peluang tertinggi 35–59% | "Bisa jadi hujan …" |
| Semua peluang <35% | "Kemungkinan kecil hujan sampai …" |
| Suhu terasa tertinggi ≥41 °C | ditambah "Sangat gerah …" |
| Suhu terasa tertinggi 38–40 °C | ditambah "Gerah …" |
| Suhu terasa terendah <18 °C | ditambah "Dingin …" |

Kalimat disusun empat kali: untuk data yang baru terbit dan yang sudah berumur 6, 12, atau 18 jam. Dengan cara ini, hujan yang waktunya sudah lewat tidak disebut lagi ketika data lama dibuka tanpa sinyal.

**Waktu terbaik.** Setiap rentang waktu yang wajar diperiksa, lalu dipilih yang terbaik menurut ukuran tiap kegiatan.

| Kegiatan | Lama | Jam yang diperiksa (WIB) | Ukuran terbaik | Syarat selain peluang hujan <35% |
|---|---|---|---|---|
| Menjemur | 3 jam | 07.00–16.00 | Defisit tekanan uap terbesar, yaitu udara paling cepat mengeringkan | Kelembapan <85% |
| Olahraga | 2 jam | 05.00–09.00 dan 16.00–19.00 | Suhu terasa terendah | Suhu terasa <38 °C |
| Naik motor | 2 jam | 05.00–21.00 | Peluang hujan terkecil | – |

Ambang 38 °C dipilih karena suhu terasa pada hari biasa di Semarang sudah mencapai sekitar 37 °C. Ambang-ambang ini ditetapkan peneliti, sehingga kesesuaiannya perlu ditanyakan kepada responden.

### 5.5 Kamus data

Semua berkas berformat JSON dengan waktu dalam UTC. Aplikasi menampilkannya dalam WIB.

| Berkas | Isi | Ukuran terkompresi | Diunduh saat |
|---|---|---|---|
| `wilayah/<kode>.json` | Prediksi satu wilayah | 0,8 KB | Beranda dibuka |
| `peta.json` | Nilai 40 wilayah untuk 25 jam | 2,2 KB | Peta dibuka |
| `angin.json` | Arah dan kecepatan angin tiap 3 jam | 3,2 KB | Peta dibuka, kecuali mode hemat |
| `akurasi.json` | Ringkasan galat 7 dan 30 hari | 1,7 KB | Beranda atau Akurasi dibuka, paling sering sekali sehari |
| `akurasi/<kode>.json` | Prediksi yang sudah lewat dan kenyataannya | 0,3 KB | Akurasi dibuka |
| `peringatan.json` | Peringatan BMKG yang berlaku di Jawa Tengah dan DIY | bergantung isi; 0,7 KB untuk dua peringatan pada 25 Desember 2026 | Aplikasi dibuka |

Isi berkas `wilayah/<kode>.json`:

| Bidang | Tipe | Arti |
|---|---|---|
| `versi` | bilangan | Versi susunan berkas |
| `kode` | teks | Kode Kemendagri, misalnya `33.74` |
| `terbit` | waktu | Jam terbit prediksi |
| `model` | teks | Nama model yang dipakai |
| `kini` | objek | Suhu, kelembapan, awan, hujan, suhu terasa, kecepatan dan arah angin pada jam terbit |
| `ringkasan` | 4 teks | Kalimat ringkasan untuk data berumur 0–5, 6–11, 12–17, dan 18–23 jam. Tanggal ditulis sebagai penanda, misalnya `{2026-12-25}`, lalu diganti "hari ini" atau "besok" saat dibaca. |
| `hujan` | 4 bilangan | Peluang hujan (%) untuk tiap rentang 6 jam |
| `terasa` | 24 bilangan | Suhu terasa (°C) per jam |
| `enaknya` | daftar | Kegiatan, jam mulai, jam selesai, layak atau tidak, dan alasan |
| `seri.model` | objek | Suhu, kelembapan, awan, dan curah hujan per jam menurut model. Curah hujan per jam hanya dipakai untuk menentukan keadaan langit pada jam berjalan. |
| `seri.kemarin` | objek | Suhu, kelembapan, dan awan pada 24 jam sebelumnya |
| `hujan_kemarin` | 4 ya/tidak | Hujan ≥1 mm pada rentang yang sama sehari sebelumnya |
| `bmkg` | objek atau kosong | Waktu pengambilan, keadaan per rentang 6 jam, dan prakiraan BMKG per slot |

Isi satu peringatan BMKG:

| Bidang | Tipe | Arti |
|---|---|---|
| `id` | teks | Nomor resmi peringatan, dipakai agar bot tidak mengirim dua kali |
| `judul`, `isi` | teks | Teks resmi BMKG tanpa perubahan |
| `mulai`, `selesai` | waktu | Masa berlaku |
| `gambar` | alamat atau kosong | Infografis BMKG |
| `wilayah` | daftar kode | Kabupaten/kota yang terdampak |

Daftar peringatan disertai bidang `diperiksa` (waktu pemeriksaan) dan `lengkap`. Bila `lengkap` bernilai salah, ada bagian yang gagal diambil dan aplikasi mengikuti F5.4.

Versi Android tidak mengunduh berkas-berkas di atas. Isi dengan susunan yang sama dibentuk di ponsel, dari simpanan cuaca berikut:

| Bidang | Tipe | Arti |
|---|---|---|
| `awal`, `sampai` | bilangan | Jam pertama dan terakhir yang tersimpan, dihitung sejak 1 Januari 1970 UTC |
| `run`, `siap` | bilangan | Jam mulai dan jam terbit hitungan ECMWF terakhir yang sudah diunduh |
| `dicek` | bilangan | Jam terakhir pembaruan ditanyakan |
| `isi` | daftar | 14 variabel cuaca per jam untuk 40 wilayah |

### 5.6 Antarmuka

Aplikasi terdiri atas empat halaman yang dapat dibuka dari menu bawah.

| Halaman | Isi | Kebutuhan |
|---|---|---|
| Beranda | Peringatan BMKG, cuaca sekarang, ringkasan, peluang hujan, waktu terbaik, grafik suhu, prakiraan BMKG | F1, F2, F3, F5 |
| Peta | Peta 40 wilayah, penggeser waktu, animasi angin | F4 |
| Akurasi | Galat per wilayah, prediksi dan kenyataan, perbandingan model, perbandingan di bandara | F6, F7 |
| Tentang | Sumber data, batas kemampuan, mode hemat, mode gelap; tautan bot menyusul | F8, F9, M5, M7 |

Dua halaman pendukung dibuka dari beranda: pemilihan daerah (F3) dan isi peringatan BMKG (F5.2). Pada layar lebar, menu berpindah ke atas.

Dua usulan gaya beranda dibuat dengan data nyata pada tiga keadaan: pagi cerah, sore hujan, dan malam dengan peringatan BMKG.

![Usulan gaya A](gambar/usulan_gaya_a.png)

*Gambar 5.7 Usulan A: pemandangan daerah yang berubah mengikuti cuaca dan waktu*

![Usulan gaya B](gambar/usulan_gaya_b.png)

*Gambar 5.8 Usulan B: ringkasan sebagai judul, diikuti kain lurik yang menggambarkan 24 jam*

| Pertimbangan | Usulan A | Usulan B |
|---|---|---|
| Dipahami tanpa penjelasan | Ya | Perlu satu baris keterangan |
| Kecepatan membaca jawaban utama | Sedang | Cepat |
| Keterbacaan di bawah sinar matahari | Sedang | Baik |
| Suasana dan ciri daerah | Kuat | Sedang |
| Beban pembuatan | Beberapa pemandangan untuk 40 wilayah | Satu bentuk untuk semua wilayah |

**Gaya yang dipilih.** Usulan A dipilih karena paling kuat dalam suasana dan ciri daerah, sehingga mendukung daya tarik (M8). Dua kelemahannya ditangani sebagai berikut.

- Kecepatan membaca: suhu, keadaan langit, dan kalimat ringkasan terlihat tanpa menggulir layar, termasuk pada layar 320 × 568 piksel. Peluang hujan ikut terlihat mulai ukuran 360 × 740 piksel.
- Keterbacaan: warna langit dan pita keterangan disusun supaya kontras teks memenuhi WCAG 2.1 tingkat AA pada setiap waktu dan cuaca (bagian 6.4). Keterbacaan di bawah sinar matahari tetap perlu diuji pada ponsel.

Gambar 5.9 sampai 5.13 diambil dari aplikasi yang sudah jadi. Kecuali Gambar 5.11, isinya adalah prediksi yang terbit pada 25 Desember 2026 pukul 13.00 WIB.

![Empat halaman utama](gambar/aplikasi_halaman.png)

*Gambar 5.9 Empat halaman utama pada layar ponsel*

![Isi beranda](gambar/aplikasi_beranda.png)

*Gambar 5.10 Isi beranda secara utuh. Kolom kanan adalah lanjutan kolom kiri.*

Pemandangan dibentuk dari tiga hal:

1. Wilayah menentukan gambarnya (Tabel 5.2).
2. Waktu menentukan warna langit serta letak matahari dan bulan. Tinggi matahari dihitung dari tanggal dan jam, sedangkan bentuk bulan mengikuti fasenya.
3. Cuaca pada jam berjalan menentukan awan, rintik hujan, dan seberapa kelabu warnanya.

*Tabel 5.2 Pemandangan dan wilayahnya*

| Pemandangan | Wilayah |
|---|---|
| Borobudur | Kabupaten Magelang |
| Prambanan | Kabupaten Klaten dan Sleman |
| Kota | Kota Magelang, Surakarta, dan Yogyakarta |
| Dataran tinggi | Kabupaten Banjarnegara, Wonosobo, Semarang, dan Temanggung; Kota Salatiga |
| Pantai selatan | Kabupaten Cilacap, Kebumen, Purworejo, Kulon Progo, Bantul, dan Gunungkidul |
| Pantai utara | Kabupaten Rembang, Pati, Jepara, Demak, Kendal, Batang, Pekalongan, Pemalang, Tegal, dan Brebes; Kota Semarang, Pekalongan, dan Tegal |
| Sawah dan gunung | Kabupaten Banyumas, Purbalingga, Boyolali, Sukoharjo, Wonogiri, Karanganyar, Sragen, Grobogan, Blora, dan Kudus |

![Tujuh pemandangan](gambar/aplikasi_pemandangan.png)

*Gambar 5.11 Tujuh pemandangan pada berbagai waktu dan cuaca. Waktu dan cuacanya diatur sebagai contoh, dan tulisannya disembunyikan.*

![Halaman pendukung dan layar laptop](gambar/aplikasi_pendukung.png)

*Gambar 5.12 Pemilihan daerah, peringatan BMKG yang sedang berlaku pada 25 Desember 2026, dan tampilan di laptop*

**Keterangan pada halaman.** Setiap bagian diberi keterangan singkat supaya dapat dipahami tanpa penjelasan lisan. Peta menampilkan angka ke-40 wilayah sekaligus; kota yang terlalu kecil digambar sebagai bulatan yang memuat angkanya. Di bawahnya tertulis arti angka, warna, dan tanda, serta kegunaan penggeser waktu. Beranda memuat daftar "Arti angka dan gambarnya", antara lain tentang jam data, suhu terasa, beda gerimis dan hujan lebat, serta kartu peringatan.

**Logo dan gerak pembuka.** Logo menggambarkan matahari di balik gunung dan perbukitan hijau, sehingga aplikasi mudah dikenali sebagai aplikasi cuaca. Gambarnya berupa vektor buatan sendiri. Logo yang menampilkan candi sempat dibuat, tetapi diganti karena tidak memberi kesan cuaca.

![Logo dan gerak pembuka](gambar/aplikasi_pembuka.png)

*Gambar 5.13 Logo dan urutan gerak pembuka, dihitung sejak aplikasi mulai dibuka*

Judul tampil lebih dahulu, lalu tirainya naik dan isi halaman muncul berurutan. Bagian di bawah layar muncul saat digulir. Tirai terangkat begitu data siap, paling cepat 1,1 detik setelah dibuka, dan sentuhan pada layar mempercepatnya. Bila data belum datang, tirai tetap terangkat setelah sekitar 3 detik. Seluruh gerak selesai dalam waktu sekitar 4 detik, kemudian halaman diam sesuai M4. Dalam mode hemat, isi langsung tampil tanpa gerak.

### 5.7 Penghematan kuota dan baterai

| Cara | Kebutuhan |
|---|---|
| Unduhan pertama dibatasi 200 KB. Proses build gagal bila batas ini terlampaui. | M3 |
| Beranda hanya mengunduh data satu wilayah. Data peta dan angin baru diunduh saat peta dibuka. | M3 |
| Server tidak ditanya selama data tersimpan belum berumur satu jam. Sesudah itu, data yang belum berubah dijawab tanpa isi (status 304). | M3 |
| Pemandangan, ikon menu, dan grafik digambar oleh kode sebagai SVG. Gambar yang diunduh hanya logo, 25 KB untuk semua ukuran. | M3 |
| Versi Android hanya mengunduh jam yang berubah sejak hitungan ECMWF terakhir, beserta beberapa jam berikutnya. | M3 |
| Gerak pembuka berhenti sendiri dalam waktu sekitar 4 detik, lalu beranda diam. Animasi angin hanya ada di peta, dibatasi 24 gambar per detik, dan berhenti sendiri setelah 20 detik. | M4 |
| GPS hanya menyala setelah diminta dan mati begitu wilayahnya pasti, paling lama 8 detik setelah posisi pertama. | M4 |
| Pemberitahuan dikirim lewat Telegram, sehingga aplikasi tidak perlu berjalan di latar belakang. | M4 |
| Mode hemat menghilangkan semua animasi dan unduhan data angin. | M5 |

### 5.8 Perangkat lunak

| Bagian | Dibuat dengan |
|---|---|
| Halaman web | Preact 11 dan Vite 8; grafik, peta, serta pemandangan ditulis sendiri dalam SVG |
| Mode tanpa sinyal | Service worker dan Cache Storage milik browser |
| Penyaji data dan pembaca peringatan BMKG | JavaScript dengan antarmuka Request dan Response standar, supaya kode yang berjalan di laptop dapat dipakai juga di Cloudflare Workers |
| Prediksi, kalibrasi, ringkasan, dan akurasi di server | Python dan PyTorch |
| Prediksi dan ringkasan di ponsel (versi Android) | JavaScript, dengan bobot yang diekspor dari PyTorch |
| Pembungkus Android | Java dan WebView bawaan Android, disusun dengan Android SDK tanpa Gradle |
| Logo | Gambar vektor (SVG) buatan sendiri |

Susunan kode dan cara menjalankannya dijelaskan di [app/README.md](../app/README.md).

## 6. Rencana pengujian

### 6.1 Uji fungsi (black-box)

Kolom hasil diisi saat pengujian.

| No. | Kriteria | Skenario | Hasil yang diharapkan | Hasil |
|---|---|---|---|---|
| 1 | F1.1–F1.4 | Buka beranda dengan data terbaru | Semua unsur tampil dan sama dengan isi berkas data | |
| 2 | F1.5 | Data terbit pukul 21.00, dibuka pukul 00.30 | "Besok" pada malam sebelumnya berubah menjadi "hari ini" | |
| 3 | F2.1 | Data dengan pagi kering | Rentang waktu dan alasan tampil untuk tiap kegiatan | |
| 4 | F2.2 | Data dengan semua peluang hujan ≥35% | Muncul "belum ada waktu yang pas" beserta pilihan terbaiknya | |
| 5 | F3.1 | Cari "klat" | Kabupaten Klaten muncul dan dapat dipilih | |
| 6 | F3.2 | Izin lokasi diberikan saat berada di Kota Yogyakarta | Kota Yogyakarta terpilih | |
| 7 | F3.3 | Izin lokasi ditolak | Diarahkan ke pemilihan manual | |
| 8 | F3.3 | Posisi berada di Surabaya | Muncul pemberitahuan di luar cakupan, lalu pemilihan manual | |
| 9 | F3.4 | Tambah favorit keenam | Ditolak dengan penjelasan; lima favorit lama tetap ada | |
| 10 | F4.1, F4.2 | Ganti variabel dan geser waktu dari 0 ke 24 jam | Warna, angka ke-40 wilayah, keterangan, dan jam ikut berubah | |
| 11 | F4.3 | Ketuk satu wilayah | Nama dan nilai tampil; beranda wilayah tersebut dapat dibuka | |
| 12 | F4.4 | Biarkan peta selama 20 detik, lalu putar lagi | Animasi berhenti, kemudian berjalan lagi | |
| 13 | F5.1 | Data BMKG tersedia | Prakiraan BMKG tampil pada jam yang sama | |
| 14 | F5.1 | Data BMKG tidak tersedia | Beranda tetap berfungsi dan menyatakan data BMKG belum ada | |
| 15 | F5.2 | Ada peringatan untuk wilayah ini | Teks resmi, sumber, dan masa berlaku tampil utuh | |
| 16 | F5.2 | Ada peringatan hanya untuk wilayah lain | Tidak tampil di beranda wilayah ini | |
| 17 | F5.3 | Peringatan tersimpan sudah habis masa berlakunya, ponsel tanpa sinyal | Peringatan tidak tampil | |
| 18 | F5.4 | Layanan BMKG gagal dihubungi | Muncul "peringatan BMKG belum bisa diperiksa" | |
| 19 | F6.1, F6.2, F6.4 | Buka halaman Akurasi | Angka sama dengan berkas akurasi, termasuk tebakan "sama seperti kemarin" | |
| 20 | F6.3 | Buka perbandingan BMKG | Hanya Bandara Ahmad Yani dan YIA yang tampil | |
| 21 | F7.1 | Buka perbandingan model, dengan dan tanpa data BMKG | Tiga garis tampil; tanpa data BMKG tersisa dua garis | |
| 22 | F8.1 | Daftar dengan kode undangan benar, lalu salah | Kode benar diterima, kode salah ditolak | |
| 23 | F8.2 | Tunggu pukul 05.30 WIB | Ringkasan diterima dengan kalimat yang sama seperti di aplikasi | |
| 24 | F8.3 | Satu peringatan terbaca pada dua pemeriksaan | Hanya satu pesan yang dikirim | |
| 25 | F8.4 | Kirim `/berhenti` | Data terhapus dan tidak ada pesan berikutnya | |
| 26 | F9.1, F9.2 | Buka Tentang dan beranda | Sumber, batasan, dan label penelitian tampil | |
| 27 | F3.5 | Posisi di Kota Surakarta dekat perbatasan, dengan ketelitian 2 km | Aplikasi menanyakan wilayahnya, lalu memakai pilihan pengguna | |
| 28 | F1.6, F4.5 | Buka beranda dan peta | Setiap bagian memiliki keterangan; warna, tanda, dan penggeser waktu dijelaskan | |
| 29 | M5 | Buka aplikasi dengan dan tanpa mode hemat | Tanpa mode hemat, gerak pembuka berjalan lalu berhenti; dengan mode hemat, isi langsung tampil | |
| 30 | F9.3 | Pasang versi baru di ponsel yang sudah memiliki versi lama | Tetap ada satu aplikasi, nomor versinya berganti, serta wilayah dan favorit tidak berubah | |

Kasus uji untuk F7.2 ditambahkan setelah fiturnya dipasang.

### 6.2 Uji mutu

Setiap kebutuhan M1–M11 diukur dengan cara pada tabel di bagian 4. Uji baterai memakai satu ponsel Android dengan kecerahan layar tetap. Setiap keadaan berikut dijalankan 30 menit dan diulang tiga kali:

1. halaman kosong sebagai pembanding;
2. beranda diam;
3. peta dengan animasi angin yang diputar ulang;
4. peta dalam mode hemat.

### 6.3 Uji pengguna

Sebanyak 20–30 responden memakai aplikasi selama 7 hari, lalu mengisi:

1. System Usability Scale atau SUS (Brooke, 1996) untuk kemudahan pemakaian;
2. UEQ-S (Schrepp dkk., 2017) untuk pengalaman pemakaian, dibaca dengan tolok ukur Hinderks dkk. (2018);
3. tiga pertanyaan manfaat harian:
   - Berapa hari dalam seminggu ini aplikasi membantu Anda mengambil keputusan?
   - Bagian mana yang paling sering Anda lihat?
   - Apakah saran waktu untuk menjemur, berolahraga, dan naik motor sesuai dengan kebiasaan Anda?

### 6.4 Pemeriksaan awal

Pemeriksaan ini dilakukan pada 25 dan 26 Desember 2026 di laptop, dengan browser Microsoft Edge dan data nyata, untuk memastikan aplikasi siap diuji. Servernya masih lokal. Versi Android juga dicoba di satu ponsel, dan percobaan itu menemukan bahwa posisi di Kota Surakarta terbaca sebagai Kabupaten Karanganyar. Penyebabnya, yaitu batas wilayah yang terlalu disederhanakan, sudah diperbaiki. Empat kekurangan lain juga ditemukan di ponsel dan sudah diperbaiki: angka sebagian wilayah tidak tampil di peta, isi halaman yang digulir bertumpuk dengan bilah status, jam pada peta berubah saat halaman digulir dari penggesernya, dan batang gulir terlihat selama animasi pembuka. Hasil di bawah ini tidak menggantikan pengujian pada bagian 6.1 sampai 6.3.

| Kode | Yang diperiksa | Hasil |
|---|---|---|
| F1–F6, F7.1, F9 | 79 pemeriksaan otomatis di browser, antara lain: lokasi diizinkan, ditolak, dan di luar cakupan; pencarian dan favorit; data berumur 0 sampai lebih dari 24 jam; peringatan BMKG yang berlaku, untuk daerah lain, sudah berakhir, dan tidak dapat diperiksa | Semua sesuai harapan |
| F3.2, F3.3, F3.5 | 17 pemeriksaan dengan posisi tiruan: tengah kota, dekat perbatasan, posisi kasar, izin ditolak, izin dibiarkan, dan di luar cakupan | Semua sesuai harapan |
| F3.2, F3.5 | 4.800 posisi acak di 40 wilayah, ditambah galat sesuai ketelitiannya | Pada ketelitian 20–500 m, wilayahnya tidak pernah salah tanpa bertanya. Pada ketelitian 2 km, 0,3% salah dan pada 44% posisi aplikasi bertanya. |
| F4.1 | Angka pada peta untuk empat variabel dan tiga jam, pada enam lebar layar dari 320 sampai 1.280 piksel | Ke-40 angka selalu tampil dan tidak ada yang bertumpuk |
| F4.2 | Penggeser waktu dengan sentuhan: digeser, diketuk, dan tersentuh saat halaman digulir | Jam hanya berubah saat penggeser digeser atau diketuk |
| M2 | Beranda dibuka pertama kali pada simulasi 4G dengan prosesor diperlambat empat kali, median 5 kali | Isi terlihat dalam 1,1 detik (9 Mbps) dan 1,3 detik (1,6 Mbps), termasuk gerak pembuka |
| M2 | Lighthouse dengan simulasi ponsel 4G, median 3 kali | Skor kinerja 99 dan skor aksesibilitas 100 |
| M3 | Unduhan pertama versi web | 117 KB terkompresi, 25 KB di antaranya logo |
| M3 | Isi data versi web untuk 300 kali buka dalam sebulan, dihitung dari ukuran berkas | 0,5 MB bila hanya beranda; 2,1 MB bila peta selalu ikut dibuka. Kepala permintaan dan pembukaan sambungan belum terhitung. |
| M3 | Unduhan versi Android untuk 10 kali buka sehari selama 30 hari, dihitung dari ukuran unduhan yang terukur dan jadwal pembaruan ECMWF | 5,3 MB, yaitu 2,1 MB daftar peringatan BMKG, 1,6 MB data cuaca, 0,8 MB prakiraan ECMWF, dan 0,8 MB prakiraan BMKG serta keterangan pembaruan. Angka ini sedikit melebihi batas 5 MB; sebelum prakiraan ECMWF ditambahkan, hitungannya 4,5 MB. Isi peringatan menambah 2–11 KB untuk tiap peringatan baru. Pembukaan sambungan belum terhitung. |
| M3 | Simpanan cuaca versi Android pada 6.000 kali buka tiruan, termasuk saat sinyal terputus | Isinya selalu sama dengan mengunduh semuanya |
| Versi Android | Prediksi di ponsel dibandingkan dengan program Python untuk 40 wilayah | Selisih terbesar 0,01 |
| M4 | Beranda yang diam selama 10 detik | Tidak ada permintaan jaringan, timer, atau penggambaran ulang |
| M4 | Animasi angin | Berhenti pada detik ke-20 dan saat halaman tidak terlihat |
| M5 | Penghemat data ponsel, pengurangan animasi, dan sakelar di halaman Tentang | Ketiganya menghilangkan animasi, termasuk gerak pembuka, serta unduhan data angin |
| M6 | Jaringan dimatikan | Data terakhir tetap tampil beserta umurnya |
| M7 | Kontras 5.053 potongan teks pada 67 gabungan halaman, waktu, dan cuaca | Semua memenuhi batas tingkat AA. Enam angka peta semula ditandai karena ada garis batas di sebelahnya; terhadap warna wilayahnya sendiri, kontras angka paling rendah 4,68. |
| M7 | Lebar layar 320 sampai 1.920 piksel | Tidak ada halaman yang perlu digeser mendatar |
| M7 | Layar sentuh pada tiruan ponsel Android (mesin Chromium) dan iPhone (mesin WebKit) | Semua halaman tampil dan dapat dipakai |
| M10 | Lalu lintas jaringan dan isi penyimpanan saat lokasi dipakai | Koordinat tidak terkirim dan tidak tersimpan |

## Rujukan

- Brooke, J. (1996). SUS: A "quick and dirty" usability scale. Dalam *Usability Evaluation in Industry*. CRC Press. https://doi.org/10.1201/9781498710411-35
- Hinderks, A., Schrepp, M., & Thomaschewski, J. (2018). A benchmark for the short version of the User Experience Questionnaire. *Proceedings of the 14th International Conference on Web Information Systems and Technologies*, 373–377. https://doi.org/10.5220/0007188303730377
- Rothfusz, L. P. (1990). *The heat index equation*. National Weather Service Technical Attachment SR 90-23. Rumusnya dimuat di https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml
- Schrepp, M., Hinderks, A., & Thomaschewski, J. (2017). Design and evaluation of a short version of the User Experience Questionnaire (UEQ-S). *International Journal of Interactive Multimedia and Artificial Intelligence, 4*(6), 103–108. https://doi.org/10.9781/ijimai.2017.09.001
- Steadman, R. G. (1979). The assessment of sultriness. Part I: A temperature-humidity index based on human physiology and clothing science. *Journal of Applied Meteorology, 18*(7), 861–873. https://doi.org/10.1175/1520-0450(1979)018%3C0861:TAOSPI%3E2.0.CO;2
- Undang-Undang Republik Indonesia Nomor 31 Tahun 2009 tentang Meteorologi, Klimatologi, dan Geofisika.
- Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. *Proceedings of the Eighth ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, 694–699. https://doi.org/10.1145/775047.775151
