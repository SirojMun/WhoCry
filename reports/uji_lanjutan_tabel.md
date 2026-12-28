# Tabel uji lanjutan

Dibuat oleh `scripts/follow_up_report.py` menurut [rancangan](uji_lanjutan_rancangan.md).

## Uji 1. WhoCry lawan prakiraan ECMWF

261 prakiraan ECMWF, 62.640 prakiraan WhoCry pada waktu terbit yang sama. Dikeluarkan karena jawabannya berasal dari prakiraan yang sama: 2.0% pasangan, dari 50 prakiraan sebelum 30-09-2025 dan 1 sesudahnya.

### Skor (persen terhadap naif terbaik, negatif = lebih baik)

|                   |   MAE utama |   RMSE utama |   MAE tanpa pengecualian |   RMSE tanpa pengecualian |   MAE sejak 30-9-2025 |   RMSE sejak 30-9-2025 |
|:------------------|------------:|-------------:|-------------------------:|--------------------------:|----------------------:|-----------------------:|
| Gabungan          |       -19.7 |        -20.6 |                    -22.5 |                     -22.3 |                 -19.0 |                  -19.7 |
| Gabungan GRU      |       -18.9 |        -20.4 |                    -21.6 |                     -22.0 |                 -18.1 |                  -19.5 |
| XGBoost final     |       -17.6 |        -19.3 |                    -17.8 |                     -19.5 |                 -17.6 |                  -19.1 |
| ECMWF             |       -15.2 |        -10.3 |                    -20.2 |                     -12.6 |                 -14.3 |                   -8.9 |
| GRU final         |       -13.3 |        -16.4 |                    -13.4 |                     -16.5 |                 -12.9 |                  -16.0 |
| XGBoost live      |        -9.8 |        -12.7 |                    -11.1 |                     -13.5 |                  -9.3 |                  -12.2 |
| GRU live          |        -7.0 |        -11.1 |                     -7.9 |                     -11.7 |                  -6.0 |                  -10.4 |
| Nilai 24 jam lalu |       +22.6 |        +21.5 |                    +22.6 |                     +21.6 |                 +20.9 |                  +19.8 |
| Klimatologi       |       +26.4 |        +13.5 |                    +26.4 |                     +13.5 |                 +29.4 |                  +16.0 |
| Nilai terakhir    |       +85.3 |        +76.7 |                    +85.3 |                     +77.0 |                 +91.2 |                  +81.5 |

### Selisih skor

Selisih galat a terhadap b dalam persen; negatif berarti a lebih baik. Diebold–Mariano per prakiraan ECMWF, FDR 5%.

**Utama**

| ukuran   | a            | b             |   selisih |     p | nyata   |   n |
|:---------|:-------------|:--------------|----------:|------:|:--------|----:|
| MAE      | XGBoost live | ECMWF         |     6.380 | 0.000 | ya      | 261 |
| MAE      | Gabungan     | ECMWF         |    -5.234 | 0.000 | ya      | 261 |
| MAE      | Gabungan     | XGBoost live  |   -10.917 | 0.000 | ya      | 261 |
| MAE      | GRU live     | ECMWF         |     9.782 | 0.000 | ya      | 261 |
| MAE      | XGBoost live | GRU live      |    -3.100 | 0.000 | ya      | 261 |
| MAE      | XGBoost live | XGBoost final |     9.462 | 0.000 | ya      | 261 |
| MAE      | GRU live     | GRU final     |     7.305 | 0.000 | ya      | 261 |
| RMSE     | XGBoost live | ECMWF         |    -2.687 | 0.000 | ya      | 261 |
| RMSE     | Gabungan     | ECMWF         |   -11.456 | 0.000 | ya      | 261 |
| RMSE     | Gabungan     | XGBoost live  |    -9.011 | 0.000 | ya      | 261 |
| RMSE     | GRU live     | ECMWF         |    -0.903 | 0.038 | ya      | 261 |
| RMSE     | XGBoost live | GRU live      |    -1.800 | 0.000 | ya      | 261 |
| RMSE     | XGBoost live | XGBoost final |     8.258 | 0.000 | ya      | 261 |
| RMSE     | GRU live     | GRU final     |     6.369 | 0.000 | ya      | 261 |

**Tanpa pengecualian**

| ukuran   | a            | b             |   selisih |     p | nyata   |   n |
|:---------|:-------------|:--------------|----------:|------:|:--------|----:|
| MAE      | XGBoost live | ECMWF         |    11.422 | 0.000 | ya      | 261 |
| MAE      | Gabungan     | ECMWF         |    -2.882 | 0.000 | ya      | 261 |
| MAE      | Gabungan     | XGBoost live  |   -12.838 | 0.000 | ya      | 261 |
| MAE      | GRU live     | ECMWF         |    15.398 | 0.000 | ya      | 261 |
| MAE      | XGBoost live | GRU live      |    -3.446 | 0.000 | ya      | 261 |
| MAE      | XGBoost live | XGBoost final |     8.186 | 0.000 | ya      | 261 |
| MAE      | GRU live     | GRU final     |     6.337 | 0.000 | ya      | 261 |
| RMSE     | XGBoost live | ECMWF         |    -1.055 | 0.052 | tidak   | 261 |
| RMSE     | Gabungan     | ECMWF         |   -11.085 | 0.000 | ya      | 261 |
| RMSE     | Gabungan     | XGBoost live  |   -10.137 | 0.000 | ya      | 261 |
| RMSE     | GRU live     | ECMWF         |     1.009 | 0.646 | tidak   | 261 |
| RMSE     | XGBoost live | GRU live      |    -2.043 | 0.000 | ya      | 261 |
| RMSE     | XGBoost live | XGBoost final |     7.381 | 0.000 | ya      | 261 |
| RMSE     | GRU live     | GRU final     |     5.672 | 0.000 | ya      | 261 |

**Sejak 30-9-2025**

| ukuran   | a            | b             |   selisih |     p | nyata   |   n |
|:---------|:-------------|:--------------|----------:|------:|:--------|----:|
| MAE      | XGBoost live | ECMWF         |     5.854 | 0.003 | ya      | 162 |
| MAE      | Gabungan     | ECMWF         |    -5.503 | 0.000 | ya      | 162 |
| MAE      | Gabungan     | XGBoost live  |   -10.729 | 0.000 | ya      | 162 |
| MAE      | GRU live     | ECMWF         |     9.628 | 0.000 | ya      | 162 |
| MAE      | XGBoost live | GRU live      |    -3.443 | 0.000 | ya      | 162 |
| MAE      | XGBoost live | XGBoost final |    10.098 | 0.000 | ya      | 162 |
| MAE      | GRU live     | GRU final     |     7.888 | 0.000 | ya      | 162 |
| RMSE     | XGBoost live | ECMWF         |    -3.526 | 0.005 | ya      | 162 |
| RMSE     | Gabungan     | ECMWF         |   -11.786 | 0.000 | ya      | 162 |
| RMSE     | Gabungan     | XGBoost live  |    -8.562 | 0.000 | ya      | 162 |
| RMSE     | GRU live     | ECMWF         |    -1.586 | 0.091 | tidak   | 162 |
| RMSE     | XGBoost live | GRU live      |    -1.971 | 0.000 | ya      | 162 |
| RMSE     | XGBoost live | XGBoost final |     8.644 | 0.000 | ya      | 162 |
| RMSE     | GRU live     | GRU final     |     6.666 | 0.000 | ya      | 162 |

### MAE dalam satuan asli

**Suhu (°C)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |   0.522 |     0.565 |      0.602 |       0.649 |
| XGBoost live      |   0.519 |     0.612 |      0.677 |       0.727 |
| Gabungan          |   0.501 |     0.529 |      0.555 |       0.604 |
| GRU live          |   0.563 |     0.657 |      0.728 |       0.760 |
| Gabungan GRU      |   0.508 |     0.541 |      0.574 |       0.614 |
| XGBoost final     |   0.316 |     0.553 |      0.672 |       0.716 |
| GRU final         |   0.418 |     0.616 |      0.720 |       0.752 |
| Nilai terakhir    |   0.707 |     2.288 |      3.904 |       2.736 |
| Nilai 24 jam lalu |   0.812 |     0.802 |      0.815 |       0.824 |
| Klimatologi       |   0.973 |     0.955 |      0.953 |       0.946 |

