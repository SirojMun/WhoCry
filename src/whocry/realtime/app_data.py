"""Data siap pakai untuk aplikasi web: satu berkas kecil per wilayah, data peta, dan angin.

Semua yang dibaca pengguna (peluang hujan, kalimat ringkasan, waktu terbaik) dihitung di sini, sehingga
web dan bot Telegram selalu sama dan HP tidak perlu menghitung. Waktu disimpan dalam UTC; aplikasi
menampilkannya sebagai WIB.
"""

import json

import numpy as np
import pandas as pd

from whocry import settings
from whocry.features.build import TARGET_NAMES

WIB = pd.Timedelta(hours=7)
HOUR = pd.Timedelta(hours=1)
CALIBRATION = settings.ROOT / "config" / "peluang_hujan.json"

WINDOW_H = 6                      # hujan disajikan per 6 jam; tebakan per jam terlalu sering keliru
RAIN_EVENT_MM = 1.0               # "hujan" menurut data ECMWF = minimal 1 mm dalam satu jendela
LIKELY, POSSIBLE = 60, 35         # peluang (%): "kemungkinan besar" dan "bisa jadi" hujan
HOT, VERY_HOT, COLD = 38, 41, 18  # °C terasa. Hari biasa di Semarang sudah 37, jadi "gerah" mulai 38
DAMP = 85                         # kelembapan (%) yang membuat jemuran sulit kering

# kegiatan: (rentang jam WIB yang wajar, lama dalam jam)
ACTIVITIES = {"jemur": ([(7, 16)], 3), "olahraga": ([(5, 9), (16, 19)], 2), "motor": ([(5, 21)], 2)}
DIRECTIONS = ["utara", "timur laut", "timur", "tenggara", "selatan", "barat daya", "barat", "barat laut"]


def blend(pred, ecmwf):
    """Rata-rata prediksi model dan prakiraan ECMWF untuk jam yang sama; lebih tepat daripada masing-masing (reports/uji_lanjutan.md).

    ecmwf: tabel adm2, time, dan variabel sasaran. Semua jam sasaran harus ada.
    """
    keys = pd.MultiIndex.from_frame(pred[["adm2", "valid_time"]])
    other = ecmwf.set_index(["adm2", "time"])[TARGET_NAMES].reindex(keys).to_numpy(dtype="float64")
    if not np.isfinite(other).all():
        raise ValueError("prakiraan ECMWF tidak lengkap")
    out = pred.assign(model=pred["model"] + "+ecmwf")
    out[TARGET_NAMES] = (pred[TARGET_NAMES].to_numpy(dtype="float64") + other) / 2
    return out


# ---------- Turunan cuaca ----------

def feels_like(t, rh):
    """Suhu yang terasa (°C): indeks panas National Weather Service (Rothfusz 1990)."""
    t, rh = np.asarray(t, dtype="float64"), np.asarray(rh, dtype="float64")
    f = t * 9 / 5 + 32
    simple = (0.5 * (f + 61 + (f - 68) * 1.2 + rh * 0.094) + f) / 2
    full = (-42.379 + 2.04901523 * f + 10.14333127 * rh - 0.22475541 * f * rh - 0.00683783 * f ** 2
            - 0.05481717 * rh ** 2 + 0.00122874 * f ** 2 * rh + 0.00085282 * f * rh ** 2
            - 0.00000199 * f ** 2 * rh ** 2)
    full += np.where((rh > 85) & (f >= 80) & (f <= 87), (rh - 85) / 10 * (87 - f) / 5, 0)
    full -= np.where((rh < 13) & (f >= 80) & (f <= 112),
                     (13 - rh) / 4 * np.sqrt(np.clip((17 - np.abs(f - 95)) / 17, 0, None)), 0)
    return (np.where(simple >= 80, full, simple) - 32) * 5 / 9


def drying_power(t, rh):
    """Defisit tekanan uap (kPa): makin besar, makin cepat jemuran kering."""
    return 0.6108 * np.exp(17.27 * t / (t + 237.3)) * (1 - rh / 100)


