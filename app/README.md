# Aplikasi WhoCry

Cuaca 24 jam ke depan untuk 40 kabupaten/kota di Jawa Tengah dan DIY, dari rata-rata model GRU hasil penelitian dan prakiraan ECMWF.
Kebutuhan dan rancangannya ada di [docs/kebutuhan_aplikasi.md](../docs/kebutuhan_aplikasi.md).

Kode yang sama menghasilkan dua versi:

| Versi | Data | Prediksi dihitung di |
|---|---|---|
| Android | Langsung dari Open-Meteo dan BMKG, tanpa server | HP |
| Web | Dari server; di laptop, dari `data/live/app/` | Server |

Keduanya perlu Node.js 22.12 atau lebih baru, serta Python dengan paket di `requirements.txt` dan PyTorch.

## Memasang di HP Android

Perlu juga Android Studio, karena SDK dan Java-nya ikut dipakai.

```bash
git fetch origin data-live data-bmkg   # model dan arsip prediksi terbaru
cd app
npm install
npm run data                           # siapkan model dan angka akurasi, 1–3 menit
npm run apk
```

Model dan angka akurasi ikut dibawa di dalam APK. Ulangi langkah ini bila ingin memperbaruinya; data cuaca di HP selalu diambil sendiri.

- **Lewat kabel:** nyalakan Debugging USB di HP dan sambungkan sebelum menjalankan perintahnya. Aplikasinya langsung terpasang.
- **Tanpa kabel:** kirim `dist-hp/WhoCry.apk` ke HP, lalu buka berkasnya di sana.

Versi baru menimpa versi yang sudah terpasang. Daerah dan favorit yang tersimpan tidak hilang.

Android hanya menerima versi baru yang ditandatangani dengan kunci yang sama, yaitu `.android/debug.keystore` di folder pengguna laptop.
Simpan salinannya di tempat aman dan jangan masukkan ke GitHub. Bila kuncinya hilang, WhoCry di HP harus dihapus dulu sebelum
versi berikutnya bisa dipasang.

`npm run apk -- uji` membuat versi yang bisa diperiksa dari `chrome://inspect` di laptop. Versi ini jangan dibagikan.

## Menjalankan versi web di laptop

```bash
git fetch origin data-live data-bmkg   # model dan arsip prediksi terbaru
cd app
npm install
npm run data                           # ambil data terbaru, 1–3 menit
npm run dev                            # lalu buka alamat yang muncul
```

Prediksi berlaku 24 jam. Jalankan `npm run data` lagi untuk memperbaruinya; halaman yang terbuka cukup dimuat ulang.

## Perintah lain

| Perintah | Kegunaan |
|---|---|
| `npm run build` | Membuat versi web yang jadi di `dist/`. Gagal bila unduhan pertama melebihi 200 KB terkompresi. |
| `npm run preview` | Menjalankan versi web yang jadi, termasuk mode tanpa sinyal. |
| `npm test` | Menguji penyaji data, pembaca peringatan, simpanan cuaca di HP, pencarian daerah, waktu, dan warna. |
| `npm run peta` | Menyusun ulang `src/peta-wilayah.json` dari `config/wilayah.geojson`, termasuk letak angka tiap wilayah. |
| `python alat/ikon.py` | Membuat semua ukuran ikon dari `alat/logo.webp`. |

`tests/test_app_hitung.py` memastikan hitungan di HP sama dengan program Python. Jalankan lewat `pytest` dari folder utama.

## Susunan

```
src/main.jsx              pindah halaman, keadaan bersama, gerak pembuka
src/halaman/              Beranda, Peta, Akurasi, Tentang, PilihWilayah, Peringatan
src/komponen/             grafik, ikon, bingkai pemandangan
src/pemandangan.js        tujuh pemandangan (SVG)
src/suasana.js            jam dan cuaca menjadi warna, letak matahari, dan bentuk bulan
src/letak.js              posisi GPS menjadi daerah, dihitung di perangkat
src/data.js               menyimpan data dan pilihan pengguna, menentukan kapan bertanya lagi
src/minta.js              sumber data versi web: server
src/hitung/minta.js       sumber data versi Android: Open-Meteo dan BMKG; merata-ratakan GRU dan ECMWF
src/hitung/gudang.js      simpanan cuaca di HP; hanya mengunduh jam yang berubah
src/hitung/model.js       model GRU dalam JavaScript
src/hitung/olah.js        peluang hujan, ringkasan, dan waktu terbaik; sama dengan app_data.py
src/sw.js                 membuat versi web tetap terbuka tanpa sinyal
android/                  pembungkus Android: satu layar WebView, izin, ikon
alat/apk.mjs              menyusun dan memasang APK tanpa Gradle
alat/logo.svg             gambar asli logo; logo.webp adalah hasil ekspornya, 1536 x 1536 piksel
../worker/app.js          penyaji data; dipakai server lokal, versi Android, dan nanti Cloudflare
../worker/peringatan.js   pembaca peringatan dini BMKG
../src/whocry/realtime/app_data.py   penyusun berkas JSON untuk versi web
```

Data lokal di `data/live/app/`, hasil build, dan bobot model di `src/hitung/model/` tidak ikut ke GitHub.