**Kelembapan (poin %)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |   3.008 |     3.229 |      3.447 |       3.855 |
| XGBoost live      |   3.083 |     3.806 |      4.347 |       4.656 |
| Gabungan          |   2.914 |     3.143 |      3.412 |       3.753 |
| GRU live          |   3.290 |     4.029 |      4.561 |       4.789 |
| Gabungan GRU      |   2.955 |     3.209 |      3.485 |       3.783 |
| XGBoost final     |   2.027 |     3.599 |      4.328 |       4.609 |
| GRU final         |   2.432 |     3.861 |      4.521 |       4.739 |
| Nilai terakhir    |   3.365 |    10.034 |     16.647 |      12.321 |
| Nilai 24 jam lalu |   5.432 |     5.309 |      5.344 |       5.320 |
| Klimatologi       |   6.125 |     6.081 |      6.163 |       6.150 |

**Awan (poin %)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |  12.665 |    13.656 |     15.021 |      17.401 |
| XGBoost live      |  13.066 |    17.383 |     19.922 |      21.539 |
| Gabungan          |  12.128 |    14.107 |     15.938 |      17.907 |
| GRU live          |  13.483 |    17.656 |     20.120 |      21.566 |
| Gabungan GRU      |  12.283 |    14.221 |     16.040 |      17.940 |
| XGBoost final     |  10.040 |    16.771 |     19.625 |      21.386 |
| GRU final         |  10.730 |    17.091 |     19.742 |      21.279 |
| Nilai terakhir    |   9.968 |    17.953 |     22.147 |      22.809 |
| Nilai 24 jam lalu |  22.714 |    22.426 |     22.532 |      22.377 |
| Klimatologi       |  24.342 |    24.193 |     24.182 |      24.759 |

**Hujan (mm/jam)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |   0.299 |     0.311 |      0.345 |       0.368 |
| XGBoost live      |   0.265 |     0.280 |      0.315 |       0.312 |
| Gabungan          |   0.268 |     0.275 |      0.307 |       0.319 |
| GRU live          |   0.270 |     0.280 |      0.314 |       0.309 |
| Gabungan GRU      |   0.269 |     0.274 |      0.306 |       0.317 |
| XGBoost final     |   0.222 |     0.280 |      0.316 |       0.313 |
| GRU final         |   0.239 |     0.280 |      0.316 |       0.311 |
| Nilai terakhir    |   0.288 |     0.412 |      0.504 |       0.477 |
| Nilai 24 jam lalu |   0.403 |     0.393 |      0.420 |       0.435 |
| Klimatologi       |   0.310 |     0.307 |      0.331 |       0.322 |

### RMSE dalam satuan asli

**Suhu (°C)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |   0.747 |     0.799 |      0.839 |       0.903 |
| XGBoost live      |   0.714 |     0.824 |      0.928 |       0.989 |
| Gabungan          |   0.701 |     0.724 |      0.759 |       0.823 |
| GRU live          |   0.750 |     0.868 |      0.977 |       1.019 |
| Gabungan GRU      |   0.699 |     0.731 |      0.777 |       0.831 |
| XGBoost final     |   0.462 |     0.763 |      0.923 |       0.978 |
| GRU final         |   0.568 |     0.828 |      0.968 |       1.009 |
| Nilai terakhir    |   0.985 |     3.046 |      4.619 |       3.607 |
| Nilai 24 jam lalu |   1.145 |     1.133 |      1.160 |       1.157 |
| Klimatologi       |   1.284 |     1.261 |      1.276 |       1.264 |

**Kelembapan (poin %)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |   4.414 |     4.648 |      4.869 |       5.403 |
| XGBoost live      |   4.296 |     5.111 |      5.841 |       6.228 |
| Gabungan          |   4.166 |     4.329 |      4.628 |       5.078 |
| GRU live          |   4.456 |     5.344 |      6.059 |       6.348 |
| Gabungan GRU      |   4.171 |     4.381 |      4.698 |       5.096 |
| XGBoost final     |   2.865 |     4.844 |      5.809 |       6.159 |
| GRU final         |   3.285 |     5.131 |      5.998 |       6.271 |
| Nilai terakhir    |   4.794 |    13.642 |     20.336 |      16.348 |
| Nilai 24 jam lalu |   7.472 |     7.312 |      7.434 |       7.365 |
| Klimatologi       |   7.936 |     7.926 |      8.177 |       8.094 |

**Awan (poin %)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |  22.963 |    24.557 |     26.718 |      29.636 |
| XGBoost live      |  21.202 |    24.593 |     26.783 |      28.143 |
| Gabungan          |  20.547 |    21.270 |     22.953 |      25.089 |
| GRU live          |  21.249 |    24.638 |     26.753 |      27.816 |
| Gabungan GRU      |  20.475 |    21.257 |     22.923 |      24.960 |
| XGBoost final     |  16.541 |    24.050 |     26.623 |      28.088 |
| GRU final         |  17.017 |    24.174 |     26.498 |      27.706 |
| Nilai terakhir    |  18.727 |    30.205 |     35.345 |      36.010 |
| Nilai 24 jam lalu |  36.048 |    36.015 |     36.288 |      35.682 |
| Klimatologi       |  30.261 |    30.032 |     29.904 |      30.576 |

**Hujan (mm/jam)**

|                   |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |
|:------------------|--------:|----------:|-----------:|------------:|
| ECMWF             |   1.069 |     1.113 |      1.212 |       1.234 |
| XGBoost live      |   0.933 |     0.948 |      1.053 |       1.015 |
| Gabungan          |   0.928 |     0.928 |      1.026 |       1.024 |
| GRU live          |   0.928 |     0.954 |      1.057 |       1.020 |
| Gabungan GRU      |   0.914 |     0.929 |      1.027 |       1.026 |
| XGBoost final     |   0.825 |     0.939 |      1.052 |       1.014 |
| GRU final         |   0.868 |     0.948 |      1.054 |       1.019 |
| Nilai terakhir    |   1.101 |     1.344 |      1.517 |       1.450 |
| Nilai 24 jam lalu |   1.302 |     1.281 |      1.360 |       1.368 |
| Klimatologi       |   0.992 |     0.980 |      1.075 |       1.031 |

### XGBoost live terhadap ECMWF, per variabel dan jam (%)

**MAE**

|            | 1 jam   | 2–6 jam   | 7–12 jam   | 13–24 jam   |
|:-----------|:--------|:----------|:-----------|:------------|
| Suhu       | -0.5    | +8.3*     | +12.5*     | +12.0*      |
| Kelembapan | +2.5*   | +17.9*    | +26.1*     | +20.8*      |
| Awan       | +3.2    | +27.3*    | +32.6*     | +23.8*      |
| Hujan      | -11.4*  | -9.8*     | -8.7*      | -15.1*      |

**RMSE**

|            | 1 jam   | 2–6 jam   | 7–12 jam   | 13–24 jam   |
|:-----------|:--------|:----------|:-----------|:------------|
| Suhu       | -4.5*   | +3.1      | +10.6*     | +9.6*       |
| Kelembapan | -2.7*   | +10.0*    | +19.9*     | +15.3*      |
| Awan       | -7.7*   | +0.1      | +0.2       | -5.0*       |
| Hujan      | -12.7*  | -14.9*    | -13.1*     | -17.8*      |

### Gabungan terhadap ECMWF, per variabel dan jam (%)

**MAE**

|            | 1 jam   | 2–6 jam   | 7–12 jam   | 13–24 jam   |
|:-----------|:--------|:----------|:-----------|:------------|
| Suhu       | -4.0*   | -6.4*     | -7.8*      | -7.0*       |
| Kelembapan | -3.1*   | -2.7*     | -1.0       | -2.6*       |
| Awan       | -4.2*   | +3.3      | +6.1*      | +2.9        |
| Hujan      | -10.2*  | -11.5*    | -11.0*     | -13.2*      |

**RMSE**

|            | 1 jam   | 2–6 jam   | 7–12 jam   | 13–24 jam   |
|:-----------|:--------|:----------|:-----------|:------------|
| Suhu       | -6.2*   | -9.4*     | -9.5*      | -8.8*       |
| Kelembapan | -5.6*   | -6.9*     | -5.0*      | -6.0*       |
| Awan       | -10.5*  | -13.4*    | -14.1*     | -15.3*      |
| Hujan      | -13.2*  | -16.7*    | -15.4*     | -17.0*      |

### Gabungan terhadap XGBoost live, per variabel dan jam (%)

**MAE**

