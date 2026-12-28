"""Siapkan model untuk aplikasi HP mandiri, yang menghitung prediksinya sendiri tanpa server.

    python scripts/export_app_model.py [--live data/live] [--out app/src/hitung/model]

Keluaran (tidak ikut ke GitHub, dibuat ulang setiap kali aplikasi HP disusun):
  bobot.bin      bobot GRU, float32
  model.json     penormal, fitur lokasi, dan kalibrasi peluang hujan
  akurasi.json   hasil verify_live.py terakhir; di HP ditampilkan bersama tanggal hitungnya
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from whocry import settings
from whocry.features.spatial import static_features
from whocry.realtime.app_data import load_calibration
from whocry.realtime.predict import FETCH_VARS, load_artifact

ORDER = ("rnn.weight_ih_l0", "rnn.weight_hh_l0", "rnn.bias_ih_l0", "rnn.bias_hh_l0", "head.weight", "head.bias")


def export(artifact, locations, calib):
    """(isi model.json, isi bobot.bin) dari hasil load_artifact."""
    state = {k: v.numpy() for k, v in artifact["model"].state_dict().items()}
    if artifact["name"] != "gru_S4" or set(state) != set(ORDER):
        raise SystemExit(f"aplikasi HP hanya mengenal GRU S4 satu lapis tanpa residual, bukan {artifact['name']} {sorted(state)}")
    x, s = artifact["x_scaler"], artifact["s_scaler"]
    static = s.transform(static_features(locations))
    info = dict(nama=artifact["name"], hidden=state["rnn.weight_hh_l0"].shape[1], fitur=state["rnn.weight_ih_l0"].shape[1],
                ubahan=FETCH_VARS, rerata=x.mean.tolist(), simpangan=x.std.tolist(),
                lokasi=[dict(kode=l.adm2, lat=l.lat, lon=l.lon, adm4=l.adm4_bmkg, statis=static[i].tolist())
                        for i, l in enumerate(locations.itertuples())],
                hujan=dict(mm=calib["mm"], peluang=calib["peluang"]))
    return info, b"".join(state[k].astype("<f4").tobytes() for k in ORDER)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", type=Path, default=settings.DATA_DIR / "live")
    ap.add_argument("--out", type=Path, default=settings.ROOT / "app" / "src" / "hitung" / "model")
    a = ap.parse_args()
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
    artifact = load_artifact(a.live / "models" / "current", locations)
    accuracy = a.live / "app" / "akurasi.json"
    if artifact is None or not accuracy.exists():
        raise SystemExit("model atau data akurasi belum ada; jalankan `npm run data` di folder app lebih dulu")
    info, weights = export(artifact, locations, load_calibration())
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "bobot.bin").write_bytes(weights)
    (a.out / "model.json").write_text(json.dumps(info, separators=(",", ":")), encoding="utf-8")
    (a.out / "akurasi.json").write_bytes(accuracy.read_bytes())
    print(f"{info['nama']}: {len(weights) // 4} bobot, {len(weights) / 1024:.0f} KB -> {a.out}")


if __name__ == "__main__":
    main()
