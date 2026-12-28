// Hasil prediksi menjadi berkas yang dibaca halaman: peluang hujan, kalimat ringkasan, dan waktu terbaik.
// Terjemahan dari src/whocry/realtime/app_data.py; bila yang satu diubah, ubah juga yang lain.
// tests/test_app_hitung.py membandingkan keluaran keduanya kata demi kata.

const JAM = 36e5, JENDELA = 6, HUJAN_MM = 1;
const BESAR = 60, BISA = 35, GERAH = 38, SANGAT_GERAH = 41, DINGIN = 18, LEMBAP = 85;
const KEGIATAN = [["jemur", [[7, 16]], 3], ["olahraga", [[5, 9], [16, 19]], 2], ["motor", [[5, 21]], 2]];
const ARAH = ["utara", "timur laut", "timur", "tenggara", "selatan", "barat daya", "barat", "barat laut"];

export const SASARAN = ["temperature_2m", "relative_humidity_2m", "cloud_cover", "precipitation"];

const jumlah = a => a.reduce((s, x) => s + x, 0), rata = a => jumlah(a) / a.length;
export const iso = t => new Date(t).toISOString().slice(0, 16) + "Z";

/** Sama dengan round() di Python: nilai yang tepat di tengah dibulatkan ke angka genap. */
export function bulat(x, d = 0) {
  if (x == null || !Number.isFinite(x)) return null;
  const k = 10 ** d;
  return Math.abs(x * 2 ** (d + 1) % 2) === 1 ? 2 * Math.round(x * k / 2) / k : +x.toFixed(d);
}

/** Rata-rata prediksi model dan prakiraan ECMWF untuk jam yang sama; lebih tepat daripada masing-masing (reports/uji_lanjutan.md). */
export const gabung = (y, depan) => y.map((x, i) => x.map((v, k) => {
  const e = depan[SASARAN[k]][i];
  if (e == null) throw new Error("prakiraan ECMWF berlubang");
  return (v + e) / 2;
}));

// ---------- Turunan cuaca ----------

/** Suhu yang terasa (°C): indeks panas National Weather Service (Rothfusz 1990). */
export function terasa(t, rh) {
  const f = t * 9 / 5 + 32, mudah = (0.5 * (f + 61 + (f - 68) * 1.2 + rh * 0.094) + f) / 2;
  let penuh = -42.379 + 2.04901523 * f + 10.14333127 * rh - 0.22475541 * f * rh - 0.00683783 * f ** 2 - 0.05481717 * rh ** 2 + 0.00122874 * f ** 2 * rh + 0.00085282 * f * rh ** 2 - 0.00000199 * f ** 2 * rh ** 2;
  if (rh > 85 && f >= 80 && f <= 87) penuh += (rh - 85) / 10 * (87 - f) / 5;
  if (rh < 13 && f >= 80 && f <= 112) penuh -= (13 - rh) / 4 * Math.sqrt(Math.max(0, (17 - Math.abs(f - 95)) / 17));
  return ((mudah >= 80 ? penuh : mudah) - 32) * 5 / 9;
}
const dayaKering = (t, rh) => 0.6108 * Math.exp(17.27 * t / (t + 237.3)) * (1 - rh / 100);
const perJendela = mm => [0, 1, 2, 3].map(w => jumlah(mm.slice(w * JENDELA, (w + 1) * JENDELA)));

function sisip(x, X, Y) {
  if (x <= X[0]) return Y[0];
  const i = X.findIndex(v => v > x);
  return i < 0 ? Y.at(-1) : Y[i - 1] + (Y[i] - Y[i - 1]) / (X[i] - X[i - 1]) * (x - X[i - 1]);
}
/** Hujan per jam -> peluang hujan (%) tiap jendela 6 jam, kelipatan 5 antara 5 dan 95. */
export const peluangHujan = (mm, { mm: X, peluang }) => perJendela(mm).map((x, w) => Math.min(95, Math.max(5, 5 * bulat(20 * sisip(x, X, peluang[w])))));

// ---------- Kalimat dan saran. Waktu di bagian ini sudah digeser ke WIB, jadi dibaca dengan getUTC… ----------

const dua = n => String(n).padStart(2, "0"), jamKe = t => new Date(t).getUTCHours();
const tanggal = t => `{${new Date(t).toISOString().slice(0, 10)}}`, pukul = t => `${dua(jamKe(t))}.${dua(new Date(t).getUTCMinutes())}`;
const pukulAkhir = t => jamKe(t) === 0 ? "24.00" : pukul(t);