|            | 1 jam   | 2–6 jam   | 7–12 jam   | 13–24 jam   |
|:-----------|:--------|:----------|:-----------|:------------|
| Suhu       | -3.5*   | -13.6*    | -18.0*     | -16.9*      |
| Kelembapan | -5.5*   | -17.4*    | -21.5*     | -19.4*      |
| Awan       | -7.2*   | -18.8*    | -20.0*     | -16.9*      |
| Hujan      | +1.3    | -1.9*     | -2.6*      | +2.2        |

**RMSE**

|            | 1 jam   | 2–6 jam   | 7–12 jam   | 13–24 jam   |
|:-----------|:--------|:----------|:-----------|:------------|
| Suhu       | -1.8*   | -12.1*    | -18.2*     | -16.7*      |
| Kelembapan | -3.0*   | -15.3*    | -20.8*     | -18.5*      |
| Awan       | -3.1*   | -13.5*    | -14.3*     | -10.9*      |
| Hujan      | -0.6    | -2.1*     | -2.6*      | +0.9        |

### Tambahan, tidak ada di rancangan

**Gabungan 50:50 antara ECMWF dan GRU live**

| ukuran   | a            | b        |   selisih |     p | nyata   |
|:---------|:-------------|:---------|----------:|------:|:--------|
| MAE      | Gabungan GRU | ECMWF    |    -4.321 | 0.000 | ya      |
| MAE      | Gabungan GRU | GRU live |   -12.847 | 0.000 | ya      |
| MAE      | Gabungan GRU | Gabungan |     0.963 | 0.000 | ya      |
| RMSE     | Gabungan GRU | ECMWF    |   -11.273 | 0.000 | ya      |
| RMSE     | Gabungan GRU | GRU live |   -10.465 | 0.000 | ya      |
| RMSE     | Gabungan GRU | Gabungan |     0.206 | 0.181 | tidak   |

**Skor gabungan menurut bobot XGBoost live** (0 = ECMWF saja, 1 = XGBoost saja)

|      |     0 |   0.25 |   0.4 |   0.5 |   0.6 |   0.75 |     1 |
|:-----|------:|-------:|------:|------:|------:|-------:|------:|
| MAE  | -15.2 |  -19.5 | -20.0 | -19.7 | -18.8 |  -16.4 |  -9.8 |
| RMSE | -10.3 |  -17.6 | -19.9 | -20.6 | -20.4 |  -18.8 | -12.7 |

### Skor MAE per musim, sebelum dan sesudah IFS 50r1

|              |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |   sebelum IFS 50r1 |   sesudah IFS 50r1 |
|:-------------|------------------:|----------------------:|--------------------:|----------------------:|-------------------:|-------------------:|
| ECMWF        |              -2.5 |                 -11.8 |               -26.9 |                 -15.8 |              -12.5 |              -20.2 |
| XGBoost live |              -1.5 |                  -9.7 |               -14.2 |                  -8.0 |               -8.5 |              -11.5 |
| Gabungan     |              -8.8 |                 -17.4 |               -28.1 |                 -19.4 |              -17.2 |              -23.7 |
| GRU live     |              +1.8 |                  -7.9 |                -8.8 |                  -4.9 |               -6.0 |               -7.0 |
| Gabungan GRU |              -7.7 |                 -17.2 |               -26.1 |                 -18.5 |              -16.7 |              -22.0 |

### Skor RMSE per musim, sebelum dan sesudah IFS 50r1

|              |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |   sebelum IFS 50r1 |   sesudah IFS 50r1 |
|:-------------|------------------:|----------------------:|--------------------:|----------------------:|-------------------:|-------------------:|
| ECMWF        |              +1.3 |                  -7.3 |               -20.4 |                 -10.0 |               -8.4 |               -9.0 |
| XGBoost live |              -7.4 |                 -11.7 |               -15.7 |                 -12.4 |              -11.7 |              -11.7 |
| Gabungan     |             -12.0 |                 -18.2 |               -27.4 |                 -20.9 |              -18.9 |              -20.6 |
| GRU live     |              -6.3 |                 -10.6 |               -12.8 |                 -11.0 |              -10.5 |               -9.7 |
| Gabungan GRU |             -12.0 |                 -18.3 |               -26.6 |                 -20.9 |              -18.9 |              -20.2 |

### Deteksi hujan ≥ 1 mm/jam menurut arsip ECMWF

| sumber       |   ambang (mm) |   CSI |   POD |   FAR |
|:-------------|--------------:|------:|------:|------:|
| ECMWF        |         1.000 | 0.216 | 0.339 | 0.628 |
| XGBoost live |         1.000 | 0.110 | 0.125 | 0.523 |
| XGBoost live |         0.450 | 0.236 | 0.482 | 0.684 |
| GRU live     |         0.467 | 0.234 | 0.445 | 0.669 |
| Gabungan     |         1.000 | 0.203 | 0.281 | 0.575 |

### Pemeriksaan simulasi: selisih masukan pada jam terbit (MAE terhadap data final)

|            |   simulasi, Okt–Des 2026 |   tercatat di sistem live |   simulasi, sejak 30-9-2025 |   simulasi, semua |
|:-----------|-------------------------:|--------------------------:|----------------------------:|------------------:|
| Suhu       |                     0.55 |                      0.52 |                        0.49 |              0.40 |
| Kelembapan |                     3.32 |                      3.15 |                        2.89 |              2.34 |
| Awan       |                    13.84 |                     12.90 |                       12.02 |              9.77 |
| Hujan      |                     0.26 |                      0.25 |                        0.27 |              0.23 |

### Bagian jam yang arsipnya sama persis dengan prakiraan itu, menurut jam sejak dimulai

|                                |    0 |    1 |    5 |    6 |    7 |   11 |   12 |   13 |   24 |
|:-------------------------------|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| sebelum 30-9-2025, mulai 00/12 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 |
| sebelum 30-9-2025, mulai 06/18 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sejak 30-9-2025, mulai 00/12   | 0.99 | 0.99 | 0.99 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sejak 30-9-2025, mulai 06/18   | 1.00 | 1.00 | 1.00 | 0.01 | 0.01 | 0.01 | 0.00 | 0.00 | 0.00 |

## Uji 2. Lawan alat ukur bandara

### Memilih jendela koreksi bias (MAE XGBoost pada 2024, Semarang)

|               |   Suhu |   Kelembapan |
|:--------------|-------:|-------------:|
| tanpa koreksi |  1.422 |        6.712 |
| 7 hari        |  1.013 |        6.144 |
| 14 hari       |  0.997 |        6.051 |
| 30 hari       |  0.998 |        6.061 |
| 60 hari       |  1.001 |        6.058 |
| 90 hari       |  1.019 |        6.165 |

Terpilih: 14 hari.

### Urutan model

| sasaran                      | menurut alat ukur                       | menurut arsip ECMWF                     |   korelasi peringkat |
|:-----------------------------|:----------------------------------------|:----------------------------------------|---------------------:|
| Semarang, suhu               | XGBoost, Regresi linier, TCN, GRU, LSTM | XGBoost, Regresi linier, TCN, GRU, LSTM |                 1.00 |
| Semarang, kelembapan         | XGBoost, GRU, TCN, LSTM, Regresi linier | XGBoost, GRU, TCN, Regresi linier, LSTM |                 0.90 |
| Yogyakarta (YIA), suhu       | XGBoost, TCN, GRU, LSTM, Regresi linier | XGBoost, TCN, GRU, Regresi linier, LSTM |                 0.90 |
| Yogyakarta (YIA), kelembapan | XGBoost, TCN, GRU, LSTM, Regresi linier | XGBoost, TCN, Regresi linier, GRU, LSTM |                 0.70 |

### Semarang, suhu, seluruh masa uji

388.271 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| Arsip ECMWF                 |               0.991 | 0.871 |   0.871 |     0.871 |      0.871 |       0.871 |                    nan     |
| XGBoost                     |               1.175 | 0.993 |   0.856 |     0.913 |      0.993 |       1.038 |                      0.728 |
| Regresi linier              |               1.172 | 1.020 |   0.874 |     0.951 |      1.030 |       1.055 |                      0.768 |
| TCN                         |               1.226 | 1.029 |   0.885 |     0.959 |      1.040 |       1.065 |                      0.782 |
| GRU                         |               1.240 | 1.043 |   0.884 |     0.970 |      1.067 |       1.076 |                      0.806 |
| LSTM                        |               1.264 | 1.055 |   0.895 |     0.982 |      1.076 |       1.087 |                      0.819 |
| Alat ukur 24 jam sebelumnya |               1.099 | 1.099 |   1.100 |     1.100 |      1.099 |       1.099 |                    nan     |
| Nilai 24 jam lalu           |               1.266 | 1.142 |   1.141 |     1.141 |      1.141 |       1.142 |                      0.895 |
| Klimatologi                 |               1.463 | 1.297 |   1.297 |     1.297 |      1.297 |       1.297 |                      1.135 |

