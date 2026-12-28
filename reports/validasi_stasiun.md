# Validasi terhadap stasiun cuaca

Dibuat oleh `scripts/validate_stations.py`. Bias = sumber − stasiun.

## 1. Mutu data (2023–2024)

IFS adalah data latih WhoCry. Nilai grid diambil pada koordinat stasiun.

### Suhu (°C)

| stasiun               | sumber   |     n |   bias |   MAE |
|:----------------------|:---------|------:|-------:|------:|
| Tegal                 | IFS      |  5451 |  -1.21 |  1.37 |
| Tegal                 | ERA5     |  5451 |   0.05 |  0.85 |
| Cilacap               | IFS      |  7050 |  -1.15 |  1.26 |
| Cilacap               | ERA5     |  7050 |  -0.64 |  1.01 |
| Semarang (kota)       | IFS      |  5576 |  -1.04 |  1.57 |
| Semarang (kota)       | ERA5     |  5576 |  -0.32 |  0.78 |
| Semarang (Ahmad Yani) | IFS      | 16634 |  -0.74 |  1.23 |
| Semarang (Ahmad Yani) | ERA5     | 16634 |  -0.03 |  0.71 |

### Kelembapan (poin)

| stasiun               | sumber   |     n |   bias |   MAE |
|:----------------------|:---------|------:|-------:|------:|
| Tegal                 | IFS      |  5443 |   2.19 |  5.79 |
| Tegal                 | ERA5     |  5443 |   5.45 |  6.46 |
| Cilacap               | IFS      |  7048 |   1.24 |  4.66 |
| Cilacap               | ERA5     |  7048 |   2.43 |  4.85 |
| Semarang (kota)       | IFS      |  5575 |   2.43 |  7.36 |
| Semarang (kota)       | ERA5     |  5575 |   3.92 |  5.95 |
| Semarang (Ahmad Yani) | IFS      | 16631 |   0.05 |  6.71 |
| Semarang (Ahmad Yani) | ERA5     | 16631 |   1.60 |  5.32 |

### Tutupan awan (poin)

| stasiun               | sumber   |    n |   bias |   MAE |
|:----------------------|:---------|-----:|-------:|------:|
| Tegal                 | IFS      | 5456 |   6.45 | 26.21 |
| Tegal                 | ERA5     | 5456 |   7.84 | 20.75 |
| Cilacap               | IFS      | 7050 |  10.01 | 25.03 |
| Cilacap               | ERA5     | 7050 |  10.47 | 22.60 |
| Semarang (kota)       | IFS      | 5578 |   5.23 | 26.98 |
| Semarang (kota)       | ERA5     | 5578 |   3.15 | 22.07 |
| Semarang (Ahmad Yani) | IFS      | 7414 |   3.73 | 27.38 |
| Semarang (Ahmad Yani) | ERA5     | 7414 |   1.92 | 23.87 |

### Hari hujan lebat (≥ 50 mm / 24 jam)

| stasiun               | sumber   |   tercatat stasiun |   tertangkap sumber |
|:----------------------|:---------|-------------------:|--------------------:|
| Tegal                 | IFS      |                  6 |                   0 |
| Tegal                 | ERA5     |                  6 |                   1 |
| Cilacap               | IFS      |                 20 |                   1 |
| Cilacap               | ERA5     |                 20 |                   1 |
| Semarang (kota)       | IFS      |                 16 |                   0 |
| Semarang (kota)       | ERA5     |                 16 |                   1 |
| Semarang (Ahmad Yani) | IFS      |                 15 |                   0 |
| Semarang (Ahmad Yani) | ERA5     |                 15 |                   1 |

## 2. Mutu prediksi (2026-10-12 s.d. 2026-12-12)

Prediksi realtime WhoCry dan prakiraan BMKG terakhir yang sudah terbit, dinilai pada jam yang sama.

### Semarang (Ahmad Yani) — Suhu (°C)

1821 pasangan dari 230 waktu terbit.

| sumber                          |   bias |   MAE |   mae 1–6 jam |   mae 7–12 jam |   mae 13–24 jam |
|:--------------------------------|-------:|------:|--------------:|---------------:|----------------:|
| WhoCry                          |  -0.77 |  1.31 |          1.17 |           1.40 |            1.33 |
| BMKG                            |  -1.16 |  1.62 |          1.48 |           1.62 |            1.70 |
| Nilai stasiun 24 jam sebelumnya |  -0.02 |  1.05 |          1.02 |           1.08 |            1.04 |
| IFS (target latih WhoCry)       |   0.00 |  0.91 |          0.88 |           0.97 |            0.89 |
| WhoCry + koreksi bias           |  -0.03 |  1.05 |          0.96 |           1.13 |            1.06 |

