// Model GRU S4 dihitung di perangkat. Rumus dan urutan masukannya sama dengan src/whocry/features/build.py,
// features/spatial.py, dan models/nets.py; tests/test_app_hitung.py memastikan hasilnya tidak berbeda.

export const JAM = 24;
const SASARAN = 4, F = 15, LOG = 3, U = 13, V = 14;      // 15 ubahan cuaca: 4 sasaran lebih dulu, hujan dalam log1p, angin u dan v di akhir
const DINAMIS = ["temperature_2m", "relative_humidity_2m", "cloud_cover", "precipitation", "dew_point_2m", "cloud_cover_low", "cloud_cover_mid",
  "cloud_cover_high", "pressure_msl", "surface_pressure", "wind_speed_10m", "wind_gusts_10m", "shortwave_radiation"];
const RAD = Math.PI / 180, BUMI = 12742, DEKAT = 150, TETANGGA = 4;      // garis tengah bumi (km), jangkauan tetangga (km), jumlah tetangga cadangan

/** Bobot dari berkas biner, dipotong menurut urutan ORDER di scripts/export_app_model.py. */
export function bacaBobot(biner, { hidden: H, fitur }) {
  const semua = new Float32Array(biner), K = JAM * SASARAN, ambil = n => semua.subarray(ambil.i, ambil.i += n);
  ambil.i = 0;
  const b = { wx: ambil(3 * H * fitur), wh: ambil(3 * H * H), bx: ambil(3 * H), bh: ambil(3 * H), wy: ambil(K * H), by: ambil(K) };
  if (ambil.i !== semua.length) throw new Error("ukuran bobot tidak cocok");
  return b;
}

/** Jarak, arah, dan bobot cadangan antarlokasi. */
export function tetangga(lokasi) {
  const n = lokasi.length, ex = new Float32Array(n * n), ey = new Float32Array(n * n), balik = new Float32Array(n * n), cadangan = new Float32Array(n * n);
  lokasi.forEach((a, i) => {
    const jarak = lokasi.map((b, j) => {
      const h = Math.sin((b.lat - a.lat) * RAD / 2) ** 2 + Math.cos(a.lat * RAD) * Math.cos(b.lat * RAD) * Math.sin((b.lon - a.lon) * RAD / 2) ** 2;
      const d = BUMI * Math.asin(Math.sqrt(h)), dx = (a.lon - b.lon) * 111.32 * Math.cos(a.lat * RAD), dy = (a.lat - b.lat) * 110.57, p = d > 0 ? Math.hypot(dx, dy) : 1;
      ex[i * n + j] = dx / p; ey[i * n + j] = dy / p; balik[i * n + j] = d > 0 && d < DEKAT ? 1 / Math.max(d, 1) : 0;
      return d;
    });
    const dekat = jarak.map((d, j) => [d, j]).filter(([, j]) => j !== i).sort((p, q) => p[0] - q[0]).slice(0, TETANGGA), jumlah = dekat.reduce((s, [d]) => s + Math.max(d, 1) ** -2, 0);
    for (const [d, j] of dekat) cadangan[i * n + j] = Math.max(d, 1) ** -2 / jumlah;
  });
  return { ex, ey, balik, cadangan };
}

/** Celah paling panjang 3 jam diisi garis lurus; celah di ujung dibiarkan kosong. */
function isiCelah(deret) {
  const ada = deret.flatMap((v, i) => Number.isFinite(v) ? [i] : []);
  for (let k = 1; k < ada.length; k++) { const [a, b] = [ada[k - 1], ada[k]]; for (let i = a + 1; i < b && i <= a + 3; i++) deret[i] = deret[a] + (deret[b] - deret[a]) * (i - a) / (b - a); }
  return deret;
}