### Semarang, kelembapan, seluruh masa uji

385.679 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| Arsip ECMWF                 |               6.723 | 5.989 |   5.987 |     5.988 |      5.988 |       5.990 |                    nan     |
| XGBoost                     |               6.768 | 6.217 |   5.806 |     5.936 |      6.214 |       6.370 |                      4.759 |
| GRU                         |               6.847 | 6.255 |   5.844 |     5.984 |      6.253 |       6.403 |                      4.856 |
| TCN                         |               6.846 | 6.309 |   5.810 |     6.006 |      6.290 |       6.487 |                      4.891 |
| LSTM                        |               6.790 | 6.352 |   5.830 |     6.057 |      6.353 |       6.517 |                      4.960 |
| Regresi linier              |               7.033 | 6.395 |   5.893 |     6.160 |      6.431 |       6.516 |                      4.948 |
| Alat ukur 24 jam sebelumnya |               7.228 | 7.228 |   7.231 |     7.231 |      7.228 |       7.228 |                    nan     |
| Nilai 24 jam lalu           |               8.383 | 7.524 |   7.525 |     7.524 |      7.524 |       7.525 |                      6.125 |
| Klimatologi                 |               7.242 | 7.665 |   7.668 |     7.666 |      7.664 |       7.664 |                      7.295 |

### Yogyakarta (YIA), suhu, seluruh masa uji

232.575 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| XGBoost                     |               1.058 | 0.791 |   0.759 |     0.762 |      0.793 |       0.804 |                      0.549 |
| Arsip ECMWF                 |               1.014 | 0.793 |   0.793 |     0.793 |      0.793 |       0.793 |                    nan     |
| TCN                         |               1.047 | 0.815 |   0.785 |     0.790 |      0.818 |       0.828 |                      0.595 |
| GRU                         |               1.057 | 0.821 |   0.785 |     0.797 |      0.820 |       0.834 |                      0.602 |
| LSTM                        |               1.068 | 0.834 |   0.792 |     0.815 |      0.840 |       0.843 |                      0.616 |
| Regresi linier              |               1.077 | 0.837 |   0.790 |     0.806 |      0.835 |       0.854 |                      0.608 |
| Alat ukur 24 jam sebelumnya |               0.852 | 0.852 |   0.852 |     0.852 |      0.852 |       0.852 |                    nan     |
| Klimatologi                 |               1.189 | 0.913 |   0.913 |     0.913 |      0.913 |       0.914 |                      0.768 |
| Nilai 24 jam lalu           |               1.139 | 0.916 |   0.916 |     0.916 |      0.916 |       0.916 |                      0.698 |

### Yogyakarta (YIA), kelembapan, seluruh masa uji

232.431 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| XGBoost                     |               4.663 | 4.250 |   4.422 |     4.244 |      4.268 |       4.229 |                      3.895 |
| Alat ukur 24 jam sebelumnya |               4.310 | 4.310 |   4.310 |     4.310 |      4.310 |       4.309 |                    nan     |
| TCN                         |               4.772 | 4.380 |   4.448 |     4.340 |      4.399 |       4.381 |                      4.028 |
| GRU                         |               4.829 | 4.465 |   4.590 |     4.477 |      4.462 |       4.452 |                      4.092 |
| LSTM                        |               4.862 | 4.480 |   4.532 |     4.494 |      4.484 |       4.468 |                      4.138 |
| Regresi linier              |               4.909 | 4.513 |   4.595 |     4.454 |      4.554 |       4.510 |                      4.066 |
| Klimatologi                 |               4.835 | 4.696 |   4.697 |     4.697 |      4.697 |       4.696 |                      5.174 |
| Arsip ECMWF                 |               5.116 | 4.797 |   4.799 |     4.798 |      4.798 |       4.797 |                    nan     |
| Nilai 24 jam lalu           |               5.887 | 5.336 |   5.335 |     5.336 |      5.336 |       5.336 |                      4.966 |

### Semarang, suhu, waktu terbit Uji 1

35.361 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| Arsip ECMWF                 |               0.984 | 0.874 |   0.873 |     0.869 |      0.856 |       0.885 |                    nan     |
| Gabungan                    |               1.167 | 0.972 |   0.967 |     0.943 |      0.944 |       0.999 |                      0.664 |
| Gabungan GRU                |               1.197 | 0.988 |   0.965 |     0.963 |      0.975 |       1.008 |                      0.699 |
| XGBoost final               |               1.174 | 1.003 |   0.882 |     0.920 |      0.989 |       1.054 |                      0.740 |
| XGBoost live                |               1.206 | 1.026 |   0.968 |     0.966 |      0.995 |       1.071 |                      0.775 |
| ECMWF                       |               1.221 | 1.029 |   0.987 |     0.996 |      1.017 |       1.052 |                      0.690 |
| GRU live                    |               1.278 | 1.078 |   0.979 |     1.038 |      1.082 |       1.102 |                      0.850 |
| Alat ukur 24 jam sebelumnya |               1.096 | 1.096 |   1.160 |     1.144 |      1.058 |       1.090 |                    nan     |
| Klimatologi                 |               1.464 | 1.306 |   1.328 |     1.358 |      1.281 |       1.294 |                      1.139 |

### Semarang, kelembapan, waktu terbit Uji 1

35.162 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| Arsip ECMWF                 |               6.576 | 5.982 |   5.865 |     5.976 |      6.016 |       5.978 |                    nan     |
| Gabungan                    |               6.465 | 6.049 |   6.194 |     6.020 |      5.958 |       6.094 |                      4.089 |
| Gabungan GRU                |               6.532 | 6.077 |   6.159 |     6.064 |      6.026 |       6.101 |                      4.113 |
| XGBoost final               |               6.650 | 6.230 |   5.806 |     6.027 |      6.121 |       6.405 |                      4.774 |
| XGBoost live                |               6.719 | 6.273 |   6.116 |     6.098 |      6.093 |       6.449 |                      4.912 |
| GRU live                    |               6.874 | 6.345 |   6.117 |     6.211 |      6.217 |       6.485 |                      4.986 |
| ECMWF                       |               6.919 | 6.618 |   6.412 |     6.504 |      6.623 |       6.680 |                      4.228 |
| Alat ukur 24 jam sebelumnya |               7.225 | 7.225 |   7.591 |     7.421 |      7.031 |       7.210 |                    nan     |
| Klimatologi                 |               7.209 | 7.822 |   7.811 |     7.947 |      7.699 |       7.832 |                      7.207 |

### Yogyakarta (YIA), suhu, waktu terbit Uji 1

21.121 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| Gabungan                    |               1.088 | 0.784 |   0.838 |     0.781 |      0.799 |       0.773 |                      0.485 |
| Gabungan GRU                |               1.082 | 0.788 |   0.836 |     0.783 |      0.806 |       0.777 |                      0.504 |
| Arsip ECMWF                 |               1.011 | 0.794 |   0.822 |     0.801 |      0.808 |       0.781 |                    nan     |
| XGBoost final               |               1.039 | 0.794 |   0.787 |     0.777 |      0.818 |       0.790 |                      0.550 |
| XGBoost live                |               1.063 | 0.801 |   0.812 |     0.771 |      0.821 |       0.803 |                      0.574 |
| GRU live                    |               1.062 | 0.829 |   0.825 |     0.796 |      0.854 |       0.830 |                      0.631 |
| ECMWF                       |               1.169 | 0.849 |   0.877 |     0.852 |      0.865 |       0.839 |                      0.533 |
| Alat ukur 24 jam sebelumnya |               0.855 | 0.855 |   0.782 |     0.840 |      0.907 |       0.842 |                    nan     |
| Klimatologi                 |               1.196 | 0.930 |   0.925 |     0.930 |      0.960 |       0.917 |                      0.758 |

### Yogyakarta (YIA), kelembapan, waktu terbit Uji 1

21.109 pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.

