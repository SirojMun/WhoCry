// Batas 40 wilayah untuk aplikasi: diproyeksikan (Mercator) dan ditulis sebagai jalur SVG. Titiknya tidak dikurangi,
// karena batas yang disederhanakan membuat posisi GPS di kota kecil terbaca sebagai kabupaten tetangganya.
//   npm run peta
import { readFileSync, writeFileSync } from "node:fs";

const LEBAR = 4000;                           // satu satuan sekitar 87 meter
const mercator = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * 180 / Math.PI;
const cincin = g => g.type === "Polygon" ? g.coordinates : g.coordinates.flat();
const fitur = JSON.parse(readFileSync("../config/wilayah.geojson", "utf8")).features;
const semua = fitur.flatMap(f => cincin(f.geometry).flat()), X = semua.map(p => p[0]), Y = semua.map(p => mercator(p[1]));
const barat = Math.min(...X), utara = Math.max(...Y), skala = LEBAR / (Math.max(...X) - barat);

const titik = r => r.map(([x, y]) => [Math.round((x - barat) * skala), Math.round((utara - mercator(y)) * skala)])
  .filter((q, i, a) => !i || q[0] !== a[i - 1][0] || q[1] !== a[i - 1][1]);
const jalur = r => { let [x, y] = r[0]; return `M${x} ${y}l` + r.slice(1, -1).map(([a, b]) => { const s = `${a - x} ${b - y}`; [x, y] = [a, b]; return s; }).join(" ").replace(/ -/g, "-") + "z"; };

// Letak angka disusun untuk ponsel selebar 360 px, tempat yang paling sempit. Ukuran di bawah ini dalam piksel layar itu.
const PIKSEL = 4112 / 352, SETENGAH = [9.5, 4.9], BULATAN = 10.5, SELA = 1.5;                         // SETENGAH: separuh lebar dan tinggi angka
const KOTA = ["33.71", "33.72", "33.73", "33.75", "33.76", "34.71"];                                 // terlalu kecil untuk diketuk, jadi digambar sebagai bulatan
const kurang = (x, batas) => Math.max(0, batas - x) ** 2;

/** Jarak dua tanda: bulatan kota atau kotak angka. Negatif berarti bertumpuk. */
function jarak(a, p, b, q) {
  const dx = Math.abs(p[0] - q[0]), dy = Math.abs(p[1] - q[1]), [l, t] = SETENGAH;
  if (a.kota && b.kota) return Math.hypot(dx, dy) - 2 * BULATAN;
  if (a.kota || b.kota) return Math.hypot(Math.max(0, dx - l), Math.max(0, dy - t)) - BULATAN;
  return Math.max(dx - 2 * l, dy - 2 * t);
}

/** Angka ditaruh di dalam wilayahnya, jauh dari batas, bulatan kota, dan angka tetangganya. Bulatan kota boleh bergeser paling jauh 5 piksel. */
function tataAngka(bentuk) {
  const semua = Object.entries(bentuk).map(([kode, rings]) => {
    const r = rings.map(q => q.map(([x, y]) => [x / PIKSEL, y / PIKSEL])), X = r.flat().map(p => p[0]), Y = r.flat().map(p => p[1]);
    const [x0, x1, y0, y1] = [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)], kota = KOTA.includes(kode), calon = [];
    if (kota) {
      for (let a = -5; a <= 5; a += 0.5) for (let b = -5; b <= 5; b += 0.5) if (Math.hypot(a, b) <= 5) calon.push([(x0 + x1) / 2 + a, (y0 + y1) / 2 + b, 0.12 * (a * a + b * b)]);
      return { kode, kota, calon };
    }
    const tepi = r.flatMap(q => q.flatMap(([x, y], i) => { const [a, b] = q[(i + 1) % q.length], n = Math.ceil(Math.hypot(a - x, b - y)) || 1; return Array.from({ length: n }, (_, m) => [x + (a - x) * m / n, y + (b - y) * m / n]); }));
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      let dalam = false;
      for (const q of r) for (let i = 0, m = q.length - 1; i < q.length; m = i++) { const [ax, ay] = q[i], [bx, by] = q[m]; if (ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax) dalam = !dalam; }
      if (dalam) calon.push([x, y]);
    }
    const [tx, ty] = [0, 1].map(i => calon.reduce((a, p) => a + p[i], 0) / calon.length);
    for (const c of calon) {
      const longgar = Math.min(...tepi.map(([a, b]) => Math.max(Math.abs(a - c[0]) - SETENGAH[0], Math.abs(b - c[1]) - SETENGAH[1])));
      c[2] = 2 * kurang(longgar, 2.5) + 12 * kurang(longgar, 0) + 0.006 * ((c[0] - tx) ** 2 + (c[1] - ty) ** 2);
    }
    return { kode, kota, calon };
  });
  let terbaik = [Infinity];
  for (let mulai = 0; mulai < semua.length; mulai += 4) {                                                // hasilnya bergantung pada urutan, jadi dicoba dari beberapa wilayah
    const urut = [...semua.slice(mulai), ...semua.slice(0, mulai)], tabrak = (d, c, o) => 8 * kurang(jarak(d, c, o, o.kini), SELA);
    for (const d of semua) d.kini = d.calon.reduce((a, c) => c[2] < a[2] ? c : a);
    for (let putaran = 0; putaran < 12; putaran++) for (const d of urut) {
      let baik = [null, Infinity];
      for (const c of d.calon) { let n = c[2]; for (const o of semua) { if (n >= baik[1]) break; if (o !== d) n += tabrak(d, c, o); } if (n < baik[1]) baik = [c, n]; }
      d.kini = baik[0];
    }
    const total = semua.reduce((n, d) => n + d.kini[2] + semua.reduce((m, o) => o === d ? m : m + tabrak(d, d.kini, o) / 2, 0), 0);
    if (total < terbaik[0]) terbaik = [total, semua.map(d => d.kini)];
  }
  semua.forEach((d, i) => { d.kini = terbaik[1][i]; });
  return Object.fromEntries(semua.map(d => [d.kode, d.kini.slice(0, 2).map(n => Math.round(n * PIKSEL))]));
}

const bentuk = {}, lain = [];
for (const f of fitur) {
  const r = cincin(f.geometry).map(titik).filter(q => q.length > 3);
  if (f.properties.adm2) bentuk[f.properties.adm2] = r; else lain.push(...r.map(jalur));
}
const angka = tataAngka(bentuk), kode = Object.keys(bentuk).sort();
writeFileSync("src/peta-wilayah.json", JSON.stringify({ lebar: LEBAR, tinggi: Math.round((utara - Math.min(...Y)) * skala), barat, utara, skala, kota: KOTA,
  wilayah: Object.fromEntries(kode.map(k => [k, [bentuk[k].map(jalur).join(""), ...angka[k]]])), lain: lain.join("") }));
console.log(`${kode.length} wilayah tersimpan di src/peta-wilayah.json`);