/** Balasan Open-Meteo (satu isi per lokasi, 24 jam) -> ubahan ternormalisasi [jam × lokasi × 15], angin mentah, dan ciri waktu. */
export function siapkan(balasan, model) {
  const n = model.lokasi.length, X = new Float32Array(JAM * n * F), angin = new Float32Array(JAM * n * 2), jam = balasan[0].hourly.time;
  if (balasan.length !== n || jam.length !== JAM || jam.at(-1) - jam[0] !== 3600 * (JAM - 1)) throw new Error("data cuaca tidak lengkap");
  balasan.forEach(({ hourly: h }, j) => {
    const arah = k => h.wind_speed_10m.map((s, t) => s == null || h.wind_direction_10m[t] == null ? NaN : -s * k(h.wind_direction_10m[t] * RAD));
    [...DINAMIS.map(v => h[v].map(x => x ?? NaN)), arah(Math.sin), arah(Math.cos)].forEach((deret, k) => isiCelah(deret).forEach((x, t) => {
      if (!Number.isFinite(x)) throw new Error("data cuaca berlubang");
      if (k >= U) angin[(t * n + j) * 2 + k - U] = x;
      X[(t * n + j) * F + k] = (Math.fround(k === LOG ? Math.log1p(Math.max(x, 0)) : x) - model.rerata[k]) / model.simpangan[k];
    }));
  });
  const waktu = jam.map(s => {
    const w = new Date((s + 7 * 3600) * 1000), a = 2 * Math.PI * w.getUTCHours() / 24, b = 2 * Math.PI * Math.floor((w - Date.UTC(w.getUTCFullYear(), 0, 1)) / 864e5) / 365.25;
    return [Math.sin(a), Math.cos(a), Math.sin(b), Math.cos(b)];
  });
  return { X, angin, waktu, n, terbit: new Date(jam.at(-1) * 1000) };
}

/** Masukan model untuk satu lokasi: [24 × fitur] = cuaca sendiri, waktu, lokasi, lalu cuaca tetangga dari arah datangnya angin. */
function masukan(i, { X, angin, waktu, n }, model, geo) {
  const G = model.fitur, x = new Float32Array(JAM * G), w = new Float64Array(n);
  for (let t = 0; t < JAM; t++) {
    const o = t * G, u = angin[(t * n + i) * 2], v = angin[(t * n + i) * 2 + 1], laju = Math.hypot(u, v) + 1e-6;
    x.set(X.subarray((t * n + i) * F, (t * n + i + 1) * F), o); x.set(waktu[t], o + F); x.set(model.lokasi[i].statis, o + F + 4);
    let jumlah = 0;
    for (let j = 0; j < n; j++) jumlah += w[j] = Math.max(0, (u * geo.ex[i * n + j] + v * geo.ey[i * n + j]) / laju) ** 2 * geo.balik[i * n + j];
    for (let k = 0; k < F; k++) { let s = 0; for (let j = 0; j < n; j++) s += (jumlah > 0 ? w[j] / jumlah : geo.cadangan[i * n + j]) * X[(t * n + j) * F + k]; x[o + F + 9 + k] = s; }
  }
  return x;
}

const sigmoid = a => 1 / (1 + Math.exp(-a));
function gru(x, { wx, wh, bx, bh, wy, by }, H, G) {
  let h = new Float32Array(H), baru = new Float32Array(H);
  const p = new Float64Array(3 * H), q = new Float64Array(3 * H);                 // tiga bagian: reset, update, isi baru
  for (let t = 0; t < JAM; t++) {
    for (let a = 0; a < 3 * H; a++) {
      let s = bx[a], r = bh[a];
      for (let k = 0, o = a * G, m = t * G; k < G; k++) s += wx[o + k] * x[m + k];
      for (let k = 0, o = a * H; k < H; k++) r += wh[o + k] * h[k];
      p[a] = s; q[a] = r;
    }
    for (let a = 0; a < H; a++) { const z = sigmoid(p[H + a] + q[H + a]); baru[a] = (1 - z) * Math.tanh(p[2 * H + a] + sigmoid(p[a] + q[a]) * q[2 * H + a]) + z * h[a]; }
    [h, baru] = [baru, h];
  }
  return Float64Array.from(by, (b, a) => { let s = b; for (let k = 0; k < H; k++) s += wy[a * H + k] * h[k]; return s; });
}

/** Prediksi 24 jam untuk lokasi ke-i: [[suhu, kelembapan, awan, hujan], …] dalam satuan asli, dua desimal. */
export function prediksi(i, data, model, bobot, geo) {
  const y = gru(masukan(i, data, model, geo), bobot, model.hidden, model.fitur);
  return Array.from({ length: JAM }, (_, t) => Array.from({ length: SASARAN }, (_, k) => {
    let v = y[t * SASARAN + k] * model.simpangan[k] + model.rerata[k];
    if (k === LOG) v = Math.expm1(v);
    if (k > 0) v = Math.max(0, k < LOG ? Math.min(100, v) : v);
    return Math.round(v * 100) / 100;
  }));
}