| sumber                      |   MAE tanpa koreksi |   MAE |   1 jam |   2–6 jam |   7–12 jam |   13–24 jam |   MAE terhadap arsip ECMWF |
|:----------------------------|--------------------:|------:|--------:|----------:|-----------:|------------:|---------------------------:|
| Gabungan                    |               4.662 | 4.125 |   4.567 |     4.321 |      4.212 |       3.966 |                      3.276 |
| Gabungan GRU                |               4.668 | 4.177 |   4.566 |     4.346 |      4.284 |       4.023 |                      3.354 |
| XGBoost final               |               4.628 | 4.240 |   4.513 |     4.375 |      4.356 |       4.105 |                      3.962 |
| XGBoost live                |               4.679 | 4.297 |   4.535 |     4.415 |      4.391 |       4.182 |                      4.055 |
| Alat ukur 24 jam sebelumnya |               4.462 | 4.462 |   4.297 |     4.466 |      4.563 |       4.425 |                    nan     |
| GRU live                    |               4.859 | 4.557 |   4.620 |     4.598 |      4.709 |       4.462 |                      4.322 |
| ECMWF                       |               5.234 | 4.600 |   4.785 |     4.716 |      4.720 |       4.479 |                      3.196 |
| Klimatologi                 |               4.805 | 4.662 |   4.810 |     4.906 |      4.867 |       4.449 |                      5.276 |
| Arsip ECMWF                 |               5.118 | 4.721 |   4.786 |     4.736 |      4.607 |       4.765 |                    nan     |

### Uji beda, seluruh masa uji (ulangan: hari)

Selisih MAE dalam persen, sesudah koreksi bias; negatif berarti yang pertama lebih baik. * = nyata (FDR 5%).

|                                           | Semarang, suhu   | Semarang, kelembapan   | Yogyakarta (YIA), suhu   | Yogyakarta (YIA), kelembapan   |
|:------------------------------------------|:-----------------|:-----------------------|:-------------------------|:-------------------------------|
| XGBoost lawan GRU                         | -4.7*            | -0.6                   | -3.5*                    | -4.7*                          |
| XGBoost lawan TCN                         | -3.4*            | -1.5*                  | -2.9*                    | -2.9*                          |
| XGBoost lawan LSTM                        | -5.7*            | -2.1*                  | -5.2*                    | -5.2*                          |
| XGBoost lawan Regresi linier              | -2.6*            | -2.7*                  | -5.4*                    | -5.7*                          |
| XGBoost lawan Alat ukur 24 jam sebelumnya | -10.1*           | -14.1*                 | -7.1*                    | -1.3                           |
| GRU lawan Alat ukur 24 jam sebelumnya     | -5.6*            | -13.6*                 | -3.7                     | +3.7                           |

### Uji beda, waktu terbit Uji 1 (ulangan: prakiraan ECMWF)

Selisih MAE dalam persen, sesudah koreksi bias; negatif berarti yang pertama lebih baik. * = nyata (FDR 5%).

|                                                | Semarang, suhu   | Semarang, kelembapan   | Yogyakarta (YIA), suhu   | Yogyakarta (YIA), kelembapan   |
|:-----------------------------------------------|:-----------------|:-----------------------|:-------------------------|:-------------------------------|
| XGBoost live lawan ECMWF                       | -0.4             | -5.5*                  | -5.7*                    | -6.6                           |
| Gabungan lawan ECMWF                           | -5.5*            | -8.7*                  | -7.7*                    | -10.3*                         |
| Gabungan lawan XGBoost live                    | -5.1*            | -3.4*                  | -2.2                     | -4.0                           |
| ECMWF lawan Alat ukur 24 jam sebelumnya        | -6.6             | -8.2*                  | -1.1                     | +2.7                           |
| XGBoost live lawan Alat ukur 24 jam sebelumnya | -7.0*            | -13.2*                 | -6.7                     | -4.1                           |
| XGBoost live lawan XGBoost final               | +2.3*            | +0.7                   | +0.9                     | +1.4                           |

### Tambahan, tidak ada di rancangan: tiap sumber dikoreksi dengan biasnya sendiri, waktu terbit Uji 1

Bias sendiri = rata-rata galat sumber itu pada jam yang sama dari prakiraan lain dalam jendelanya. Selisih MAE dalam persen; * = nyata (FDR 5% per koreksi).

| pasangan                    | koreksi                                      | Semarang, suhu   | Semarang, kelembapan   | Yogyakarta (YIA), suhu   | Yogyakarta (YIA), kelembapan   |
|:----------------------------|:---------------------------------------------|:-----------------|:-----------------------|:-------------------------|:-------------------------------|
| Gabungan GRU lawan ECMWF    | bias arsip ECMWF (rancangan)                 | -3.8*            | -8.0*                  | -7.0*                    | -9.0*                          |
| Gabungan GRU lawan ECMWF    | bias sendiri, 30 hari sebelum dan sesudahnya | -4.8*            | -8.1*                  | -5.3*                    | -9.4*                          |
| Gabungan GRU lawan ECMWF    | bias sendiri, 60 hari sebelumnya             | -5.7*            | -8.7*                  | -5.2*                    | -9.3*                          |
| Gabungan GRU lawan ECMWF    | bias sendiri, 90 hari sebelumnya             | -5.8*            | -8.6*                  | -5.2*                    | -8.9*                          |
| Gabungan lawan ECMWF        | bias arsip ECMWF (rancangan)                 | -5.4*            | -8.4*                  | -7.5*                    | -10.3*                         |
| Gabungan lawan ECMWF        | bias sendiri, 30 hari sebelum dan sesudahnya | -4.2*            | -8.6*                  | -5.4*                    | -9.9*                          |
| Gabungan lawan ECMWF        | bias sendiri, 60 hari sebelumnya             | -5.1*            | -9.2*                  | -5.2*                    | -10.3*                         |
| Gabungan lawan ECMWF        | bias sendiri, 90 hari sebelumnya             | -5.3*            | -9.4*                  | -5.6*                    | -10.3*                         |
| Gabungan lawan XGBoost live | bias arsip ECMWF (rancangan)                 | -5.3*            | -3.7*                  | -2.1                     | -4.0*                          |
| Gabungan lawan XGBoost live | bias sendiri, 30 hari sebelum dan sesudahnya | -7.4*            | -4.2*                  | -4.2*                    | -5.1*                          |
| Gabungan lawan XGBoost live | bias sendiri, 60 hari sebelumnya             | -6.6*            | -4.2*                  | -3.1*                    | -3.5                           |
| Gabungan lawan XGBoost live | bias sendiri, 90 hari sebelumnya             | -6.2*            | -4.2*                  | -2.6                     | -3.1                           |
| XGBoost live lawan ECMWF    | bias arsip ECMWF (rancangan)                 | -0.1             | -4.8*                  | -5.5*                    | -6.5*                          |
| XGBoost live lawan ECMWF    | bias sendiri, 30 hari sebelum dan sesudahnya | +3.5             | -4.5*                  | -1.3                     | -5.0                           |
| XGBoost live lawan ECMWF    | bias sendiri, 60 hari sebelumnya             | +1.6             | -5.2*                  | -2.2                     | -7.1*                          |
| XGBoost live lawan ECMWF    | bias sendiri, 90 hari sebelumnya             | +1.0             | -5.4*                  | -3.1                     | -7.5*                          |

### Hujan di Semarang, seluruh masa uji: AUC

| kasus                |   hujan (%) |      n |   XGBoost |   GRU |   TCN |   LSTM |   Regresi linier |   Nilai 24 jam lalu |   Klimatologi |   Alat ukur 24 jam sebelumnya |   Arsip ECMWF |
|:---------------------|------------:|-------:|----------:|------:|------:|-------:|-----------------:|--------------------:|--------------:|------------------------------:|--------------:|
| per jam, 1 jam       |      11.476 |  15850 |     0.743 | 0.738 | 0.737 |  0.720 |            0.717 |               0.574 |         0.678 |                         0.595 |         0.682 |
| per jam, 2–6 jam     |      11.473 |  79264 |     0.741 | 0.733 | 0.742 |  0.731 |            0.714 |               0.574 |         0.678 |                         0.595 |         0.682 |
| per jam, 7–12 jam    |      11.464 |  95130 |     0.717 | 0.711 | 0.716 |  0.709 |            0.684 |               0.574 |         0.678 |                         0.595 |         0.682 |
| per jam, 13–24 jam   |      11.485 | 190251 |     0.701 | 0.705 | 0.704 |  0.699 |            0.671 |               0.575 |         0.678 |                         0.595 |         0.682 |
| per 6 jam, jam 1–6   |      26.401 |  13219 |     0.744 | 0.730 | 0.744 |  0.727 |            0.718 |               0.618 |         0.689 |                         0.652 |         0.724 |
| per 6 jam, jam 7–12  |      26.405 |  13225 |     0.729 | 0.720 | 0.726 |  0.714 |            0.698 |               0.618 |         0.689 |                         0.652 |         0.724 |
| per 6 jam, jam 13–18 |      26.434 |  13229 |     0.712 | 0.723 | 0.722 |  0.717 |            0.692 |               0.618 |         0.690 |                         0.653 |         0.725 |
| per 6 jam, jam 19–24 |      26.423 |  13227 |     0.710 | 0.715 | 0.718 |  0.706 |            0.683 |               0.619 |         0.689 |                         0.653 |         0.725 |

