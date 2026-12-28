# Tabel seleksi metode (data sampel)

Dibuat oleh `scripts/screen_report.py`. Penilaian memakai tahun 2024. Persentase = galat (MAE) dibanding pembanding naif terbaik pada irisan yang sama, dirata-ratakan atas 4 variabel × 4 kelompok horizon (diskalakan dengan galat naif setahun); negatif berarti lebih baik.

## 1. Peringkat model

| model                                |   galat_vs_naif |   rmse_vs_naif |   selisih_dari_terbaik | dm_linear_S4   | dm_gru_S4   | juara_di                                                                                                                                                             | lolos   |   seeds |   val_loss |   detik |
|:-------------------------------------|----------------:|---------------:|-----------------------:|:---------------|:------------|:---------------------------------------------------------------------------------------------------------------------------------------------------------------------|:--------|--------:|-----------:|--------:|
| XGBoost                              |          -15.18 |         -16.52 |                   0.00 | lebih baik     | lebih baik  | Suhu 1 jam, Suhu 2–6 jam, Suhu 7–12 jam, Suhu 13–24 jam, Kelembapan 1 jam, Kelembapan 2–6 jam, Kelembapan 7–12 jam, Kelembapan 13–24 jam, Hujan 1 jam, Hujan 2–6 jam | True    |       2 |       0.41 |  180.13 |
| Regresi linier                       |          -10.32 |         -13.15 |                   5.73 | -              | lebih baik  |                                                                                                                                                                      | False   |       2 |       0.42 |   21.52 |
| Regresi linier (tanpa fitur spasial) |           -9.57 |         -12.64 |                   6.61 | lebih buruk    | lebih baik  |                                                                                                                                                                      | False   |       2 |       0.42 |   19.96 |
| NLinear                              |           -8.82 |          -8.39 |                   7.50 | lebih buruk    | lebih baik  |                                                                                                                                                                      | False   |       2 |       0.46 |   20.01 |
| GRU + bobot nilai terakhir           |           -8.61 |         -11.85 |                   7.74 | lebih buruk    | lebih baik  |                                                                                                                                                                      | False   |       2 |       0.43 |  581.95 |
| TCN                                  |           -7.90 |         -11.69 |                   8.57 | lebih buruk    | lebih baik  | Hujan 13–24 jam                                                                                                                                                      | True    |       2 |       0.43 |  780.70 |
| DLinear                              |           -7.16 |          -9.03 |                   9.45 | lebih buruk    | setara      |                                                                                                                                                                      | False   |       2 |       0.45 |   24.14 |
| GRU (tanpa fitur spasial)            |           -6.70 |         -10.62 |                   9.99 | lebih buruk    | lebih baik  |                                                                                                                                                                      | False   |       2 |       0.43 |  233.85 |
| GRU                                  |           -6.15 |         -10.51 |                  10.64 | lebih buruk    | -           |                                                                                                                                                                      | False   |       2 |       0.43 |  304.48 |
| GNN arah angin                       |           -5.89 |         -10.46 |                  10.95 | lebih buruk    | setara      |                                                                                                                                                                      | False   |       2 |       0.43 |  544.56 |
| CNN-GRU                              |           -5.73 |         -10.28 |                  11.14 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       2 |       0.43 |  320.78 |
| Transformer                          |           -5.63 |          -9.90 |                  11.26 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       2 |       0.43 | 1123.35 |
| GNN arah angin (tanpa fitur spasial) |           -5.17 |         -10.00 |                  11.80 | lebih buruk    | lebih buruk | Hujan 7–12 jam                                                                                                                                                       | True    |       2 |       0.43 | 1961.11 |
| CNN-LSTM                             |           -4.27 |          -8.93 |                  12.86 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       2 |       0.44 |  368.91 |
| LSTM (tanpa fitur spasial)           |           -2.03 |          -7.68 |                  15.50 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       2 |       0.44 |  279.66 |
| LSTM                                 |           -1.82 |          -7.53 |                  15.75 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       2 |       0.44 |  165.06 |
| LSTM seq2seq                         |            0.58 |          -5.80 |                  18.57 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       2 |       0.44 |  280.97 |
| Nilai 24 jam lalu                    |           21.37 |          22.50 |                  43.08 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       1 |       0.00 |    0.00 |
| Klimatologi                          |           23.04 |          11.18 |                  45.05 | lebih buruk    | lebih buruk |                                                                                                                                                                      | False   |       1 |       0.00 |    0.00 |
| Nilai terakhir (persistence)         |           87.24 |          81.22 |                 120.74 | lebih buruk    | lebih buruk | Awan 1 jam                                                                                                                                                           | True    |       1 |       0.00 |    0.00 |

Kolom dm: uji Diebold–Mariano harian terhadap regresi linier S4 dan GRU S4, FDR 5%.

## 2. MAE per variabel dan horizon

### Suhu

| model                                |   Suhu 1 jam |   Suhu 2–6 jam |   Suhu 7–12 jam |   Suhu 13–24 jam |
|:-------------------------------------|-------------:|---------------:|----------------:|-----------------:|
| XGBoost                              |        0.361 |          0.595 |           0.705 |            0.751 |
| Regresi linier                       |        0.442 |          0.675 |           0.761 |            0.787 |
| Regresi linier (tanpa fitur spasial) |        0.439 |          0.681 |           0.767 |            0.780 |
| NLinear                              |        0.426 |          0.716 |           0.798 |            0.800 |
| GRU + bobot nilai terakhir           |        0.426 |          0.717 |           0.812 |            0.823 |
| TCN                                  |        0.516 |          0.704 |           0.784 |            0.815 |
| DLinear                              |        0.436 |          0.719 |           0.796 |            0.801 |
| GRU (tanpa fitur spasial)            |        0.512 |          0.715 |           0.796 |            0.813 |
| GRU                                  |        0.539 |          0.715 |           0.799 |            0.816 |
| GNN arah angin                       |        0.539 |          0.732 |           0.809 |            0.837 |
| CNN-GRU                              |        0.552 |          0.716 |           0.796 |            0.814 |
| Transformer                          |        0.528 |          0.731 |           0.810 |            0.847 |
| GNN arah angin (tanpa fitur spasial) |        0.559 |          0.730 |           0.810 |            0.821 |
| CNN-LSTM                             |        0.593 |          0.732 |           0.824 |            0.846 |
| LSTM (tanpa fitur spasial)           |        0.591 |          0.752 |           0.826 |            0.837 |
| LSTM                                 |        0.614 |          0.762 |           0.829 |            0.834 |
| LSTM seq2seq                         |        0.618 |          0.770 |           0.849 |            0.867 |
| Nilai 24 jam lalu                    |        0.820 |          0.816 |           0.818 |            0.819 |
| Klimatologi                          |        0.987 |          0.988 |           0.989 |            0.988 |
| Nilai terakhir (persistence)         |        0.725 |          2.294 |           4.006 |            2.804 |

### Kelembapan

