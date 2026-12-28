# Dampak masukan realtime yang belum final

Dibuat oleh `scripts/compare_live_inputs.py` dari 253 waktu terbit (2026-10-13 s.d. 2026-12-23), 40 lokasi.

Model, waktu, dan targetnya sama; yang berbeda hanya masukannya. *Live* = prediksi yang terarsip, *final* = dijalankan ulang dengan data yang sudah final.

Sejak 16 Desember 2026 Open-Meteo mengoreksi suhu ke ketinggian lokasi (`config/koreksi_suhu.csv`). Untuk prediksi sebelum tanggal itu koreksinya dibatalkan dari data final, sehingga tidak ikut terhitung sebagai selisih masukan.

## Selisih masukan pada jam terbit (live − final)

| variabel             |     n |   bias |   MAE |
|:---------------------|------:|-------:|------:|
| Suhu (°C)            | 11160 |  -0.29 |  0.52 |
| Kelembapan (poin)    | 11160 |   0.94 |  3.15 |
| Tutupan awan (poin)  | 11160 |  -1.48 | 12.92 |
| Curah hujan (mm/jam) | 11160 |   0.01 |  0.25 |

## MAE prediksi terhadap IFS final

### Suhu (°C)

| horizon   |   mae_live |   mae_final |   selisih_pct |   hari |   p_value |
|:----------|-----------:|------------:|--------------:|-------:|----------:|
| 1 jam     |      0.590 |       0.432 |         +36.5 |     68 |     0.000 |
| 2–6 jam   |      0.727 |       0.674 |          +7.9 |     68 |     0.000 |
| 7–12 jam  |      0.808 |       0.799 |          +1.1 |     68 |     0.024 |
| 13–24 jam |      0.757 |       0.735 |          +3.1 |     68 |     0.000 |

### Kelembapan (poin)

| horizon   |   mae_live |   mae_final |   selisih_pct |   hari |   p_value |
|:----------|-----------:|------------:|--------------:|-------:|----------:|
| 1 jam     |      3.495 |       2.529 |         +38.2 |     68 |     0.000 |
| 2–6 jam   |      4.326 |       4.171 |          +3.7 |     68 |     0.000 |
| 7–12 jam  |      4.974 |       4.985 |          -0.2 |     68 |     0.516 |
| 13–24 jam |      4.754 |       4.744 |          +0.2 |     68 |     0.294 |

### Tutupan awan (poin)

| horizon   |   mae_live |   mae_final |   selisih_pct |   hari |   p_value |
|:----------|-----------:|------------:|--------------:|-------:|----------:|
| 1 jam     |     14.339 |      10.936 |         +31.1 |     68 |     0.000 |
| 2–6 jam   |     18.655 |      17.866 |          +4.4 |     68 |     0.006 |
| 7–12 jam  |     20.233 |      19.858 |          +1.9 |     68 |     0.018 |
| 13–24 jam |     20.653 |      20.385 |          +1.3 |     68 |     0.032 |

### Curah hujan (mm/jam)

| horizon   |   mae_live |   mae_final |   selisih_pct |   hari |   p_value |
|:----------|-----------:|------------:|--------------:|-------:|----------:|
| 1 jam     |      0.228 |       0.185 |         +23.0 |     68 |     0.000 |
| 2–6 jam   |      0.264 |       0.260 |          +1.5 |     68 |     0.218 |
| 7–12 jam  |      0.301 |       0.302 |          -0.4 |     68 |     0.960 |
| 13–24 jam |      0.270 |       0.272 |          -0.9 |     68 |     0.131 |

p_value dari uji Diebold–Mariano pada rerata galat per hari terbit.

Masukan final baru tersedia beberapa jam setelah prediksi dibuat, jadi kolom *final* bukan target yang bisa dicapai saat operasi. Kolom itu setara dengan cara model dinilai pada data uji.

Sumber: Open-Meteo (CC-BY 4.0).