Selisih AUC dan selang 95%:

|                      | XGBoost − Klimatologi   | XGBoost − GRU           | XGBoost − Alat ukur 24 jam sebelumnya   | Arsip ECMWF − XGBoost   |
|:---------------------|:------------------------|:------------------------|:----------------------------------------|:------------------------|
| per jam, 1 jam       | +0.065 [+0.039, +0.093] | +0.005 [-0.007, +0.015] | +0.148 [+0.115, +0.182]                 | -0.061 [-0.075, -0.047] |
| per jam, 2–6 jam     | +0.063 [+0.042, +0.085] | +0.008 [+0.001, +0.016] | +0.147 [+0.112, +0.180]                 | -0.059 [-0.078, -0.040] |
| per jam, 7–12 jam    | +0.039 [+0.022, +0.057] | +0.006 [-0.002, +0.017] | +0.122 [+0.088, +0.153]                 | -0.035 [-0.061, -0.006] |
| per jam, 13–24 jam   | +0.022 [+0.007, +0.039] | -0.004 [-0.012, +0.005] | +0.106 [+0.071, +0.136]                 | -0.019 [-0.048, +0.011] |
| per 6 jam, jam 1–6   | +0.055 [+0.034, +0.078] | +0.014 [+0.007, +0.024] | +0.092 [+0.059, +0.126]                 | -0.020 [-0.035, -0.002] |
| per 6 jam, jam 7–12  | +0.040 [+0.023, +0.061] | +0.009 [-0.001, +0.020] | +0.077 [+0.041, +0.109]                 | -0.005 [-0.028, +0.020] |
| per 6 jam, jam 13–18 | +0.023 [+0.007, +0.041] | -0.011 [-0.022, +0.000] | +0.059 [+0.022, +0.092]                 | +0.013 [-0.013, +0.041] |
| per 6 jam, jam 19–24 | +0.020 [+0.005, +0.038] | -0.005 [-0.013, +0.004] | +0.057 [+0.023, +0.089]                 | +0.015 [-0.011, +0.043] |

### Hujan di Semarang, waktu terbit Uji 1: AUC

| kasus                |   hujan (%) |     n |   Klimatologi |   Alat ukur 24 jam sebelumnya |   Arsip ECMWF |   ECMWF |   XGBoost live |   Gabungan |   GRU live |   Gabungan GRU |   XGBoost final |
|:---------------------|------------:|------:|--------------:|------------------------------:|--------------:|--------:|---------------:|-----------:|-----------:|---------------:|----------------:|
| per jam, 1 jam       |      12.276 |  1450 |         0.727 |                         0.609 |         0.727 |   0.719 |          0.778 |      0.782 |      0.773 |          0.777 |           0.789 |
| per jam, 2–6 jam     |      12.919 |  7253 |         0.721 |                         0.621 |         0.724 |   0.701 |          0.794 |      0.795 |      0.790 |          0.792 |           0.788 |
| per jam, 7–12 jam    |       9.711 |  8640 |         0.698 |                         0.648 |         0.704 |   0.660 |          0.749 |      0.749 |      0.742 |          0.744 |           0.740 |
| per jam, 13–24 jam   |      11.363 | 17319 |         0.667 |                         0.609 |         0.670 |   0.636 |          0.689 |      0.715 |      0.687 |          0.716 |           0.689 |
| per 6 jam, jam 1–6   |      27.737 |  1215 |         0.736 |                         0.700 |         0.782 |   0.749 |          0.791 |      0.795 |      0.775 |          0.784 |           0.784 |
| per 6 jam, jam 7–12  |      23.758 |  1208 |         0.680 |                         0.690 |         0.743 |   0.688 |          0.733 |      0.736 |      0.718 |          0.726 |           0.724 |
| per 6 jam, jam 13–18 |      25.577 |  1169 |         0.686 |                         0.675 |         0.700 |   0.682 |          0.699 |      0.735 |      0.707 |          0.741 |           0.692 |
| per 6 jam, jam 19–24 |      26.239 |  1231 |         0.693 |                         0.662 |         0.700 |   0.679 |          0.701 |      0.725 |      0.698 |          0.726 |           0.709 |

Selisih AUC dan selang 95%:

|                      | XGBoost live − ECMWF    | Gabungan − ECMWF        | Gabungan − XGBoost live   | XGBoost live − Klimatologi   |
|:---------------------|:------------------------|:------------------------|:--------------------------|:-----------------------------|
| per jam, 1 jam       | +0.058 [+0.031, +0.088] | +0.062 [+0.040, +0.087] | +0.004 [-0.005, +0.014]   | +0.050 [+0.006, +0.095]      |
| per jam, 2–6 jam     | +0.093 [+0.061, +0.124] | +0.095 [+0.073, +0.119] | +0.001 [-0.013, +0.017]   | +0.073 [+0.037, +0.111]      |
| per jam, 7–12 jam    | +0.089 [+0.045, +0.130] | +0.089 [+0.057, +0.121] | -0.000 [-0.014, +0.014]   | +0.051 [+0.026, +0.081]      |
| per jam, 13–24 jam   | +0.052 [+0.003, +0.103] | +0.079 [+0.046, +0.115] | +0.027 [+0.007, +0.050]   | +0.022 [-0.004, +0.051]      |
| per 6 jam, jam 1–6   | +0.042 [+0.002, +0.080] | +0.046 [+0.019, +0.073] | +0.004 [-0.011, +0.020]   | +0.055 [+0.017, +0.096]      |
| per 6 jam, jam 7–12  | +0.046 [-0.000, +0.089] | +0.048 [+0.018, +0.078] | +0.002 [-0.019, +0.025]   | +0.053 [+0.015, +0.092]      |
| per 6 jam, jam 13–18 | +0.017 [-0.048, +0.078] | +0.053 [+0.017, +0.089] | +0.036 [+0.001, +0.072]   | +0.014 [-0.019, +0.048]      |
| per 6 jam, jam 19–24 | +0.023 [-0.045, +0.082] | +0.046 [+0.010, +0.082] | +0.023 [-0.009, +0.062]   | +0.009 [-0.024, +0.041]      |

### Hujan di Yogyakarta (YIA), seluruh masa uji: AUC

| kasus                |   hujan (%) |      n |   XGBoost |   GRU |   TCN |   LSTM |   Regresi linier |   Nilai 24 jam lalu |   Klimatologi |   Alat ukur 24 jam sebelumnya |   Arsip ECMWF |
|:---------------------|------------:|-------:|----------:|------:|------:|-------:|-----------------:|--------------------:|--------------:|------------------------------:|--------------:|
| per jam, 1 jam       |       8.051 |   9763 |     0.814 | 0.783 | 0.801 |  0.791 |            0.770 |               0.603 |         0.768 |                         0.569 |         0.753 |
| per jam, 2–6 jam     |       8.051 |  48813 |     0.794 | 0.773 | 0.787 |  0.777 |            0.744 |               0.603 |         0.768 |                         0.569 |         0.753 |
| per jam, 7–12 jam    |       8.052 |  58572 |     0.744 | 0.734 | 0.738 |  0.731 |            0.704 |               0.603 |         0.768 |                         0.570 |         0.753 |
| per jam, 13–24 jam   |       8.049 | 117136 |     0.735 | 0.734 | 0.730 |  0.732 |            0.702 |               0.603 |         0.768 |                         0.570 |         0.753 |
| per 6 jam, jam 1–6   |      19.959 |   9379 |     0.809 | 0.789 | 0.802 |  0.793 |            0.765 |               0.681 |         0.781 |                         0.644 |         0.804 |
| per 6 jam, jam 7–12  |      19.968 |   9375 |     0.772 | 0.762 | 0.769 |  0.756 |            0.732 |               0.681 |         0.781 |                         0.644 |         0.804 |
| per 6 jam, jam 13–18 |      19.964 |   9377 |     0.763 | 0.769 | 0.756 |  0.764 |            0.738 |               0.681 |         0.781 |                         0.644 |         0.804 |
| per 6 jam, jam 19–24 |      19.964 |   9377 |     0.765 | 0.756 | 0.760 |  0.755 |            0.735 |               0.681 |         0.781 |                         0.644 |         0.804 |