| model                                |   Kelembapan 1 jam |   Kelembapan 2–6 jam |   Kelembapan 7–12 jam |   Kelembapan 13–24 jam |
|:-------------------------------------|-------------------:|---------------------:|----------------------:|-----------------------:|
| XGBoost                              |              2.112 |                3.545 |                 4.280 |                  4.549 |
| Regresi linier                       |              2.442 |                3.815 |                 4.435 |                  4.665 |
| Regresi linier (tanpa fitur spasial) |              2.412 |                3.858 |                 4.466 |                  4.631 |
| NLinear                              |              2.416 |                4.260 |                 4.859 |                  4.922 |
| GRU + bobot nilai terakhir           |              2.420 |                4.038 |                 4.691 |                  4.797 |
| TCN                                  |              2.819 |                4.006 |                 4.533 |                  4.727 |
| DLinear                              |              2.437 |                4.263 |                 4.832 |                  4.904 |
| GRU (tanpa fitur spasial)            |              2.897 |                4.069 |                 4.616 |                  4.761 |
| GRU                                  |              3.004 |                4.121 |                 4.640 |                  4.760 |
| GNN arah angin                       |              2.986 |                4.049 |                 4.691 |                  4.868 |
| CNN-GRU                              |              3.148 |                4.139 |                 4.642 |                  4.777 |
| Transformer                          |              2.977 |                4.076 |                 4.656 |                  4.873 |
| GNN arah angin (tanpa fitur spasial) |              3.109 |                4.104 |                 4.669 |                  4.826 |
| CNN-LSTM                             |              3.203 |                4.113 |                 4.688 |                  4.822 |
| LSTM (tanpa fitur spasial)           |              3.332 |                4.289 |                 4.745 |                  4.829 |
| LSTM                                 |              3.482 |                4.296 |                 4.786 |                  4.859 |
| LSTM seq2seq                         |              3.668 |                4.438 |                 4.880 |                  5.079 |
| Nilai 24 jam lalu                    |              5.077 |                5.075 |                 5.082 |                  5.088 |
| Klimatologi                          |              5.563 |                5.565 |                 5.568 |                  5.573 |
| Nilai terakhir (persistence)         |              3.321 |                9.651 |                16.600 |                 12.142 |

### Awan

| model                                |   Awan 1 jam |   Awan 2–6 jam |   Awan 7–12 jam |   Awan 13–24 jam |
|:-------------------------------------|-------------:|---------------:|----------------:|-----------------:|
| XGBoost                              |       10.328 |         17.505 |          21.475 |           22.501 |
| Regresi linier                       |       11.457 |         18.289 |          20.783 |           21.933 |
| Regresi linier (tanpa fitur spasial) |       11.839 |         18.485 |          21.404 |           22.245 |
| NLinear                              |       10.762 |         17.633 |          20.713 |           21.714 |
| GRU + bobot nilai terakhir           |       11.048 |         18.426 |          21.661 |           22.164 |
| TCN                                  |       11.924 |         18.247 |          20.843 |           22.000 |
| DLinear                              |       10.974 |         18.578 |          21.973 |           22.997 |
| GRU (tanpa fitur spasial)            |       11.925 |         18.552 |          21.607 |           22.294 |
| GRU                                  |       12.089 |         18.429 |          21.415 |           22.070 |
| GNN arah angin                       |       12.418 |         18.425 |          21.133 |           21.758 |
| CNN-GRU                              |       12.229 |         18.344 |          21.518 |           22.282 |
| Transformer                          |       12.574 |         18.080 |          20.858 |           21.699 |
| GNN arah angin (tanpa fitur spasial) |       12.898 |         18.762 |          21.596 |           22.670 |
| CNN-LSTM                             |       12.880 |         18.364 |          21.124 |           21.891 |
| LSTM (tanpa fitur spasial)           |       14.152 |         19.359 |          21.904 |           22.439 |
| LSTM                                 |       14.033 |         19.015 |          21.507 |           22.174 |
| LSTM seq2seq                         |       15.856 |         19.140 |          21.260 |           22.259 |
| Nilai 24 jam lalu                    |       23.657 |         23.177 |          23.291 |           23.277 |
| Klimatologi                          |       23.615 |         23.692 |          23.660 |           23.649 |
| Nilai terakhir (persistence)         |       10.106 |         17.917 |          22.679 |           23.760 |

### Hujan

| model                                |   Hujan 1 jam |   Hujan 2–6 jam |   Hujan 7–12 jam |   Hujan 13–24 jam |
|:-------------------------------------|--------------:|----------------:|-----------------:|------------------:|
| XGBoost                              |         0.254 |           0.303 |            0.317 |             0.329 |
| Regresi linier                       |         0.277 |           0.318 |            0.327 |             0.330 |
| Regresi linier (tanpa fitur spasial) |         0.281 |           0.314 |            0.330 |             0.337 |
| NLinear                              |         0.282 |           0.320 |            0.332 |             0.337 |
| GRU + bobot nilai terakhir           |         0.278 |           0.313 |            0.327 |             0.337 |
| TCN                                  |         0.286 |           0.309 |            0.317 |             0.325 |
| DLinear                              |         0.286 |           0.327 |            0.337 |             0.343 |
| GRU (tanpa fitur spasial)            |         0.280 |           0.315 |            0.325 |             0.334 |
| GRU                                  |         0.278 |           0.313 |            0.325 |             0.338 |
| GNN arah angin                       |         0.277 |           0.312 |            0.318 |             0.336 |
| CNN-GRU                              |         0.288 |           0.311 |            0.318 |             0.332 |
| Transformer                          |         0.280 |           0.318 |            0.330 |             0.338 |
| GNN arah angin (tanpa fitur spasial) |         0.276 |           0.309 |            0.311 |             0.330 |
| CNN-LSTM                             |         0.282 |           0.312 |            0.329 |             0.334 |
| LSTM (tanpa fitur spasial)           |         0.289 |           0.314 |            0.326 |             0.334 |
| LSTM                                 |         0.288 |           0.310 |            0.327 |             0.335 |
| LSTM seq2seq                         |         0.290 |           0.311 |            0.322 |             0.329 |
| Nilai 24 jam lalu                    |         0.424 |           0.428 |            0.428 |             0.429 |
| Klimatologi                          |         0.339 |           0.335 |            0.335 |             0.338 |
| Nilai terakhir (persistence)         |         0.334 |           0.445 |            0.501 |             0.483 |

## 3. Per musim

