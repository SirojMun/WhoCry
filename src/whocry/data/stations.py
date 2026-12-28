"""Pengamatan stasiun cuaca, dipakai untuk memvalidasi data dan prediksi terhadap pengukuran nyata.

Dua sumber terbuka:
- NOAA Integrated Surface Database (ISD): laporan SYNOP/METAR, arsip sampai Agustus 2025.
- Iowa Environmental Mesonet (IEM): METAR bandara, tersedia sampai hari ini.
"""

import io

import numpy as np
import pandas as pd

ISD_URL = "https://noaa-global-hourly-pds.s3.amazonaws.com/{year}/{isd}.csv"
IEM_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"

# adm2 = kabupaten/kota WhoCry tempat stasiun berada.
STATIONS = pd.DataFrame([
    dict(nama="Tegal", adm2="33.76", lat=-6.850, lon=109.150, isd="96797099999", icao=None),
    dict(nama="Cilacap", adm2="33.01", lat=-7.733, lon=109.017, isd="96805099999", icao=None),
    dict(nama="Semarang (kota)", adm2="33.74", lat=-6.967, lon=110.417, isd="96837099999", icao=None),
    dict(nama="Semarang (Ahmad Yani)", adm2="33.74", lat=-6.983, lon=110.383, isd="96839099999", icao="WAHS"),
    dict(nama="Yogyakarta (YIA)", adm2="34.01", lat=-7.904, lon=110.060, isd=None, icao="WAHI"),
])

OBS_COLUMNS = ["temperature_2m", "relative_humidity_2m", "cloud_cover", "rain_24h"]
BAD_QUALITY = {"2", "3", "6", "7"}   # kode mutu ISD: meragukan atau salah
MAX_RAIN_MM = 400                    # sandi 990 = "sangat sedikit", 999,9 = kosong; keduanya bukan curah hujan


def relative_humidity(t, td):
    """Kelembapan relatif (%) dari suhu dan titik embun (°C), rumus Magnus."""
    def es(x):
        return np.exp(17.625 * x / (243.04 + x))
    return (100 * es(td) / es(t)).clip(upper=100)


def _scaled(col, missing, scale=10.0):
    """Kolom ISD 'nilai,mutu' -> angka; nilai kosong dan bermutu buruk menjadi NaN."""
    part = col.astype("string").str.split(",", expand=True)
    value = pd.to_numeric(part[0], errors="coerce").astype("float64")
    return value.where((value.abs() < missing) & ~part[1].isin(BAD_QUALITY)) / scale


def _rain_24h(df):
    """Curah hujan 24 jam (mm). Grup AA1–AA4 berisi 'periode_jam,mm×10,kondisi,mutu'."""
    out = pd.Series(np.nan, index=df.index)
    for c in [c for c in ("AA1", "AA2", "AA3", "AA4") if c in df]:
        part = df[c].astype("string").str.split(",", expand=True).reindex(columns=range(4))
        mm = pd.to_numeric(part[1], errors="coerce").astype("float64") / 10
        ok = (part[0] == "24") & (mm <= MAX_RAIN_MM) & ~part[3].isin(BAD_QUALITY)
        out = out.fillna(mm.where(ok.fillna(False).astype(bool)))
    return out


def parse_isd(df):
    """Tabel mentah ISD -> pengamatan tepat pada jam (UTC), satu baris per jam."""
    out = pd.DataFrame({"time": pd.to_datetime(df["DATE"]), "temperature_2m": _scaled(df["TMP"], 9999)})
    out["relative_humidity_2m"] = relative_humidity(out["temperature_2m"], _scaled(df["DEW"], 9999))
    if "GF1" in df:   # tutupan awan total dalam okta (0–8); 9 = langit tidak terlihat
        okta = pd.to_numeric(df["GF1"].astype("string").str.split(",", expand=True)[0], errors="coerce")
        out["cloud_cover"] = okta.astype("float64").where(okta <= 8) * 12.5
    else:
        out["cloud_cover"] = np.nan
    out["rain_24h"] = _rain_24h(df)
    out = out[out["time"].dt.minute == 0]
    return out.groupby("time")[OBS_COLUMNS].first()   # SYNOP dan METAR pada jam sama digabung


def parse_iem(text):
    """CSV IEM -> suhu dan kelembapan pada jam terdekat (selisih maksimum 10 menit)."""
    df = pd.read_csv(io.StringIO(text), parse_dates=["valid"])
    df["time"] = df["valid"].dt.round("h")
    df["gap"] = (df["valid"] - df["time"]).abs()
    df = df[df["gap"] <= pd.Timedelta(minutes=10)].sort_values("gap").drop_duplicates("time")
    df = df.rename(columns={"tmpc": "temperature_2m", "relh": "relative_humidity_2m"})
    return df.set_index("time")[["temperature_2m", "relative_humidity_2m"]].sort_index()


def parse_iem_rain(text):
    """CSV IEM dengan kolom wxcodes -> hujan atau tidak selama jam (t-1, t]; hanya jam dengan sedikitnya dua laporan.

    Hujan = ada kode RA atau DZ di bandara. Awalan VC (di sekitar) dan RE (baru saja) tidak dihitung.
    """
    df = pd.read_csv(io.StringIO(text), parse_dates=["valid"], dtype={"wxcodes": str})
    wet = df["wxcodes"].fillna("").map(lambda s: any(("RA" in c or "DZ" in c) and c[:2] not in ("VC", "RE") for c in s.split()))
    hour = wet.groupby(df["valid"].dt.ceil("h")).agg(["size", "any"])
    return hour.loc[hour["size"] >= 2, "any"].rename("hujan")


def fetch_isd(session, isd, years):
    """Pengamatan ISD satu stasiun; tahun yang tidak tersedia dilewati."""
    frames = []
    for year in years:
        r = session.get(ISD_URL.format(year=year, isd=isd), timeout=120)
        if r.status_code == 404:
            continue
        r.raise_for_status()
        frames.append(parse_isd(pd.read_csv(io.BytesIO(r.content), low_memory=False)))
    return pd.concat(frames).sort_index() if frames else pd.DataFrame(columns=OBS_COLUMNS)


def request_iem(session, icao, start, end, fields=("tmpc", "relh")):
    """CSV mentah laporan METAR satu bandara, tanggal akhir ikut diambil. Panggil satu per satu (IEM membatasi laju)."""
    stop = pd.Timestamp(end) + pd.Timedelta(days=1)
    start = pd.Timestamp(start)
    r = session.get(IEM_URL, timeout=120, params=[
        ("station", icao), *(("data", f) for f in fields),
        ("year1", start.year), ("month1", start.month), ("day1", start.day),
        ("year2", stop.year), ("month2", stop.month), ("day2", stop.day),
        ("tz", "Etc/UTC"), ("format", "onlycomma"), ("latlon", "no"),
        ("missing", "empty"), ("trace", "empty"), ("report_type", 3), ("report_type", 4)])
    r.raise_for_status()
    if not r.text.startswith("station,"):   # pesan batas laju dikirim sebagai teks biasa
        raise RuntimeError(f"IEM: {r.text[:80]}")
    return r.text


def fetch_iem(session, icao, start, end):
    """Suhu dan kelembapan METAR satu bandara per jam."""
    return parse_iem(request_iem(session, icao, start, end))
