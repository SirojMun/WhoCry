// Pembantu tests/test_app_hitung.py: membaca masukan dari folder argumen pertama, menulis hasil hitungan aplikasi ke hasil.json.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { bacaBobot, prediksi as hitung, siapkan, tetangga } from "../app/src/hitung/model.js";
import { bacaBmkg, berkasPeta, berkasWilayah, gabung } from "../app/src/hitung/olah.js";

const folder = process.argv[2], json = nama => JSON.parse(readFileSync(join(folder, nama), "utf8")), bobot = readFileSync(join(folder, "bobot.bin"));
const model = json("model.json"), balasan = json("masukan.json"), { prediksi, bmkg, depan } = json("python.json"), data = siapkan(balasan, model);
const P = prediksi.map((y, i) => gabung(y, depan[i].hourly));
const geo = tetangga(model.lokasi), b = bacaBobot(bobot.buffer.slice(bobot.byteOffset, bobot.byteOffset + bobot.length), model), terbit = data.terbit;
writeFileSync(join(folder, "hasil.json"), JSON.stringify({
  prediksi: model.lokasi.map((_, i) => hitung(i, data, model, b, geo)),
  // berkas disusun dari prediksi milik Python, supaya beda pembulatan float32 tidak ikut terbawa ke perbandingan kalimatnya
  wilayah: Object.fromEntries(model.lokasi.map((l, i) => [l.kode, berkasWilayah({ kode: l.kode, terbit, y: P[i], h: balasan[i].hourly, model, bmkg: bmkg[l.kode] ? bacaBmkg(bmkg[l.kode], terbit, terbit) : null })])),
  peta: berkasPeta({ terbit, Y: P, balasan, model }),
}));