|                                      |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|
| XGBoost                              |             -12.4 |                 -12.3 |               -16.6 |                 -16.4 |
| Regresi linier                       |              -7.9 |                  -9.3 |               -10.4 |                 -10.4 |
| Regresi linier (tanpa fitur spasial) |              -7.2 |                  -8.1 |                -9.6 |                 -10.1 |
| NLinear                              |              -3.2 |                  -7.6 |               -10.8 |                 -10.4 |
| GRU + bobot nilai terakhir           |              -6.8 |                  -6.4 |                -9.1 |                  -8.8 |
| TCN                                  |              -6.2 |                  -6.2 |                -7.6 |                  -8.3 |
| DLinear                              |              -2.6 |                  -6.4 |                -7.6 |                  -8.7 |
| GRU (tanpa fitur spasial)            |              -6.6 |                  -4.3 |                -5.4 |                  -7.1 |
| GRU                                  |              -5.9 |                  -4.1 |                -5.4 |                  -5.8 |
| GNN arah angin                       |              -5.6 |                  -3.2 |                -4.6 |                  -6.6 |
| CNN-GRU                              |              -5.4 |                  -4.0 |                -4.5 |                  -5.4 |
| Transformer                          |              -5.3 |                  -3.6 |                -4.5 |                  -5.5 |
| GNN arah angin (tanpa fitur spasial) |              -4.7 |                  -3.7 |                -3.4 |                  -5.3 |
| CNN-LSTM                             |              -3.0 |                  -2.5 |                -4.2 |                  -3.8 |
| LSTM (tanpa fitur spasial)           |              -2.7 |                  +0.6 |                +0.1 |                  -2.3 |
| LSTM                                 |              -2.1 |                  +0.1 |                +0.2 |                  -1.8 |
| LSTM seq2seq                         |              -2.1 |                  +4.2 |                +4.1 |                  +0.1 |
| Nilai 24 jam lalu                    |             +27.2 |                 +22.7 |               +22.0 |                 +18.2 |
| Klimatologi                          |             +11.4 |                 +27.2 |               +27.6 |                 +30.4 |
| Nilai terakhir (persistence)         |             +67.6 |                 +78.9 |              +113.1 |                 +96.8 |

### Suhu

|                                      |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|
| XGBoost                              |             -24.7 |                 -23.1 |               -25.9 |                 -23.9 |
| Regresi linier                       |             -17.6 |                 -16.0 |               -16.2 |                 -15.3 |
| Regresi linier (tanpa fitur spasial) |             -17.6 |                 -16.5 |               -16.1 |                 -14.7 |
| NLinear                              |             -11.8 |                 -13.5 |               -15.9 |                 -15.0 |
| GRU + bobot nilai terakhir           |             -17.1 |                 -10.2 |               -13.1 |                 -10.9 |
| TCN                                  |             -14.0 |                  -8.9 |               -11.7 |                 -10.2 |
| DLinear                              |             -11.8 |                 -13.0 |               -15.5 |                 -14.3 |
| GRU (tanpa fitur spasial)            |             -16.4 |                  -8.4 |                -9.5 |                  -8.7 |
| GRU                                  |             -15.1 |                  -6.5 |                -9.2 |                  -7.5 |
| GNN arah angin                       |             -13.4 |                  -3.7 |                -7.8 |                  -7.3 |
| CNN-GRU                              |             -14.4 |                  -7.4 |                -7.9 |                  -7.3 |
| Transformer                          |             -13.4 |                  -5.1 |                -7.5 |                  -6.5 |
| GNN arah angin (tanpa fitur spasial) |             -13.3 |                  -6.7 |                -5.2 |                  -7.0 |
| CNN-LSTM                             |              -7.9 |                  -1.8 |                -8.4 |                  -3.7 |
| LSTM (tanpa fitur spasial)           |             -11.5 |                  -3.1 |                -3.3 |                  -2.6 |
| LSTM                                 |              -9.1 |                  -2.4 |                -3.2 |                  -1.7 |
| LSTM seq2seq                         |             -10.1 |                  +0.5 |                +0.2 |                  +0.9 |

### Kelembapan

|                                      |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|
| XGBoost                              |             -17.8 |                 -21.4 |               -23.9 |                 -23.5 |
| Regresi linier                       |             -11.5 |                 -16.7 |               -18.9 |                 -18.6 |
| Regresi linier (tanpa fitur spasial) |             -11.7 |                 -17.5 |               -18.3 |                 -18.3 |
| NLinear                              |              -3.8 |                 -11.9 |               -14.4 |                 -13.3 |
| GRU + bobot nilai terakhir           |             -11.1 |                 -12.1 |               -15.4 |                 -15.5 |
| TCN                                  |              -7.7 |                 -10.6 |               -14.2 |                 -14.5 |
| DLinear                              |              -3.8 |                 -12.0 |               -14.2 |                 -13.6 |
| GRU (tanpa fitur spasial)            |              -9.6 |                  -9.0 |               -11.6 |                 -11.6 |
| GRU                                  |              -7.6 |                  -7.2 |               -11.3 |                 -10.7 |
| GNN arah angin                       |              -6.8 |                  -6.9 |                -9.1 |                 -12.5 |
| CNN-GRU                              |              -6.5 |                  -6.8 |                -8.6 |                  -9.9 |
| Transformer                          |              -7.6 |                  -8.1 |               -10.6 |                  -9.8 |
| GNN arah angin (tanpa fitur spasial) |              -7.8 |                  -8.2 |                -6.8 |                  -9.9 |
| CNN-LSTM                             |              -5.3 |                  -5.7 |                -9.3 |                  -8.5 |
| LSTM (tanpa fitur spasial)           |              -4.2 |                  -3.6 |                -6.4 |                  -6.0 |
| LSTM                                 |              -2.1 |                  -2.2 |                -4.2 |                  -5.5 |
| LSTM seq2seq                         |              -0.1 |                  +1.7 |                +1.1 |                  -2.1 |

### Awan

|                                      |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|
| XGBoost                              |              +4.1 |                  +0.6 |                -3.4 |                  -2.6 |
| Regresi linier                       |              +7.7 |                  -0.4 |                -1.2 |                  +2.8 |
| Regresi linier (tanpa fitur spasial) |             +12.4 |                  +3.5 |                +1.1 |                  +2.4 |
| NLinear                              |              +3.2 |                  -2.4 |                -2.0 |                  -3.1 |
| GRU + bobot nilai terakhir           |              +9.7 |                  -0.3 |                +0.1 |                  +1.7 |
| TCN                                  |              +8.4 |                  +0.5 |                +1.2 |                  +3.0 |
| DLinear                              |             +27.1 |                  +1.9 |                -2.0 |                  +0.1 |
| GRU (tanpa fitur spasial)            |             +11.0 |                  +3.1 |                +3.4 |                  +2.5 |
| GRU                                  |             +10.6 |                  +1.0 |                +3.1 |                  +4.2 |
| GNN arah angin                       |             +12.9 |                  +1.3 |                +2.4 |                  +4.4 |
| CNN-GRU                              |             +12.2 |                  +1.9 |                +2.6 |                  +5.5 |
| Transformer                          |              +9.1 |                  +0.8 |                +3.5 |                  +3.2 |
| GNN arah angin (tanpa fitur spasial) |             +24.4 |                  +5.2 |                +2.7 |                  +7.3 |
| CNN-LSTM                             |             +11.1 |                  +2.3 |                +4.4 |                  +5.9 |
| LSTM (tanpa fitur spasial)           |             +21.7 |                 +11.6 |                +9.4 |                  +8.3 |
| LSTM                                 |             +19.5 |                  +7.9 |                +7.7 |                  +9.3 |
| LSTM seq2seq                         |             +16.1 |                 +16.9 |               +13.0 |                 +12.3 |

### Hujan

