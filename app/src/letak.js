// Mencari wilayah dari posisi GPS. Dihitung di perangkat ini; posisinya tidak disimpan dan tidak dikirim.

const RAGU = 0.2;                             // km; ketelitian garis batasnya sendiri
const PASTI = 1.6;                            // Android memberi lingkaran 68%; dikali ini menjadi 95%
const JAUH = 6;                               // km; di tepi pantai atau waduk masih dianggap wilayah terdekat
const EMAS = Math.PI * (3 - Math.sqrt(5)), CONTOH = Array.from({ length: 64 }, (_, i) => {      // titik uji, tersebar rata dalam lingkaran
  const r = Math.sqrt(i / 63), a = i * EMAS; return [r * Math.cos(a), r * Math.sin(a)]; });

const mercator = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * 180 / Math.PI;
export const proyeksi = peta => (lon, lat) => [(lon - peta.barat) * peta.skala, (peta.utara - mercator(lat)) * peta.skala];

/** Jalur SVG "Mx yldx dy…z" kembali menjadi cincin titik. */
const cincin = jalur => jalur.split("z").filter(Boolean).map(s => {
  const n = s.match(/-?\d+/g), t = [];
  for (let i = 0, x = 0, y = 0; i < n.length; i += 2) t.push([x += +n[i], y += +n[i + 1]]);
  return t;
});
/** Batas wilayah sebagai GeoJSON, untuk mencocokkan peringatan BMKG tanpa server. */
export const batas = peta => ({ features: Object.entries(peta.wilayah).map(([adm2, [jalur]]) => ({ properties: { adm2 }, geometry: { type: "Polygon",
  coordinates: cincin(jalur).map(r => r.map(([x, y]) => [x / peta.skala + peta.barat, (2 * Math.atan(Math.exp((peta.utara - y / peta.skala) * Math.PI / 180)) - Math.PI / 2) * 180 / Math.PI])) } })) });
const ruas = bentuk => bentuk.flatMap(r => r.map((a, i) => [a, r[(i + 1) % r.length]]));
const memuat = (sisi, x, y) => sisi.reduce((d, [a, b]) => a[1] > y !== b[1] > y && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] ? !d : d, false);
function jarak(sisi, x, y) {
  return Math.min(...sisi.map(([[ax, ay], [bx, by]]) => {
    const t = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 || 1)));
    return Math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y);
  }));
}

/**
 * Fungsi (lon, lat, ketelitian GPS dalam meter) -> kode wilayah yang mungkin, dari yang paling mungkin.
 * Lebih dari satu berarti lingkaran ketelitiannya melewati batas, jadi penggunanya yang harus memastikan.
 */
export function pencari(peta) {
  const km = peta.skala / 110.4, titik = proyeksi(peta), wilayah = Object.entries(peta.wilayah).map(([kode, [jalur]]) => {
    const sisi = ruas(cincin(jalur)), X = sisi.map(([a]) => a[0]), Y = sisi.map(([a]) => a[1]);
    return { kode, sisi, kotak: [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)] };
  });
  return (lon, lat, meter = 0) => {
    if (lat > -6.2 && lat < -5.6 && lon > 110 && lon < 110.8) return ["33.20"];                 // Karimunjawa (Jepara) tidak ada di gambar peta
    const [x, y] = titik(lon, lat), r = (Math.min(meter, 1e4) * PASTI / 1000 + RAGU) * km, kena = {};
    const dekat = wilayah.filter(({ kotak: [a, b, c, d] }) => x + r > a && x - r < b && y + r > c && y - r < d);
    for (const [a, b] of CONTOH) { const w = dekat.find(w => memuat(w.sisi, x + a * r, y + b * r)); if (w) kena[w.kode] = (kena[w.kode] ?? 0) + 1; }
    const ada = Object.keys(kena).filter(k => kena[k] >= 3).sort((a, b) => kena[b] - kena[a]);     // di bawah 5% luasnya diabaikan
    if (ada.length) return ada;
    const [w, d] = wilayah.map(w => [w.kode, jarak(w.sisi, x, y)]).reduce((a, b) => b[1] < a[1] ? b : a);
    return d <= JAUH * km ? [w] : [];
  };
}