### Semarang (Ahmad Yani) — Kelembapan (poin)

1821 pasangan dari 230 waktu terbit.

| sumber                          |   bias |   MAE |   mae 1–6 jam |   mae 7–12 jam |   mae 13–24 jam |
|:--------------------------------|-------:|------:|--------------:|---------------:|----------------:|
| WhoCry                          |  -2.01 |  7.12 |          6.82 |           7.59 |            7.04 |
| BMKG                            |   0.40 |  7.31 |          7.04 |           7.70 |            7.25 |
| Nilai stasiun 24 jam sebelumnya |  -0.18 |  7.35 |          7.68 |           7.20 |            7.27 |
| IFS (target latih WhoCry)       |  -4.34 |  7.56 |          7.40 |           7.80 |            7.51 |
| WhoCry + koreksi bias           |  -2.03 |  6.85 |          6.42 |           7.13 |            6.92 |

### Yogyakarta (YIA) — Suhu (°C)

1826 pasangan dari 230 waktu terbit.

| sumber                          |   bias |   MAE |   mae 1–6 jam |   mae 7–12 jam |   mae 13–24 jam |
|:--------------------------------|-------:|------:|--------------:|---------------:|----------------:|
| WhoCry                          |  -0.63 |  0.98 |          1.01 |           0.95 |            0.99 |
| BMKG                            |  -1.04 |  1.58 |          1.51 |           1.57 |            1.62 |
| Nilai stasiun 24 jam sebelumnya |  -0.04 |  0.72 |          0.73 |           0.72 |            0.71 |
| IFS (target latih WhoCry)       |  -0.57 |  0.94 |          0.96 |           0.93 |            0.93 |

### Yogyakarta (YIA) — Kelembapan (poin)

1826 pasangan dari 230 waktu terbit.

| sumber                          |   bias |   MAE |   mae 1–6 jam |   mae 7–12 jam |   mae 13–24 jam |
|:--------------------------------|-------:|------:|--------------:|---------------:|----------------:|
| WhoCry                          |   2.30 |  4.59 |          4.80 |           4.28 |            4.64 |
| BMKG                            |   3.99 |  6.38 |          6.28 |           6.33 |            6.45 |
| Nilai stasiun 24 jam sebelumnya |  -0.18 |  3.57 |          3.50 |           3.63 |            3.57 |
| IFS (target latih WhoCry)       |   2.67 |  5.12 |          5.07 |           5.12 |            5.14 |

### Uji Diebold–Mariano terhadap BMKG

Statistik negatif berarti A lebih akurat. Galat dirata-ratakan per hari terbit.

| stasiun               | variabel             | A                     | B    |   hari |   dm_stat |   p_value |
|:----------------------|:---------------------|:----------------------|:-----|-------:|----------:|----------:|
| Semarang (Ahmad Yani) | temperature_2m       | WhoCry                | BMKG |     60 |    -4.857 |     0.000 |
| Semarang (Ahmad Yani) | temperature_2m       | WhoCry + koreksi bias | BMKG |     60 |    -6.886 |     0.000 |
| Semarang (Ahmad Yani) | relative_humidity_2m | WhoCry                | BMKG |     60 |    -1.328 |     0.184 |
| Semarang (Ahmad Yani) | relative_humidity_2m | WhoCry + koreksi bias | BMKG |     60 |    -2.115 |     0.034 |
| Yogyakarta (YIA)      | temperature_2m       | WhoCry                | BMKG |     60 |   -15.465 |     0.000 |
| Yogyakarta (YIA)      | relative_humidity_2m | WhoCry                | BMKG |     60 |    -7.522 |     0.000 |

## Batasan

- Stasiun adalah satu titik, sedangkan grid IFS mewakili luasan sekitar 9 km. Sebagian selisih berasal dari sini.
- Semua stasiun berada di dataran rendah dekat pantai. Hasil ini tidak mewakili wilayah pegunungan.
- ERA5 ikut mengasimilasi laporan stasiun, sehingga perbandingannya tidak sepenuhnya independen.
- Suhu METAR dibulatkan ke 1 °C.
- Masukan suhu WhoCry sampai 15 Desember 2026 belum dikoreksi Open-Meteo ke ketinggian wilayah, sedangkan IFS di sini sudah. Di Kota Semarang
  bedanya 0,2 °C (WhoCry lebih dingin), di Kulon Progo tidak ada.
- Tutupan awan stasiun adalah taksiran pengamat dalam okta (kelipatan 12,5 poin).

Sumber: NOAA ISD, Iowa Environmental Mesonet, Open-Meteo (CC-BY 4.0), BMKG.