|                                      |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|
| XGBoost                              |              -7.0 |                  -7.5 |               -17.6 |                 -14.5 |
| Regresi linier                       |              -5.0 |                  -5.6 |                -1.6 |                  -9.4 |
| Regresi linier (tanpa fitur spasial) |              -4.4 |                  -3.9 |                -4.4 |                  -8.6 |
| NLinear                              |              +0.0 |                  -3.9 |               -16.4 |                  -9.4 |
| GRU + bobot nilai terakhir           |              -3.3 |                  -4.1 |               -11.5 |                  -9.9 |
| TCN                                  |              -4.8 |                  -6.4 |                -8.2 |                 -11.3 |
| DLinear                              |              -5.0 |                  -3.9 |               +19.2 |                  -5.8 |
| GRU (tanpa fitur spasial)            |              -4.1 |                  -3.8 |                -7.8 |                 -10.4 |
| GRU                                  |              -4.2 |                  -4.2 |                -8.8 |                  -9.2 |
| GNN arah angin                       |              -5.5 |                  -4.0 |                -7.3 |                 -11.2 |
| CNN-GRU                              |              -4.4 |                  -4.3 |                -9.2 |                 -10.3 |
| Transformer                          |              -3.5 |                  -2.9 |                -6.8 |                  -9.1 |
| GNN arah angin (tanpa fitur spasial) |              -6.2 |                  -5.7 |               -11.9 |                 -12.0 |
| CNN-LSTM                             |              -2.8 |                  -4.8 |               -10.9 |                  -9.3 |
| LSTM (tanpa fitur spasial)           |              -3.4 |                  -3.1 |                -7.2 |                  -9.6 |
| LSTM                                 |              -3.8 |                  -3.0 |                -6.4 |                 -10.2 |
| LSTM seq2seq                         |              -3.5 |                  -2.4 |               -11.6 |                 -12.3 |

### MAE XGBoost dalam satuan asli

|            |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-----------|------------------:|----------------------:|--------------------:|----------------------:|
| Suhu       |             0.623 |                 0.565 |               0.587 |                 0.638 |
| Kelembapan |             3.455 |                 3.325 |               3.678 |                 4.026 |
| Awan       |             8.909 |                18.352 |              25.461 |                18.814 |
| Hujan      |             0.530 |                 0.332 |               0.086 |                 0.261 |

### MAE Regresi linier dalam satuan asli

|            |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-----------|------------------:|----------------------:|--------------------:|----------------------:|
| Suhu       |             0.677 |                 0.616 |               0.664 |                 0.709 |
| Kelembapan |             3.698 |                 3.506 |               3.895 |                 4.258 |
| Awan       |             8.931 |                17.789 |              25.791 |                19.679 |
| Hujan      |             0.541 |                 0.339 |               0.102 |                 0.277 |

### MAE GRU dalam satuan asli

|            |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-----------|------------------:|----------------------:|--------------------:|----------------------:|
| Suhu       |             0.693 |                 0.683 |               0.719 |                 0.773 |
| Kelembapan |             3.819 |                 3.863 |               4.224 |                 4.614 |
| Awan       |             9.169 |                17.998 |              26.759 |                19.795 |
| Hujan      |             0.546 |                 0.344 |               0.095 |                 0.277 |

### Keadaan cuaca 2024 menurut data

|                             |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:----------------------------|------------------:|----------------------:|--------------------:|----------------------:|
| suhu rata-rata (°C)         |             25.86 |                 26.56 |               26.06 |                 26.78 |
| awan rata-rata (%)          |             93.11 |                 78.38 |               60.12 |                 77.46 |
| hujan (mm/hari)             |             13.10 |                  7.53 |                1.62 |                  5.83 |
| jam dengan hujan ≥ 1 mm (%) |             13.60 |                  7.50 |                1.57 |                  5.80 |

## 4. Per bulan

|                                      |     1 |     2 |     3 |     4 |     5 |     6 |      7 |      8 |      9 |     10 |    11 |    12 |
|:-------------------------------------|------:|------:|------:|------:|------:|------:|-------:|-------:|-------:|-------:|------:|------:|
| XGBoost                              | -13.4 | -12.5 | -12.3 | -10.3 | -11.5 | -15.3 |  -17.5 |  -14.0 |  -16.1 |  -14.7 | -13.1 |  -8.0 |
| Regresi linier                       | -10.0 |  -7.8 |  -8.7 |  -8.0 |  -8.2 | -11.0 |  -11.3 |   -5.8 |   -9.6 |   -8.3 |  -7.6 |  -2.8 |
| Regresi linier (tanpa fitur spasial) |  -9.6 |  -5.9 |  -7.3 |  -6.2 |  -7.9 | -10.0 |  -10.3 |   -5.2 |   -9.1 |   -7.7 |  -7.6 |  -2.8 |
| NLinear                              |  -6.2 |  -1.6 |  -5.7 |  -4.0 | -10.4 |  -9.8 |  -10.9 |   -8.7 |   -9.0 |  -11.5 |  -5.3 |  +1.6 |
| GRU + bobot nilai terakhir           |  -8.5 |  -6.0 |  -6.7 |  -4.9 |  -4.4 | -10.0 |  -10.5 |   -3.4 |   -7.9 |   -7.7 |  -5.2 |  -2.6 |
| TCN                                  |  -8.1 |  -6.1 |  -6.0 |  -5.5 |  -4.1 |  -8.8 |   -8.8 |   -1.5 |   -7.3 |   -6.5 |  -5.3 |  -1.0 |
| DLinear                              |  -5.4 |  -1.6 |  -4.9 |  -3.7 |  -7.6 |  -7.9 |   -7.1 |   -4.5 |   -7.4 |   -8.9 |  -4.2 |  +2.6 |
| GRU (tanpa fitur spasial)            |  -8.3 |  -5.8 |  -4.1 |  -3.7 |  -1.9 |  -7.3 |   -6.9 |   +1.8 |   -4.9 |   -5.5 |  -5.1 |  -2.3 |
| GRU                                  |  -7.6 |  -5.7 |  -4.8 |  -3.6 |  -0.5 |  -7.0 |   -7.3 |   +1.7 |   -4.5 |   -4.2 |  -2.8 |  -1.2 |
| GNN arah angin                       |  -7.5 |  -5.3 |  -3.7 |  -3.2 |  +0.4 |  -6.0 |   -6.5 |   +2.5 |   -4.7 |   -4.7 |  -4.6 |  -0.6 |
| CNN-GRU                              |  -7.3 |  -5.1 |  -4.1 |  -3.4 |  -1.4 |  -7.1 |   -6.1 |   +3.4 |   -4.0 |   -3.1 |  -3.2 |  -0.7 |
| Transformer                          |  -7.2 |  -4.3 |  -3.8 |  -2.6 |  -1.3 |  -6.8 |   -6.2 |   +3.4 |   -4.2 |   -3.1 |  -3.4 |  -1.2 |
| GNN arah angin (tanpa fitur spasial) |  -6.2 |  -4.2 |  -3.5 |  -2.7 |  -1.8 |  -5.7 |   -5.1 |   +4.3 |   -3.3 |   -2.8 |  -3.7 |  -0.4 |
| CNN-LSTM                             |  -4.1 |  -3.1 |  -1.7 |  -2.0 |  -0.6 |  -5.7 |   -6.7 |   +3.4 |   -3.1 |   -0.6 |  -1.7 |  +1.5 |
| LSTM (tanpa fitur spasial)           |  -4.3 |  -1.3 |  +0.4 |  +0.6 |  +4.0 |  -2.2 |   -2.1 |   +8.4 |   +0.3 |   +0.3 |  -1.3 |  +0.8 |
| LSTM                                 |  -3.9 |  -1.4 |  -0.4 |  +0.5 |  +3.7 |  -2.3 |   -1.8 |   +8.6 |   +0.3 |   +0.7 |  -0.1 |  +2.5 |
| LSTM seq2seq                         |  -3.6 |  -0.7 |  +2.5 |  +4.3 |  +9.4 |  +1.3 |   +2.3 |  +12.8 |   +2.8 |   +3.8 |  +0.0 |  +1.3 |
| Nilai 24 jam lalu                    | +23.1 | +27.7 | +27.0 | +24.6 | +20.1 | +23.7 |  +20.4 |  +26.1 |  +23.8 |  +16.6 | +21.4 | +35.2 |
| Klimatologi                          | +12.2 | +10.6 | +25.2 | +18.9 | +42.2 | +22.5 |  +28.9 |  +36.0 |  +32.9 |  +50.6 | +17.4 | +15.4 |
| Nilai terakhir (persistence)         | +63.3 | +68.8 | +66.5 | +80.2 | +97.0 | +92.6 | +110.6 | +145.7 | +113.8 | +113.3 | +77.3 | +76.6 |