def window_totals(mm):
    """Hujan per jam [..., 24] -> jumlah per jendela 6 jam [..., 4]."""
    return mm.reshape(*mm.shape[:-1], mm.shape[-1] // WINDOW_H, WINDOW_H).sum(axis=-1)


def rain_chance(mm, calib):
    """Prediksi hujan per jam [..., 24] -> peluang hujan (%) tiap jendela [..., 4], kelipatan 5 antara 5 dan 95."""
    total = window_totals(np.asarray(mm, dtype="float64"))
    p = np.stack([np.interp(total[..., w], calib["mm"], calib["peluang"][w]) for w in range(total.shape[-1])], axis=-1)
    return np.clip(5 * np.rint(20 * p), 5, 95).astype(int)


# ---------- Kalimat dan saran (waktu masukan sudah WIB) ----------

def _day(ts):
    """Penanda tanggal, mis. {2026-12-25}. Aplikasi dan bot menggantinya dengan "hari ini", "besok", atau "kemarin"
    menurut tanggal saat dibaca, supaya data yang terbit sebelum tengah malam tidak salah hari."""
    return f"{{{ts:%Y-%m-%d}}}"


def _clock(ts):
    """Jam akhir sebuah rentang; tengah malam ditulis 24.00, bukan 00.00."""
    return "24.00" if ts.hour == 0 else f"{ts:%H.%M}"


def _spans(mask, start):
    """Jendela berurutan yang bernilai benar digabung menjadi tulisan rentang waktu."""
    out, i = [], 0
    while i < len(mask):
        if not mask[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(mask) and mask[j + 1]:
            j += 1
        a, b = start + i * WINDOW_H * HOUR, start + (j + 1) * WINDOW_H * HOUR
        out.append(f"{_day(a)} antara pukul {a:%H.%M} dan {_clock(b)}")
        i = j + 1
    return out


def summary(start, chance, feels):
    """Satu atau dua kalimat: hujan dulu, lalu panas atau dingin bila di luar kebiasaan.

    Peluangnya berarti "turun hujan di suatu saat dalam jendela itu", jadi kalimatnya tidak boleh berbunyi
    seolah-olah hujan terus-menerus. Masukannya boleh kurang dari 24 jam, untuk data yang sudah berumur.
    """
    chance, end = np.asarray(chance), start + len(feels) * HOUR
    level = LIKELY if chance.max() >= LIKELY else POSSIBLE
    mask = chance >= level
    if not mask.any():
        text = f"Kemungkinan kecil hujan sampai {_day(end - HOUR)} pukul {_clock(end)}."
    elif mask.all():
        text = ("Kemungkinan besar hujan beberapa kali" if level == LIKELY else "Bisa jadi hujan sewaktu-waktu") + f" dalam {len(feels)} jam ke depan."
    else:
        text = f"{'Kemungkinan besar' if level == LIKELY else 'Bisa jadi'} hujan {', lalu '.join(_spans(mask, start))}."
    hot, cold = int(np.argmax(feels)), int(np.argmin(feels))
    if feels[hot] >= HOT:
        word, k = "Sangat gerah" if feels[hot] >= VERY_HOT else "Gerah", hot
    elif feels[cold] < COLD:
        word, k = "Dingin", cold
    else:
        return text
    at = start + (k + 1) * HOUR
    return f"{text} {word} {_day(at)} sekitar pukul {at:%H.%M}, terasa {feels[k]:.0f}°."


def best_times(start, chance, t, rh, feels):
    """Waktu terbaik dalam 24 jam untuk tiap kegiatan; bila tidak ada yang layak, yang peluang hujannya terkecil."""
    out = []
    for name, (hours, length) in ACTIVITIES.items():
        cands = []
        for i in range(len(t) - length + 1):
            a, b = start + i * HOUR, start + (i + length) * HOUR
            end = b.hour + 24 * (b.date() > a.date())
            if not any(lo <= a.hour and end <= hi for lo, hi in hours):
                continue
            s = slice(i, i + length)
            rain = int(max(chance[k // WINDOW_H] for k in range(i, i + length)))
            damp, heat = float(np.mean(rh[s])), float(np.mean(feels[s]))
            ok = rain < POSSIBLE and not (name == "jemur" and damp >= DAMP) and not (name == "olahraga" and heat >= HOT)
            score = {"jemur": -float(np.mean(drying_power(t[s], rh[s]))), "olahraga": heat, "motor": rain}[name]
            cands.append((not ok, 0 if ok else rain, score, i, rain, damp, heat))
        if not cands:
            continue
        bad, _, _, i, rain, damp, heat = min(cands)
        why = f"peluang hujan {rain}%" + {"jemur": f", kelembapan {damp:.0f}%", "olahraga": f", terasa {heat:.0f}°",
                                          "motor": ""}[name]
        out.append(dict(id=name, mulai=start + i * HOUR, selesai=start + (i + length) * HOUR, baik=not bad, alasan=why))
    return out


# ---------- Penyusun berkas ----------

def _iso(ts):
    return f"{pd.Timestamp(ts):%Y-%m-%dT%H:%MZ}"


def _num(x, digits=0):
    x = float(x)
    return None if not np.isfinite(x) else (round(x, digits) if digits else int(round(x)))


def _series(a):
    """[24, 4] satuan asli -> suhu, kelembapan, dan awan yang sudah dibulatkan."""
    return dict(t=[_num(v, 1) for v in a[:, 0]], rh=[_num(v) for v in a[:, 1]], cc=[_num(v) for v in a[:, 2]])


def _bmkg(slots, issued):
    """Prakiraan BMKG untuk 24 jam setelah prediksi terbit; None bila snapshot-nya sudah usang."""
    s = slots[(slots["utc_datetime"] > issued) & (slots["utc_datetime"] <= issued + 24 * HOUR)].sort_values("utc_datetime")
    if s.empty:
        return None
    lead = ((s["utc_datetime"] - issued) / HOUR).round().astype(int)
    rain = [""] * (24 // WINDOW_H)
    for h, desc in zip(lead, s["weather_desc"].fillna("")):
        w = (h - 1) // WINDOW_H
        if "Hujan" in desc or "Petir" in desc:
            rain[w] = max(rain[w], desc, key=lambda d: ("Petir" in d, "Lebat" in d, "Sedang" in d, bool(d)))
    return dict(diambil=_iso(s["fetched_at"].max()), hujan=rain,
                slot=[[int(h), _num(r.t), _num(r.hu), _num(r.tcc), r.weather_desc] for h, r in zip(lead, s.itertuples())])


def build(pred, hourly, locations, calib, bmkg=None, wind=None):
    """Semua berkas aplikasi sebagai {nama berkas: isi}, dari satu kali prediksi."""
    issued = pd.Timestamp(pred["issued_at"].iloc[0])
    local, codes = issued + WIB, locations["adm2"].tolist()
    keys = pd.MultiIndex.from_product([codes, range(1, settings.HORIZON_HOURS + 1)])
    P = (pred.set_index(["adm2", "horizon"])[TARGET_NAMES].loc[keys].to_numpy(dtype="float64")
         .reshape(len(codes), settings.HORIZON_HOURS, len(TARGET_NAMES)))        # [lokasi, jam, target]
    chance = rain_chance(P[..., 3], calib)
    feels = feels_like(P[..., 0], P[..., 1])
    past_times = pd.date_range(end=issued, periods=24, freq="h")
    by_loc = {a: g.set_index("time") for a, g in hourly.groupby("adm2", observed=True)}

    files, grid = {}, {k: [] for k in ("t", "rh", "cc")}
    for j, code in enumerate(codes):
        past = by_loc[code].reindex(past_times)
        now, y = past.iloc[-1], past[TARGET_NAMES].to_numpy(dtype="float64")
        for k, c in zip(grid, TARGET_NAMES):
            grid[k].append([_num(v) for v in (now[c], *P[j, :, TARGET_NAMES.index(c)])])
        times = best_times(local, chance[j], P[j, :, 0], P[j, :, 1], feels[j])
        files[f"wilayah/{code}.json"] = dict(
            versi=1, kode=code, terbit=_iso(issued), model=pred["model"].iloc[0],
            kini=dict(t=_num(now["temperature_2m"], 1), rh=_num(now["relative_humidity_2m"]), cc=_num(now["cloud_cover"]),
                      p=_num(now["precipitation"], 1), terasa=_num(feels_like(now["temperature_2m"], now["relative_humidity_2m"])),
                      angin=_num(now["wind_speed_10m"]), dari=DIRECTIONS[int(round(now["wind_direction_10m"] / 45)) % 8]
                      if np.isfinite(now["wind_direction_10m"]) else None),
            # satu kalimat per jendela yang sudah lewat, supaya data yang berumur tidak membicarakan jam yang sudah lewat
            ringkasan=[summary(local + h * HOUR, chance[j, h // WINDOW_H:], feels[j, h:]) for h in range(0, 24, WINDOW_H)],
            hujan=chance[j].tolist(),
            terasa=[_num(v) for v in feels[j]],
            enaknya=[{**x, "mulai": _iso(x["mulai"] - WIB), "selesai": _iso(x["selesai"] - WIB)} for x in times],
            # p hanya untuk keadaan langit pada jam berjalan; tebakan hujan per jam ke depannya terlalu sering keliru
            seri=dict(model={**_series(P[j]), "p": [_num(v, 1) for v in P[j, :, 3]]}, kemarin=_series(y)),
            hujan_kemarin=[bool(v >= RAIN_EVENT_MM) for v in window_totals(np.nan_to_num(y[:, 3]))],
            bmkg=None if bmkg is None else _bmkg(bmkg[bmkg["adm2"] == code], issued))
    files["peta.json"] = dict(versi=1, terbit=_iso(issued), kode=codes, **grid, hujan=chance.tolist())
    if wind:
        frames = range(0, len(wind["times"]), 3)
        files["angin.json"] = dict(versi=1, mulai=_iso(wind["times"][0]), langkah=3, lats=wind["lats"], lons=wind["lons"],
                                   **{c: [[[_num(x) for x in row] for row in wind[c][i]] for i in frames] for c in ("u", "v")})
    return files


def write(out, files):
    for name, obj in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def load_calibration(path=CALIBRATION):
    return json.loads(path.read_text(encoding="utf-8"))


def read_bmkg(source):
    """Snapshot BMKG terbaru dari berkas atau URL; None bila gagal, supaya prediksi tetap terbit."""
    if not source:
        return None
    try:
        return pd.read_csv(source, dtype={"adm2": str}, parse_dates=["fetched_at", "utc_datetime"])
    except Exception as e:   # jaringan, berkas belum ada, atau format berubah
        print(f"prakiraan BMKG dilewati: {e}")
        return None