function rentang(kena, mulai) {
  const hasil = [];
  for (let i = 0; i < kena.length; i++) {
    if (!kena[i]) continue;
    let j = i;
    while (kena[j + 1]) j++;
    const a = mulai + i * JENDELA * JAM, b = mulai + (j + 1) * JENDELA * JAM;
    hasil.push(`${tanggal(a)} antara pukul ${pukul(a)} dan ${pukulAkhir(b)}`);
    i = j;
  }
  return hasil;
}

export function ringkasan(mulai, peluang, rasa) {
  const akhir = mulai + rasa.length * JAM, batas = Math.max(...peluang) >= BESAR ? BESAR : BISA, kena = peluang.map(p => p >= batas), besar = batas === BESAR;
  const teks = !kena.includes(true) ? `Kemungkinan kecil hujan sampai ${tanggal(akhir - JAM)} pukul ${pukulAkhir(akhir)}.`
    : !kena.includes(false) ? `${besar ? "Kemungkinan besar hujan beberapa kali" : "Bisa jadi hujan sewaktu-waktu"} dalam ${rasa.length} jam ke depan.`
    : `${besar ? "Kemungkinan besar" : "Bisa jadi"} hujan ${rentang(kena, mulai).join(", lalu ")}.`;
  const panas = rasa.indexOf(Math.max(...rasa)), dingin = rasa.indexOf(Math.min(...rasa));
  const [kata, k] = rasa[panas] >= GERAH ? [rasa[panas] >= SANGAT_GERAH ? "Sangat gerah" : "Gerah", panas] : rasa[dingin] < DINGIN ? ["Dingin", dingin] : [null];
  if (!kata) return teks;
  const pada = mulai + (k + 1) * JAM;
  return `${teks} ${kata} ${tanggal(pada)} sekitar pukul ${pukul(pada)}, terasa ${bulat(rasa[k])}°.`;
}

/** Waktu terbaik untuk tiap kegiatan; bila tidak ada yang layak, yang peluang hujannya terkecil. */
export function waktuTerbaik(mulai, peluang, t, rh, rasa) {
  return KEGIATAN.flatMap(([id, jamLayak, lama]) => {
    let baik;
    for (let i = 0; i + lama <= t.length; i++) {
      const a = mulai + i * JAM, b = a + lama * JAM, sampai = jamKe(b) + (tanggal(a) === tanggal(b) ? 0 : 24);
      if (!jamLayak.some(([lo, hi]) => lo <= jamKe(a) && sampai <= hi)) continue;
      const s = x => x.slice(i, i + lama), hujan = Math.max(...s(t).map((_, k) => peluang[Math.floor((i + k) / JENDELA)])), basah = rata(s(rh)), panas = rata(s(rasa));
      const ok = hujan < BISA && !(id === "jemur" && basah >= LEMBAP) && !(id === "olahraga" && panas >= GERAH);
      const nilai = { jemur: -rata(s(t).map((x, k) => dayaKering(x, rh[i + k]))), olahraga: panas, motor: hujan }[id], urutan = [ok ? 0 : 1, ok ? 0 : hujan, nilai, i];
      const beda = baik && urutan.map((x, k) => x - baik.urutan[k]).find(x => x);
      if (!baik || beda < 0) baik = { urutan, a, b, ok, hujan, basah, panas };
    }
    if (!baik) return [];
    const alasan = `peluang hujan ${baik.hujan}%` + { jemur: `, kelembapan ${bulat(baik.basah)}%`, olahraga: `, terasa ${bulat(baik.panas)}°`, motor: "" }[id];
    return [{ id, mulai: iso(baik.a - 7 * JAM), selesai: iso(baik.b - 7 * JAM), baik: baik.ok, alasan }];
  });
}

// ---------- Penyusun berkas ----------

const deret = a => ({ t: a.map(x => bulat(x[0], 1)), rh: a.map(x => bulat(x[1])), cc: a.map(x => bulat(x[2])) });