## 5. Per wilayah

|                                      |   Pantai selatan (< 20 km) |   Pantai utara (< 20 km) |   Pedalaman rendah |   Pegunungan (≥ 500 m) |
|:-------------------------------------|---------------------------:|-------------------------:|-------------------:|-----------------------:|
| XGBoost                              |                      -14.4 |                    -14.3 |              -16.2 |                  -13.7 |
| Regresi linier                       |                       -8.5 |                    -10.5 |              -11.1 |                   -7.8 |
| Regresi linier (tanpa fitur spasial) |                       -9.2 |                     -9.4 |              -10.1 |                   -6.7 |
| NLinear                              |                       -8.8 |                     -8.6 |               -9.1 |                   -7.2 |
| GRU + bobot nilai terakhir           |                       -6.6 |                     -7.6 |              -10.2 |                   -6.1 |
| TCN                                  |                       -5.4 |                     -7.1 |               -9.5 |                   -5.4 |
| DLinear                              |                       -7.5 |                     -6.6 |               -7.6 |                   -5.7 |
| GRU (tanpa fitur spasial)            |                       -5.6 |                     -5.9 |               -8.0 |                   -3.3 |
| GRU                                  |                       -3.5 |                     -5.6 |               -7.9 |                   -2.1 |
| GNN arah angin                       |                       -2.2 |                     -5.0 |               -7.8 |                   -4.0 |
| CNN-GRU                              |                       -2.7 |                     -5.1 |               -7.6 |                   -1.8 |
| Transformer                          |                       -3.7 |                     -4.4 |               -7.3 |                   -3.6 |
| GNN arah angin (tanpa fitur spasial) |                       -2.4 |                     -4.5 |               -6.7 |                   -2.8 |
| CNN-LSTM                             |                       -1.5 |                     -3.1 |               -6.5 |                   -0.3 |
| LSTM (tanpa fitur spasial)           |                       -0.4 |                     -0.8 |               -3.8 |                   +1.1 |
| LSTM                                 |                       +2.5 |                     -0.9 |               -4.2 |                   +1.9 |
| LSTM seq2seq                         |                       +5.0 |                     +0.9 |               -1.6 |                   +5.7 |
| Nilai 24 jam lalu                    |                      +21.1 |                    +22.8 |              +20.5 |                  +21.8 |
| Klimatologi                          |                      +26.5 |                    +27.8 |              +19.5 |                  +19.0 |
| Nilai terakhir (persistence)         |                      +84.7 |                    +88.3 |              +88.1 |                  +83.1 |

## 6. Saat hujan (≥ 1 mm/jam) dan tidak

|                                      |   Suhu — hujan |   Suhu — tidak |   Kelembapan — hujan |   Kelembapan — tidak |   Awan — hujan |   Awan — tidak |   Hujan — hujan |   Hujan — tidak |
|:-------------------------------------|---------------:|---------------:|---------------------:|---------------------:|---------------:|---------------:|----------------:|----------------:|
| XGBoost                              |           1.05 |           0.66 |                 5.67 |                 4.06 |           9.93 |          21.52 |            2.71 |            0.14 |
| Regresi linier                       |           1.17 |           0.71 |                 5.85 |                 4.22 |           8.74 |          21.34 |            2.72 |            0.14 |
| Regresi linier (tanpa fitur spasial) |           1.15 |           0.71 |                 5.83 |                 4.22 |           9.64 |          21.67 |            2.73 |            0.15 |
| NLinear                              |           1.21 |           0.73 |                 6.19 |                 4.55 |           8.94 |          21.01 |            2.76 |            0.14 |
| GRU + bobot nilai terakhir           |           1.06 |           0.76 |                 5.56 |                 4.43 |           9.52 |          21.65 |            2.70 |            0.15 |
| TCN                                  |           1.08 |           0.75 |                 5.77 |                 4.35 |           9.06 |          21.38 |            2.69 |            0.14 |
| DLinear                              |           1.19 |           0.74 |                 6.29 |                 4.52 |          12.02 |          22.03 |            2.84 |            0.15 |
| GRU (tanpa fitur spasial)            |           1.08 |           0.75 |                 5.64 |                 4.42 |           9.41 |          21.79 |            2.70 |            0.14 |
| GRU                                  |           1.05 |           0.76 |                 5.39 |                 4.46 |           9.04 |          21.62 |            2.69 |            0.15 |
| GNN arah angin                       |           1.09 |           0.77 |                 5.82 |                 4.48 |           8.94 |          21.40 |            2.71 |            0.14 |
| CNN-GRU                              |           1.05 |           0.76 |                 5.59 |                 4.46 |           9.53 |          21.71 |            2.71 |            0.14 |
| Transformer                          |           1.03 |           0.78 |                 5.35 |                 4.51 |           8.37 |          21.27 |            2.75 |            0.15 |
| GNN arah angin (tanpa fitur spasial) |           1.08 |           0.77 |                 5.89 |                 4.46 |          10.40 |          22.00 |            2.74 |            0.13 |
| CNN-LSTM                             |           1.00 |           0.79 |                 5.42 |                 4.51 |           8.65 |          21.50 |            2.67 |            0.15 |
| LSTM (tanpa fitur spasial)           |           1.06 |           0.79 |                 5.76 |                 4.55 |           9.94 |          22.18 |            2.75 |            0.14 |
| LSTM                                 |           1.05 |           0.79 |                 5.64 |                 4.59 |           9.68 |          21.87 |            2.72 |            0.14 |
| LSTM seq2seq                         |           1.02 |           0.82 |                 5.63 |                 4.78 |           9.47 |          21.98 |            2.72 |            0.14 |
| Nilai 24 jam lalu                    |           1.34 |           0.78 |                 6.93 |                 4.94 |           8.16 |          24.43 |            2.87 |            0.24 |
| Klimatologi                          |           1.05 |           0.98 |                 7.14 |                 5.45 |          13.01 |          24.47 |            2.79 |            0.15 |
| Nilai terakhir (persistence)         |           2.13 |           2.97 |                 9.02 |                12.62 |           8.99 |          22.67 |            3.00 |            0.28 |