Selisih AUC dan selang 95%:

|                      | XGBoost − Klimatologi   | XGBoost − GRU           | XGBoost − Alat ukur 24 jam sebelumnya   | Arsip ECMWF − XGBoost   |
|:---------------------|:------------------------|:------------------------|:----------------------------------------|:------------------------|
| per jam, 1 jam       | +0.046 [+0.014, +0.076] | +0.031 [+0.022, +0.040] | +0.244 [+0.211, +0.278]                 | -0.061 [-0.082, -0.044] |
| per jam, 2–6 jam     | +0.026 [+0.000, +0.053] | +0.021 [+0.014, +0.028] | +0.225 [+0.186, +0.262]                 | -0.041 [-0.072, -0.012] |
| per jam, 7–12 jam    | -0.025 [-0.052, +0.002] | +0.009 [+0.000, +0.019] | +0.174 [+0.125, +0.217]                 | +0.010 [-0.031, +0.048] |
| per jam, 13–24 jam   | -0.033 [-0.060, -0.005] | +0.001 [-0.009, +0.010] | +0.166 [+0.116, +0.211]                 | +0.018 [-0.024, +0.060] |
| per 6 jam, jam 1–6   | +0.028 [-0.003, +0.059] | +0.020 [+0.013, +0.029] | +0.165 [+0.126, +0.202]                 | -0.005 [-0.029, +0.016] |
| per 6 jam, jam 7–12  | -0.010 [-0.043, +0.020] | +0.010 [-0.000, +0.020] | +0.127 [+0.085, +0.165]                 | +0.033 [+0.000, +0.068] |
| per 6 jam, jam 13–18 | -0.018 [-0.051, +0.014] | -0.006 [-0.016, +0.004] | +0.119 [+0.078, +0.155]                 | +0.041 [+0.007, +0.076] |
| per 6 jam, jam 19–24 | -0.016 [-0.047, +0.012] | +0.008 [-0.001, +0.017] | +0.120 [+0.081, +0.156]                 | +0.039 [+0.003, +0.076] |

### Hujan di Yogyakarta (YIA), waktu terbit Uji 1: AUC

| kasus                |   hujan (%) |     n |   Klimatologi |   Alat ukur 24 jam sebelumnya |   Arsip ECMWF |   ECMWF |   XGBoost live |   Gabungan |   GRU live |   Gabungan GRU |   XGBoost final |
|:---------------------|------------:|------:|--------------:|------------------------------:|--------------:|--------:|---------------:|-----------:|-----------:|---------------:|----------------:|
| per jam, 1 jam       |      10.532 |   883 |         0.765 |                         0.609 |         0.722 |   0.667 |          0.797 |      0.777 |      0.753 |          0.750 |           0.811 |
| per jam, 2–6 jam     |       8.778 |  4420 |         0.739 |                         0.622 |         0.735 |   0.641 |          0.793 |      0.770 |      0.776 |          0.761 |           0.783 |
| per jam, 7–12 jam    |       8.028 |  5244 |         0.735 |                         0.521 |         0.808 |   0.721 |          0.734 |      0.765 |      0.696 |          0.750 |           0.732 |
| per jam, 13–24 jam   |       7.170 | 10698 |         0.790 |                         0.580 |         0.781 |   0.716 |          0.738 |      0.785 |      0.721 |          0.778 |           0.741 |
| per 6 jam, jam 1–6   |      22.870 |   857 |         0.770 |                         0.691 |         0.799 |   0.712 |          0.788 |      0.780 |      0.770 |          0.773 |           0.801 |
| per 6 jam, jam 7–12  |      19.975 |   816 |         0.729 |                         0.562 |         0.869 |   0.796 |          0.775 |      0.821 |      0.752 |          0.815 |           0.767 |
| per 6 jam, jam 13–18 |      16.765 |   847 |         0.832 |                         0.635 |         0.815 |   0.787 |          0.769 |      0.824 |      0.747 |          0.823 |           0.775 |
| per 6 jam, jam 19–24 |      18.885 |   879 |         0.831 |                         0.742 |         0.785 |   0.765 |          0.773 |      0.808 |      0.762 |          0.805 |           0.784 |

Selisih AUC dan selang 95%:

|                      | XGBoost live − ECMWF    | Gabungan − ECMWF        | Gabungan − XGBoost live   | XGBoost live − Klimatologi   |
|:---------------------|:------------------------|:------------------------|:--------------------------|:-----------------------------|
| per jam, 1 jam       | +0.130 [+0.084, +0.181] | +0.110 [+0.069, +0.157] | -0.020 [-0.031, -0.009]   | +0.032 [-0.046, +0.103]      |
| per jam, 2–6 jam     | +0.152 [+0.092, +0.220] | +0.129 [+0.083, +0.185] | -0.023 [-0.045, -0.001]   | +0.054 [-0.012, +0.121]      |
| per jam, 7–12 jam    | +0.013 [-0.067, +0.101] | +0.044 [+0.001, +0.094] | +0.031 [-0.012, +0.076]   | -0.001 [-0.065, +0.070]      |
| per jam, 13–24 jam   | +0.022 [-0.038, +0.091] | +0.070 [+0.035, +0.110] | +0.048 [+0.015, +0.079]   | -0.053 [-0.104, -0.008]      |
| per 6 jam, jam 1–6   | +0.076 [+0.019, +0.140] | +0.068 [+0.035, +0.104] | -0.009 [-0.038, +0.020]   | +0.019 [-0.044, +0.080]      |
| per 6 jam, jam 7–12  | -0.021 [-0.118, +0.067] | +0.024 [-0.030, +0.084] | +0.046 [+0.006, +0.093]   | +0.046 [-0.028, +0.117]      |
| per 6 jam, jam 13–18 | -0.018 [-0.110, +0.084] | +0.037 [-0.011, +0.097] | +0.055 [+0.008, +0.112]   | -0.062 [-0.120, -0.014]      |
| per 6 jam, jam 19–24 | +0.008 [-0.065, +0.081] | +0.043 [+0.005, +0.084] | +0.035 [-0.001, +0.076]   | -0.059 [-0.122, +0.001]      |

### Tambahan, tidak ada di rancangan: peluang hujan 6 jam di aplikasi

GRU dengan masukan final dan kurva `config/peluang_hujan_ecmwf.json`, yang dipakai aplikasi sampai 28 Desember 2026, seluruh masa uji. Hujan di bandara = ada laporan hujan dalam 6 jam itu, berapa pun jumlahnya.

| bandara          | peluang   |   disebut (%) |   arsip ECMWF ≥ 1 mm (%) |   hujan di bandara (%) |     n |
|:-----------------|:----------|--------------:|-------------------------:|-----------------------:|------:|
| Semarang         | 0–10%     |             4 |                        5 |                     12 | 23890 |
| Semarang         | 10–20%    |            15 |                       17 |                     23 |  9665 |
| Semarang         | 20–35%    |            27 |                       29 |                     37 |  9823 |
| Semarang         | 35–50%    |            42 |                       41 |                     46 |  7164 |
| Semarang         | 50–65%    |            57 |                       56 |                     46 |  4986 |
| Semarang         | 65–80%    |            71 |                       71 |                     48 |  2674 |
| Semarang         | 80–100%   |            86 |                       85 |                     67 |   749 |
| Yogyakarta (YIA) | 0–10%     |             4 |                        4 |                      4 | 15875 |
| Yogyakarta (YIA) | 10–20%    |            15 |                       20 |                     15 |  5362 |
| Yogyakarta (YIA) | 20–35%    |            27 |                       36 |                     30 |  5866 |
| Yogyakarta (YIA) | 35–50%    |            42 |                       50 |                     37 |  4609 |
| Yogyakarta (YIA) | 50–65%    |            58 |                       64 |                     38 |  3755 |
| Yogyakarta (YIA) | 65–80%    |            71 |                       75 |                     41 |  2340 |
| Yogyakarta (YIA) | 80–100%   |            87 |                       87 |                     52 |   821 |