/** Balasan prakiraan BMKG satu kelurahan -> 24 jam sesudah prediksi terbit; null bila tidak ada yang berlaku. */
export function bacaBmkg(balasan, terbit, diambil) {
  const utc = s => Date.parse(s.replace(" ", "T").replace(/Z?$/, "Z")), slot = (balasan.data ?? []).flatMap(b => (b.cuaca ?? []).flat()).map(s => ({ ...s, pada: utc(s.utc_datetime) }))
    .filter(s => s.pada > terbit && s.pada <= +terbit + 24 * JAM).sort((a, b) => a.pada - b.pada);
  if (!slot.length) return null;
  const hujan = Array(24 / JENDELA).fill(""), berat = d => [d.includes("Petir"), d.includes("Lebat"), d.includes("Sedang"), !!d].reduce((s, x) => 2 * s + x, 0), jam = s => Math.round((s.pada - terbit) / JAM);
  for (const s of slot) { const d = s.weather_desc ?? "", w = Math.floor((jam(s) - 1) / JENDELA); if (/Hujan|Petir/.test(d) && berat(d) > berat(hujan[w])) hujan[w] = d; }
  return { diambil: iso(diambil), hujan, slot: slot.map(s => [jam(s), bulat(s.t), bulat(s.hu), bulat(s.tcc), s.weather_desc]) };
}

/** Berkas satu wilayah. y: prediksi 24 × [suhu, kelembapan, awan, hujan]; h: data 24 jam terakhir dari Open-Meteo. */
export function berkasWilayah({ kode, terbit, y, h, model, bmkg }) {
  const lokal = +terbit + 7 * JAM, peluang = peluangHujan(y.map(x => x[3]), model.hujan), rasa = y.map(x => terasa(x[0], x[1])), kini = v => h[v].at(-1);
  const lalu = h.time.map((_, i) => [h.temperature_2m[i], h.relative_humidity_2m[i], h.cloud_cover[i], h.precipitation[i]]);
  return {
    versi: 1, kode, terbit: iso(terbit), model: `${model.nama}+ecmwf`,
    kini: { t: bulat(kini("temperature_2m"), 1), rh: bulat(kini("relative_humidity_2m")), cc: bulat(kini("cloud_cover")), p: bulat(kini("precipitation"), 1),
            terasa: bulat(terasa(kini("temperature_2m"), kini("relative_humidity_2m"))), angin: bulat(kini("wind_speed_10m")), dari: kini("wind_direction_10m") == null ? null : ARAH[bulat(kini("wind_direction_10m") / 45) % 8] },
    ringkasan: [0, 6, 12, 18].map(j => ringkasan(lokal + j * JAM, peluang.slice(j / JENDELA), rasa.slice(j))),
    hujan: peluang, terasa: rasa.map(x => bulat(x)),
    enaknya: waktuTerbaik(lokal, peluang, y.map(x => x[0]), y.map(x => x[1]), rasa),
    seri: { model: { ...deret(y), p: y.map(x => bulat(x[3], 1)) }, kemarin: deret(lalu) },
    hujan_kemarin: perJendela(lalu.map(x => x[3] ?? 0)).map(x => x >= HUJAN_MM), bmkg,
  };
}

/** Berkas peta: nilai sekarang dan 24 jam ke depan untuk semua wilayah. */
export function berkasPeta({ terbit, Y, balasan, model }) {
  const kolom = (v, k) => Y.map((y, i) => [balasan[i].hourly[v].at(-1), ...y.map(x => x[k])].map(x => bulat(x)));
  return { versi: 1, terbit: iso(terbit), kode: model.lokasi.map(l => l.kode), t: kolom("temperature_2m", 0), rh: kolom("relative_humidity_2m", 1), cc: kolom("cloud_cover", 2),
           hujan: Y.map(y => peluangHujan(y.map(x => x[3]), model.hujan)) };
}

/** Prediksi 24 jam yang lalu, dihitung ulang, bersama kenyataannya. */
export function berkasBanding({ terbit, y, h, model }) {
  const banding = (v, k) => ({ prediksi: y.map(x => bulat(x[k], 1)), nyata: h[v].map(x => bulat(x, 1)) });
  return { versi: 1, terbit: iso(terbit), ulang: true, hujan: peluangHujan(y.map(x => x[3]), model.hujan), hujan_nyata: perJendela(h.precipitation.map(x => x ?? 0)).map(x => x >= HUJAN_MM),
           t: banding("temperature_2m", 0), rh: banding("relative_humidity_2m", 1) };
}