## 7. Deteksi hujan ≥ 1 mm/jam per musim

### CSI

| model                                |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |   Setahun |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|----------:|
| CNN-GRU                              |             0.109 |                 0.070 |               0.017 |                 0.096 |     0.091 |
| CNN-LSTM                             |             0.150 |                 0.096 |               0.015 |                 0.131 |     0.126 |
| DLinear                              |             0.066 |                 0.056 |               0.017 |                 0.043 |     0.056 |
| GNN arah angin                       |             0.108 |                 0.078 |               0.019 |                 0.102 |     0.094 |
| GNN arah angin (tanpa fitur spasial) |             0.097 |                 0.068 |               0.015 |                 0.093 |     0.084 |
| GRU                                  |             0.120 |                 0.072 |               0.020 |                 0.111 |     0.101 |
| GRU (tanpa fitur spasial)            |             0.116 |                 0.068 |               0.020 |                 0.100 |     0.096 |
| GRU + bobot nilai terakhir           |             0.108 |                 0.066 |               0.016 |                 0.091 |     0.089 |
| LSTM                                 |             0.094 |                 0.055 |               0.010 |                 0.082 |     0.077 |
| LSTM (tanpa fitur spasial)           |             0.063 |                 0.030 |               0.006 |                 0.050 |     0.049 |
| LSTM seq2seq                         |             0.116 |                 0.072 |               0.010 |                 0.096 |     0.095 |
| NLinear                              |             0.121 |                 0.094 |               0.023 |                 0.071 |     0.099 |
| Nilai 24 jam lalu                    |             0.160 |                 0.145 |               0.053 |                 0.132 |     0.144 |
| Regresi linier                       |             0.105 |                 0.079 |               0.017 |                 0.072 |     0.087 |
| Regresi linier (tanpa fitur spasial) |             0.089 |                 0.070 |               0.017 |                 0.063 |     0.075 |
| TCN                                  |             0.135 |                 0.089 |               0.025 |                 0.119 |     0.114 |
| Transformer                          |             0.051 |                 0.032 |               0.009 |                 0.039 |     0.041 |
| XGBoost                              |             0.116 |                 0.076 |               0.028 |                 0.085 |     0.095 |

### POD

| model                                |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |   Setahun |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|----------:|
| CNN-GRU                              |             0.123 |                 0.075 |               0.018 |                 0.107 |     0.101 |
| CNN-LSTM                             |             0.189 |                 0.107 |               0.016 |                 0.157 |     0.151 |
| DLinear                              |             0.072 |                 0.061 |               0.017 |                 0.046 |     0.061 |
| GNN arah angin                       |             0.122 |                 0.085 |               0.019 |                 0.116 |     0.105 |
| GNN arah angin (tanpa fitur spasial) |             0.107 |                 0.072 |               0.015 |                 0.104 |     0.092 |
| GRU                                  |             0.139 |                 0.077 |               0.020 |                 0.128 |     0.113 |
| GRU (tanpa fitur spasial)            |             0.133 |                 0.073 |               0.021 |                 0.113 |     0.106 |
| GRU + bobot nilai terakhir           |             0.123 |                 0.071 |               0.016 |                 0.101 |     0.098 |
| LSTM                                 |             0.105 |                 0.057 |               0.010 |                 0.090 |     0.084 |
| LSTM (tanpa fitur spasial)           |             0.066 |                 0.031 |               0.006 |                 0.053 |     0.051 |
| LSTM seq2seq                         |             0.135 |                 0.077 |               0.010 |                 0.108 |     0.107 |
| NLinear                              |             0.157 |                 0.115 |               0.025 |                 0.082 |     0.123 |
| Nilai 24 jam lalu                    |             0.277 |                 0.256 |               0.102 |                 0.231 |     0.252 |
| Regresi linier                       |             0.119 |                 0.085 |               0.018 |                 0.078 |     0.096 |
| Regresi linier (tanpa fitur spasial) |             0.098 |                 0.075 |               0.018 |                 0.067 |     0.081 |
| TCN                                  |             0.160 |                 0.097 |               0.026 |                 0.138 |     0.131 |
| Transformer                          |             0.053 |                 0.032 |               0.009 |                 0.040 |     0.042 |
| XGBoost                              |             0.132 |                 0.081 |               0.029 |                 0.093 |     0.105 |

### FAR

| model                                |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |   Setahun |
|:-------------------------------------|------------------:|----------------------:|--------------------:|----------------------:|----------:|
| CNN-GRU                              |             0.521 |                 0.470 |               0.529 |                 0.526 |     0.513 |
| CNN-LSTM                             |             0.575 |                 0.531 |               0.663 |                 0.565 |     0.565 |
| DLinear                              |             0.544 |                 0.570 |               0.735 |                 0.596 |     0.565 |
| GNN arah angin                       |             0.524 |                 0.493 |               0.507 |                 0.530 |     0.519 |
| GNN arah angin (tanpa fitur spasial) |             0.514 |                 0.467 |               0.528 |                 0.531 |     0.509 |
| GRU                                  |             0.528 |                 0.466 |               0.528 |                 0.542 |     0.521 |
| GRU (tanpa fitur spasial)            |             0.519 |                 0.465 |               0.526 |                 0.532 |     0.513 |
| GRU + bobot nilai terakhir           |             0.532 |                 0.470 |               0.611 |                 0.528 |     0.521 |
| LSTM                                 |             0.510 |                 0.442 |               0.497 |                 0.514 |     0.499 |
| LSTM (tanpa fitur spasial)           |             0.474 |                 0.385 |               0.426 |                 0.492 |     0.465 |
| LSTM seq2seq                         |             0.550 |                 0.486 |               0.510 |                 0.537 |     0.536 |
| NLinear                              |             0.653 |                 0.663 |               0.805 |                 0.662 |     0.660 |
| Nilai 24 jam lalu                    |             0.724 |                 0.749 |               0.899 |                 0.764 |     0.749 |
| Regresi linier                       |             0.520 |                 0.482 |               0.581 |                 0.515 |     0.511 |
| Regresi linier (tanpa fitur spasial) |             0.510 |                 0.485 |               0.610 |                 0.514 |     0.506 |
| TCN                                  |             0.531 |                 0.483 |               0.551 |                 0.545 |     0.526 |
| Transformer                          |             0.422 |                 0.373 |               0.431 |                 0.463 |     0.421 |
| XGBoost                              |             0.515 |                 0.478 |               0.557 |                 0.505 |     0.506 |

### Bila ambang prediksi disetel

Ambang dipilih di hari ganjil dan dinilai di hari genap (seed 0).