## Uji 3. Pelatihan ulang XGBoost

Jam ke depan yang dinilai: 1, 3, 6, 9, 12, 18, 24. Perubahan galat dalam persen; negatif berarti lebih baik. "R0 acakan lain" = model R0 dengan bilangan acak berbeda, sebagai ukuran selisih yang hanya kebetulan (tambahan, tidak ada di rancangan).

| jadwal         |   pembaruan |   skor terhadap naif |   terhadap R0 |   p R0 | nyata R0   |   terhadap K0 |    p K0 | nyata K0   |   RMSE terhadap R0 |   p RMSE | nyata RMSE   |
|:---------------|------------:|---------------------:|--------------:|-------:|:-----------|--------------:|--------:|:-----------|-------------------:|---------:|:-------------|
| K0             |           0 |              -17.465 |        -0.525 |  0.000 | ya         |         0.000 | nan     | nan        |             -0.378 |    0.000 | ya           |
| T12            |           1 |              -17.666 |        -0.814 |  0.000 | ya         |        -0.290 |   0.000 | ya         |             -0.613 |    0.000 | ya           |
| T6             |           3 |              -17.761 |        -0.947 |  0.000 | ya         |        -0.424 |   0.000 | ya         |             -0.728 |    0.000 | ya           |
| T3             |           7 |              -17.810 |        -1.024 |  0.000 | ya         |        -0.502 |   0.000 | ya         |             -0.801 |    0.000 | ya           |
| R0 acakan lain |           0 |              -17.110 |        -0.019 |  0.109 | tidak      |         0.508 |   0.000 | ya         |             -0.007 |    0.532 | tidak        |

### Per variabel, terhadap R0 (%)

|                |   Suhu |   Kelembapan |   Awan |   Hujan |
|:---------------|-------:|-------------:|-------:|--------:|
| K0             |  -0.98 |        -0.84 |  +0.13 |   -0.41 |
| T12            |  -1.36 |        -1.48 |  +0.07 |   -0.48 |
| T6             |  -1.54 |        -1.72 |  -0.06 |   -0.47 |
| T3             |  -1.67 |        -1.90 |  -0.06 |   -0.47 |
| R0 acakan lain |  -0.10 |        +0.02 |  +0.01 |   -0.02 |

### Antarjadwal

| a   | b   |   selisih |     p | nyata   |
|:----|:----|----------:|------:|:--------|
| T12 | T3  |     0.212 | 0.000 | ya      |
| T6  | T3  |     0.078 | 0.000 | ya      |
| T12 | T6  |     0.134 | 0.000 | ya      |

### Per setengah tahun, terhadap R0

* = nyata (Diebold–Mariano mingguan, FDR 5%).

|                | 2025-I   | 2025-II   | 2026-I   | 2026-II   |
|:---------------|:---------|:----------|:---------|:----------|
| K0             | -0.7*    | -0.5*     | -0.5*    | -0.4*     |
| T12            | -0.7*    | -0.5*     | -1.4*    | -0.7*     |
| T6             | -0.7*    | -0.8*     | -1.4*    | -1.0*     |
| T3             | -0.9*    | -0.8*     | -1.4*    | -1.1*     |
| R0 acakan lain | -0.0     | -0.0      | +0.0     | -0.1*     |

### Sebelum IFS 50r1, terhadap R0 (%)

|                |   Suhu |   Kelembapan |   Awan |   Hujan |   rata-rata |
|:---------------|-------:|-------------:|-------:|--------:|------------:|
| K0             |  -1.12 |        -0.94 |  +0.14 |   -0.39 |       -0.58 |
| T12            |  -1.44 |        -1.43 |  +0.02 |   -0.49 |       -0.84 |
| T6             |  -1.57 |        -1.66 |  -0.05 |   -0.47 |       -0.94 |
| T3             |  -1.70 |        -1.84 |  -0.09 |   -0.47 |       -1.03 |
| R0 acakan lain |  -0.04 |        +0.02 |  -0.03 |   +0.01 |       -0.01 |

### Sesudah IFS 50r1, terhadap R0 (%)

|                |   Suhu |   Kelembapan |   Awan |   Hujan |   rata-rata |
|:---------------|-------:|-------------:|-------:|--------:|------------:|
| K0             |  -0.64 |        -0.62 |  +0.12 |   -0.50 |       -0.41 |
| T12            |  -1.17 |        -1.58 |  +0.15 |   -0.42 |       -0.75 |
| T6             |  -1.46 |        -1.87 |  -0.07 |   -0.42 |       -0.96 |
| T3             |  -1.57 |        -2.04 |  -0.02 |   -0.44 |       -1.02 |
| R0 acakan lain |  -0.24 |        +0.03 |  +0.08 |   -0.18 |       -0.08 |

### Per kelompok jam, terhadap R0 (%)

|                |   1 jam |   3 dan 6 jam |   9 dan 12 jam |   18 dan 24 jam |
|:---------------|--------:|--------------:|---------------:|----------------:|
| K0             |   -0.71 |         -0.69 |          -0.40 |           -0.31 |
| T12            |   -1.15 |         -1.05 |          -0.64 |           -0.41 |
| T6             |   -1.38 |         -1.21 |          -0.74 |           -0.46 |
| T3             |   -1.54 |         -1.27 |          -0.80 |           -0.49 |
| R0 acakan lain |   +0.04 |         +0.00 |          -0.02 |           -0.10 |

### MAE dalam satuan asli, rata-rata 7 jam yang dinilai

|                |   Suhu |   Kelembapan |   Awan |   Hujan |
|:---------------|-------:|-------------:|-------:|--------:|
| R0             |  0.615 |        3.955 | 18.159 |   0.292 |
| K0             |  0.609 |        3.927 | 18.178 |   0.291 |
| T12            |  0.607 |        3.905 | 18.160 |   0.290 |
| T6             |  0.607 |        3.897 | 18.136 |   0.290 |
| T3             |  0.606 |        3.892 | 18.134 |   0.291 |
| R0 acakan lain |  0.614 |        3.956 | 18.161 |   0.292 |

### Tambahan, tidak ada di rancangan: sesudah model melihat data IFS 50r1 (terbit sejak 1 Juli 2026)

T3 dan T6 sudah dilatih dengan data 50r1, K0 dan T12 belum. T3 terhadap T12: -0.38% (p = 0.0000, 25 minggu). Perubahan MAE terhadap R0 dalam persen; bias = rata-rata prediksi dikurangi jawaban.

|                |   Suhu |   Kelembapan |   Awan |   Hujan |   bias awan (poin) |   bias suhu (°C) |
|:---------------|-------:|-------------:|-------:|--------:|-------------------:|-----------------:|
| R0             |  +0.00 |        +0.00 |  +0.00 |   +0.00 |              +4.15 |            -0.07 |
| K0             |  -0.67 |        -0.52 |  +0.03 |   -0.32 |              +4.48 |            -0.06 |
| T12            |  -1.10 |        -1.36 |  +0.09 |   -0.32 |              +4.62 |            -0.07 |
| T6             |  -1.47 |        -1.73 |  -0.20 |   -0.32 |              +4.46 |            -0.07 |
| T3             |  -1.62 |        -1.91 |  -0.15 |   -0.38 |              +4.30 |            -0.07 |
| R0 acakan lain |  -0.27 |        +0.05 |  +0.04 |   -0.17 |              +4.07 |            -0.07 |

Bias awan R0 sebelum 12 Mei 2026: -0.54 poin.

### Waktu melatih di laptop

| pembaruan   | contoh (juta)   |   28 model (menit) |   perkiraan 96 model (menit) |
|:------------|:----------------|-------------------:|-----------------------------:|
| 2025-01-01  | 2.80            |                102 |                          291 |
| 2025-04-01  | 2.89            |                103 |                          295 |
| 2025-07-01  | 2.98            |                106 |                          303 |
| 2025-10-01  | 3.06            |                126 |                          359 |
| 2026-01-01  | 3.15            |                107 |                          307 |
| 2026-04-01  | 3.24            |                108 |                          308 |
| 2026-07-01  | 3.33            |                134 |                          382 |
| 2026-10-01  | 3.41            |                118 |                          336 |