| model                                |   ambang (mm) |   CSI ambang 1 mm |   CSI disetel |   POD |   FAR |   CSI Hujan (Des–Feb) |   CSI Peralihan (Mar–Mei) |   CSI Kemarau (Jun–Agu) |   CSI Peralihan (Sep–Nov) |
|:-------------------------------------|--------------:|------------------:|--------------:|------:|------:|----------------------:|--------------------------:|------------------------:|--------------------------:|
| XGBoost                              |         0.450 |             0.091 |         0.228 | 0.464 | 0.690 |                 0.245 |                     0.225 |                   0.104 |                     0.219 |
| Regresi linier                       |         0.450 |             0.078 |         0.228 | 0.468 | 0.693 |                 0.249 |                     0.220 |                   0.093 |                     0.214 |
| Regresi linier (tanpa fitur spasial) |         0.450 |             0.074 |         0.229 | 0.475 | 0.694 |                 0.248 |                     0.224 |                   0.095 |                     0.217 |
| NLinear                              |         0.400 |             0.101 |         0.184 | 0.437 | 0.759 |                 0.208 |                     0.177 |                   0.077 |                     0.159 |
| GRU + bobot nilai terakhir           |         0.500 |             0.069 |         0.227 | 0.462 | 0.691 |                 0.246 |                     0.216 |                   0.084 |                     0.219 |
| TCN                                  |         0.450 |             0.105 |         0.228 | 0.461 | 0.689 |                 0.250 |                     0.213 |                   0.102 |                     0.212 |
| DLinear                              |         0.300 |             0.056 |         0.192 | 0.479 | 0.758 |                 0.216 |                     0.186 |                   0.083 |                     0.172 |
| GRU (tanpa fitur spasial)            |         0.500 |             0.100 |         0.230 | 0.451 | 0.680 |                 0.251 |                     0.218 |                   0.089 |                     0.221 |
| GRU                                  |         0.550 |             0.104 |         0.227 | 0.426 | 0.673 |                 0.248 |                     0.213 |                   0.087 |                     0.219 |
| GNN arah angin                       |         0.500 |             0.120 |         0.227 | 0.472 | 0.695 |                 0.246 |                     0.217 |                   0.100 |                     0.217 |
| CNN-GRU                              |         0.500 |             0.107 |         0.231 | 0.468 | 0.687 |                 0.251 |                     0.220 |                   0.094 |                     0.221 |
| Transformer                          |         0.450 |             0.043 |         0.229 | 0.498 | 0.702 |                 0.248 |                     0.216 |                   0.093 |                     0.219 |
| GNN arah angin (tanpa fitur spasial) |         0.500 |             0.104 |         0.229 | 0.454 | 0.684 |                 0.247 |                     0.222 |                   0.083 |                     0.219 |
| CNN-LSTM                             |         0.500 |             0.082 |         0.228 | 0.439 | 0.678 |                 0.248 |                     0.219 |                   0.072 |                     0.217 |
| LSTM (tanpa fitur spasial)           |         0.450 |             0.055 |         0.229 | 0.480 | 0.696 |                 0.249 |                     0.218 |                   0.077 |                     0.217 |
| LSTM                                 |         0.500 |             0.082 |         0.226 | 0.473 | 0.698 |                 0.245 |                     0.216 |                   0.083 |                     0.215 |
| LSTM seq2seq                         |         0.450 |             0.089 |         0.226 | 0.464 | 0.694 |                 0.245 |                     0.217 |                   0.094 |                     0.214 |
| Nilai 24 jam lalu                    |         0.200 |             0.147 |         0.167 | 0.445 | 0.788 |                 0.197 |                     0.164 |                   0.066 |                     0.145 |

## 8. MAE regresi linier S4 menurut jam sasaran (WIB)

|            |    00 |    03 |    06 |    09 |    12 |    15 |    18 |    21 |
|:-----------|------:|------:|------:|------:|------:|------:|------:|------:|
| Suhu       |  0.60 |  0.59 |  0.64 |  0.70 |  0.97 |  1.10 |  0.71 |  0.63 |
| Kelembapan |  3.82 |  3.62 |  3.68 |  4.06 |  5.20 |  5.82 |  4.45 |  4.09 |
| Awan       | 19.43 | 21.11 | 23.25 | 25.23 | 21.87 | 17.08 | 17.77 | 17.21 |
| Hujan      |  0.20 |  0.16 |  0.12 |  0.14 |  0.62 |  0.79 |  0.31 |  0.25 |

## 9. SARIMA (4 lokasi, waktu terbit tiap 21 jam)

1668 prakiraan; semua model dinilai pada baris yang sama.

|                                      |   Suhu |   Kelembapan |   Awan |   Hujan |   rata-rata vs naif (%) |
|:-------------------------------------|-------:|-------------:|-------:|--------:|------------------------:|
| XGBoost                              |   0.58 |         3.39 |  17.21 |    0.33 |                  -14.45 |
| SARIMA                               |   0.59 |         3.60 |  17.87 |    0.34 |                  -10.07 |
| Regresi linier                       |   0.64 |         3.69 |  17.38 |    0.34 |                   -8.92 |
| Regresi linier (tanpa fitur spasial) |   0.63 |         3.66 |  17.91 |    0.34 |                   -8.64 |
| NLinear                              |   0.64 |         3.84 |  17.05 |    0.35 |                   -8.47 |
| GRU + bobot nilai terakhir           |   0.67 |         3.68 |  17.65 |    0.34 |                   -7.95 |
| DLinear                              |   0.65 |         3.83 |  17.96 |    0.35 |                   -7.19 |
| TCN                                  |   0.68 |         3.78 |  17.36 |    0.34 |                   -7.15 |
| GNN arah angin                       |   0.69 |         3.83 |  17.42 |    0.34 |                   -6.17 |
| GRU                                  |   0.67 |         3.80 |  17.68 |    0.35 |                   -6.14 |
| GRU (tanpa fitur spasial)            |   0.67 |         3.82 |  17.74 |    0.35 |                   -6.11 |
| GNN arah angin (tanpa fitur spasial) |   0.68 |         3.79 |  18.21 |    0.33 |                   -5.87 |
| Transformer                          |   0.69 |         3.82 |  17.57 |    0.35 |                   -5.35 |
| CNN-GRU                              |   0.68 |         3.86 |  17.83 |    0.35 |                   -5.07 |
| CNN-LSTM                             |   0.72 |         3.96 |  18.04 |    0.34 |                   -2.90 |
| LSTM (tanpa fitur spasial)           |   0.71 |         3.99 |  18.72 |    0.35 |                   -1.54 |
| LSTM                                 |   0.73 |         4.02 |  18.58 |    0.35 |                   -0.70 |
| LSTM seq2seq                         |   0.78 |         4.15 |  18.92 |    0.35 |                    2.35 |
| Nilai 24 jam lalu                    |   0.77 |         4.80 |  21.71 |    0.46 |                   20.17 |
| Klimatologi                          |   0.94 |         5.12 |  22.18 |    0.37 |                   21.71 |
| Nilai terakhir (persistence)         |   2.14 |         8.96 |  18.12 |    0.48 |                   75.80 |

## 10. Kurva belajar: galat vs naif menurut bagian data latih

|                |   25% |   50% |   100% |
|:---------------|------:|------:|-------:|
| GRU            |  +3.3 |  -2.7 |   -6.8 |
| Regresi linier |  -9.4 | -10.5 |  -10.6 |
| TCN            |  -0.5 |  -0.8 |   -8.9 |
| XGBoost        | -11.3 | -13.5 |  -15.1 |

## 11. Strategi pelatihan ulang (GRU S4, mingguan sepanjang 2024)

Perubahan galat ternormalisasi terhadap R0 (model tidak pernah dilatih ulang), persen; negatif berarti lebih baik. Biaya = juta sampel yang dilatih selama setahun.

| strategi     |   perubahan |   Suhu |   Kelembapan |   Awan |   Hujan |   minggu_lebih_baik | signifikan   |   pembaruan |   biaya | lolos   |   seed |
|:-------------|------------:|-------:|-------------:|-------:|--------:|--------------------:|:-------------|------------:|--------:|:--------|-------:|
| R2R-1        |       -3.58 |  -5.66 |        -3.81 |  -2.31 |   -2.35 |               96.23 | True         |       53.00 |    1.38 | True    |      2 |
| R2R-2        |       -3.03 |  -4.54 |        -2.88 |  -2.26 |   -2.01 |               92.45 | True         |       26.00 |    0.68 | True    |      2 |
| R1-4-jendela |       -2.85 |  -2.17 |        -1.78 |  -2.95 |   -3.01 |               79.25 | True         |       13.00 |    1.95 | False   |      2 |
| ONLINE       |       -2.84 |  -2.88 |        -0.82 |  -1.39 |   -4.19 |               75.47 | True         |      365.00 |    0.35 | True    |      2 |
| R4-1         |       -2.55 |  -3.07 |        -2.12 |  -1.66 |   -2.42 |               94.34 | True         |       11.50 |    1.35 | False   |      2 |
| R2R-4        |       -2.40 |  -3.53 |        -2.19 |  -2.02 |   -1.52 |               88.68 | True         |       13.00 |    0.34 | True    |      2 |
| R4-4         |       -1.99 |  -2.38 |        -1.72 |  -1.74 |   -1.32 |               90.57 | True         |        7.00 |    0.34 | True    |      2 |
| EWC-4        |       -1.97 |  -2.65 |        -0.94 |  -0.97 |   -2.28 |               75.47 | True         |       13.00 |    0.34 | True    |      2 |
| EWC-1        |       -1.91 |  -3.06 |        -0.85 |  -0.72 |   -2.25 |               73.58 | True         |       53.00 |    1.38 | False   |      2 |
| R2R-8        |       -1.87 |  -2.40 |        -1.41 |  -1.85 |   -1.27 |               84.91 | True         |        6.00 |    0.16 | True    |      2 |
| ENS          |       -1.82 |  -2.96 |        -1.16 |  -0.12 |   -2.59 |               94.34 | True         |      365.00 |    0.35 | False   |      2 |
| COST         |       -1.63 |  -2.26 |        -1.46 |  -1.52 |   -0.92 |               71.70 | True         |        8.00 |    0.21 | False   |      2 |
| DRIFT        |       -1.56 |  -2.13 |        -1.21 |  -1.51 |   -0.91 |               71.70 | True         |        8.00 |    0.21 | False   |      2 |
| R2-4         |       -1.21 |  -1.72 |        -0.30 |  -0.41 |   -1.52 |               62.26 | False        |       13.00 |    0.34 | False   |      2 |
| R1-1         |       -0.55 |  -0.24 |        -0.12 |  -0.80 |   -0.68 |               64.15 | True         |       53.00 |    7.95 | False   |      2 |
| R1-4         |       -0.39 |   0.31 |         0.14 |  -0.76 |   -0.64 |               52.83 | False        |       13.00 |    1.95 | False   |      2 |
| KONTROL-1    |       -0.25 |  -1.12 |        -1.01 |   0.23 |    0.44 |               45.28 | False        |       53.00 |    1.38 | False   |      2 |
| R2-1         |       -0.22 |  -0.89 |         0.69 |   0.92 |   -1.60 |               60.38 | False        |       53.00 |    1.38 | False   |      2 |
| KONTROL-4    |       -0.02 |  -0.22 |        -0.24 |   0.18 |    0.13 |               41.51 | False        |       13.00 |    0.34 | False   |      2 |
| R0           |        0.00 |   0.00 |         0.00 |   0.00 |    0.00 |                0.00 | False        |        0.00 |    0.00 | False   |      2 |
| R3           |        0.16 |   0.26 |         1.34 |   1.72 |   -1.71 |               45.28 | False        |       11.50 |    0.30 | False   |      2 |

### Per musim

| strategi     |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |
|:-------------|------------------:|----------------------:|--------------------:|----------------------:|
| R2R-1        |             -3.33 |                 -2.95 |               -3.31 |                 -4.71 |
| R2R-2        |             -2.48 |                 -2.41 |               -2.70 |                 -4.47 |
| R1-4-jendela |             -1.21 |                 -2.28 |               -2.46 |                 -5.38 |
| ONLINE       |             -3.23 |                 -2.89 |               -0.80 |                 -4.43 |
| R4-1         |             -3.04 |                 -2.20 |               -1.71 |                 -3.26 |
| R2R-4        |             -2.24 |                 -1.97 |               -1.90 |                 -3.48 |
| R4-4         |             -2.01 |                 -1.94 |               -1.46 |                 -2.56 |
| EWC-4        |             -2.46 |                 -1.71 |               -0.30 |                 -3.42 |
| EWC-1        |             -2.27 |                 -1.45 |               -0.57 |                 -3.32 |
| R2R-8        |             -1.25 |                 -1.94 |               -1.64 |                 -2.63 |
| ENS          |             -1.40 |                 -1.38 |               -1.15 |                 -3.30 |
| COST         |             -0.47 |                 -1.51 |               -1.50 |                 -2.98 |
| DRIFT        |             -0.50 |                 -1.47 |               -1.04 |                 -3.18 |
| R2-4         |             -1.76 |                 -0.23 |               +0.72 |                 -3.52 |
| R1-1         |             -0.52 |                 -0.18 |               -0.38 |                 -1.10 |
| R1-4         |             -0.47 |                 +0.50 |               -0.28 |                 -1.26 |
| KONTROL-1    |             +0.28 |                 +0.28 |               -0.82 |                 -0.70 |
| R2-1         |             -0.86 |                 -0.13 |               +1.31 |                 -1.20 |
| KONTROL-4    |             +0.20 |                 +0.29 |               -0.40 |                 -0.14 |
| R0           |             +0.00 |                 +0.00 |               +0.00 |                 +0.00 |
| R3           |             +1.36 |                 -0.24 |               +1.28 |                 -1.72 |

## 12. XGBoost dilatih ulang tiap triwulan (galat vs naif, %)

|         |   Setahun |   Hujan (Des–Feb) |   Peralihan (Mar–Mei) |   Kemarau (Jun–Agu) |   Peralihan (Sep–Nov) |   p vs statis |
|:--------|----------:|------------------:|----------------------:|--------------------:|----------------------:|--------------:|
| statis  |   -14.457 |           -11.868 |               -11.681 |             -15.807 |               -15.319 |       nan     |
| semua   |   -15.472 |           -12.672 |               -13.128 |             -16.417 |               -16.542 |         0.000 |
| jendela |   -13.285 |           -10.881 |               -10.519 |             -13.894 |               -14.602 |         0.000 |
