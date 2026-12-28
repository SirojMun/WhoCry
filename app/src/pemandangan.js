// Pemandangan daerah sebagai SVG. Bentuknya dihitung, bukan berkas gambar, jadi hanya menambah beberapa KB.
// Kanvas 1600 x 300; ponsel hanya melihat bagian tengah (x 605-995), laptop melihat lebih lebar.
import { campur, deret } from "./warna.js";

const L = 1600, T = 300;
const n = x => Math.round(x * 10) / 10;
const acak = s => () => (s = s * 16807 % 2147483647) / 2147483647;     // berbenih: gambarnya selalu sama
const jangkau = (a, b, langkah) => Array.from({ length: Math.floor((b - a) / langkah) + 1 }, (_, i) => a + i * langkah);

/** Kurva halus melewati semua titik (Catmull-Rom). */
function kurva(p) {
  let d = `M${n(p[0][0])} ${n(p[0][1])}`;
  for (let i = 0; i < p.length - 1; i++) {
    const [a, b, c, e] = [p[i - 1] ?? p[i], p[i], p[i + 1], p[i + 2] ?? p[i + 1]];
    d += `C${n(b[0] + (c[0] - a[0]) / 6)} ${n(b[1] + (c[1] - a[1]) / 6)} ${n(c[0] - (e[0] - b[0]) / 6)} ${n(c[1] - (e[1] - b[1]) / 6)} ${n(c[0])} ${n(c[1])}`;
  }
  return d;
}

/** Garis punggung bukit: fungsi x -> y yang bergelombang acak. */
function bukit(y, tinggi, benih, panjang = 340) {
  const r = acak(benih), f = [1, 2.3, 4.1].map(k => [k * 2 * Math.PI / panjang, r() * 7, 1 / k]);
  return x => y + tinggi * f.reduce((s, [w, fase, a]) => s + a * Math.sin(w * x + fase), 0) / 1.5;
}
const isi = (f, warna, langkah = 40) => `<path fill="${warna}" d="${kurva(jangkau(0, L, langkah).map(x => [x, f(x)]))}V${T}H0Z"/>`;

/** Tajuk pepohonan di sepanjang garis f: deretan lengkung kecil. */
function hutan(f, warna, benih, besar = 7, a = 0, b = L) {
  const r = acak(benih);
  let x = a, d = `M${a} ${T}V${n(f(a))}`;
  while (x < b) { const w = besar * (0.9 + r() * 1.3); x += w; d += `a${n(w * 0.55)} ${n(w * (0.5 + r() * 0.35))} 0 0 1 ${n(w)} ${n(f(x) - f(x - w))}`; }
  return `<path fill="${warna}" d="${d}V${T}Z"/>`;
}

// ---------- Gunung berapi: lereng cekung dengan alur dari puncak ----------

const lereng = s => 0.9 * (1 - s) ** 2.15 + 0.1 * (1 - s);
function gunung(id, { x, dasar, tinggi, lebar, benih = 5, kawah = 0.03, kiri = true }, warna, kabut) {
  const y = s => dasar - tinggi * lereng(Math.max(kawah, Math.abs(s))) / lereng(kawah), r = acak(benih), arah = kiri ? -1 : 1;
  const S = [1, 0.8, 0.62, 0.46, 0.33, 0.22, 0.13, 0.07, kawah], turun = S.toReversed();
  const garis = [...S.map(s => [x - s * lebar, y(s) + r() * 3]), [x, y(kawah) + tinggi * 0.02], ...turun.map(s => [x + s * lebar, y(s) + r() * 3])];
  // sisi yang kena cahaya: dari puncak ke kaki, dibatasi punggungan bergerigi
  const batas = [0.03, 0.07, 0.11, 0.16, 0.21, 0.27, 0.34, 0.42, 0.51, 0.62, 0.74].map((s, i) => `${n(x - arah * lebar * s * (i % 2 ? 0.34 : -0.02) * (0.6 + r() * 0.8))} ${n(y(s) + 2)}`);
  const terang = `${kurva(turun.map(s => [x + arah * s * lebar, y(s) + 1]))}L${batas.toReversed().join("L")}Z`;
  const alur = Array.from({ length: 13 }, () => {
    const u = r() * 1.7 - 0.85, a = 0.05 + r() * 0.22, c = a + 0.1 + r() * 0.26, t = (a + c) / 2, l = 0.018 + r() * 0.03, q = (u, s) => `${n(x + u * s * lebar)} ${n(y(s) + 2)}`;
    return `M${q(u, a)}Q${q(u - l, t)} ${q(u, c)}Q${q(u + l * 2.6, t)} ${q(u, a)}Z`;
  });
  return `<linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop offset=".08" stop-color="${warna}"/><stop offset=".72" stop-color="${kabut}"/></linearGradient>
<linearGradient id="${id}t" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#fff" stop-opacity=".2"/><stop offset=".85" stop-color="#fff" stop-opacity="0"/></linearGradient>
<path fill="url(#${id})" d="${kurva(garis)}V${T}H${n(x - lebar)}Z"/><path fill="url(#${id}t)" d="${terang}"/><path fill="url(#${id}t)" d="${alur.join("")}"/>`;
}

// ---------- Unsur lain ----------

const awan = (x, y, s, w, o = 1) => `<path transform="translate(${x} ${y}) scale(${s})" fill="${w}" opacity="${o}" d="M14 40a14 14 0 0 1 2-27.800A22 22 0 0 1 57 7a16.500 16.500 0 0 1 25 12 11 11 0 0 1-1 21Z"/>`;
/** Lautan awan: gumpalan bertumpuk yang memudar ke bawah. */
function lautanAwan(id, y, warna, benih, besar = 26, tebal = 70) {
  const r = acak(benih);
  let x = -40, d = "";
  while (x < L + 40) { const j = besar * (0.45 + r() ** 1.6 * 0.95), cy = y + besar * 0.7 - j * 0.45 + r() * 6; d += `M${n(x - j)} ${n(cy)}a${n(j)} ${n(j)} 0 0 1 ${n(2 * j)} 0V${T}H${n(x - j)}Z`; x += j * (0.8 + r() * 0.5); }
  return `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${y - besar * 0.4}" y2="${y + tebal}"><stop stop-color="${warna}"/><stop offset=".35" stop-color="${warna}" stop-opacity=".9"/><stop offset="1" stop-color="${warna}" stop-opacity="0"/></linearGradient><path fill="url(#${id})" d="${d}"/>`;
}
const kabutTipis = (id, y, t, warna, o) => `<linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop stop-color="${warna}" stop-opacity="0"/><stop offset=".5" stop-color="${warna}" stop-opacity="${o}"/><stop offset="1" stop-color="${warna}" stop-opacity="0"/></linearGradient><path fill="url(#${id})" d="M0 ${y}H${L}V${y + t}H0Z"/>`;

function cemara(x, y, h) {
  const w = h * 0.3, d = [0, 0.26, 0.5, 0.74].map((a, i) => { const b = a + 0.36 - i * 0.015, l = w * (0.42 + i * 0.2);
    return `M${n(x)} ${n(y - h * (1 - a))}q${n(l * 0.35)} ${n(h * 0.2)} ${n(l)} ${n(h * (b - a))}q${n(-l)} ${n(-h * 0.07)} ${n(-2 * l)} 0q${n(l * 0.65)} ${n(-h * 0.14)} ${n(l)} ${n(-h * (b - a))}`; });
  return d.join("") + `M${n(x - h * 0.02)} ${n(y - h * 0.1)}h${n(h * 0.04)}v${n(h * 0.14)}h${n(-h * 0.04)}Z`;
}
function kelapa(x, y, h, miring = 0.12) {
  const px = x + h * miring, py = y - h, u = h * 0.4;
  const pelepah = [-196, -168, -140, -112, -76, -48, -18, 12, 34].map((derajat, i) => {
    const a = derajat * Math.PI / 180, l = u * (0.86 + (i * 7 % 5) * 0.06), [c, d] = [Math.cos(a), Math.sin(a)], jatuh = u * 0.42;
    const naik = [px + c * l * 0.5, py + d * l * 0.5 - u * 0.3], turun = [px + c * l * 0.42, py + d * l * 0.42 - u * 0.04];
    return `M${n(px)} ${n(py)}Q${n(naik[0])} ${n(naik[1])} ${n(px + c * l)} ${n(py + d * l * 0.62 + jatuh)}Q${n(turun[0])} ${n(turun[1])} ${n(px)} ${n(py + 1.5)}Z`;
  });
  const tengah = [x + h * miring * 0.1, y - h * 0.5];
  return `M${n(x - h * 0.026)} ${n(y + 4)}Q${n(tengah[0])} ${n(tengah[1])} ${n(px - h * 0.012)} ${n(py)}h${n(h * 0.024)}Q${n(tengah[0] + h * 0.03)} ${n(tengah[1])} ${n(x + h * 0.026)} ${n(y + 4)}Z${pelepah.join("")}M${n(px - 3)} ${n(py + 3)}a3 3 0 1 0 6 0a3 3 0 1 0-6 0Z`;
}
const burung = (x, y, s) => `M${x} ${y}q${n(3 * s)} ${n(-3.4 * s)} ${n(6 * s)} 0q${n(3 * s)} ${n(-3.4 * s)} ${n(6 * s)} 0`;
const kawanan = (daftar, warna) => `<path fill="none" stroke="${warna}" stroke-width="1.500" stroke-linecap="round" d="${daftar.map(b => burung(...b)).join("")}"/>`;
const balon = (x, y, s, a, b, kayu) => `<g transform="translate(${x} ${y}) scale(${s})"><path fill="${a}" d="M0-34C15-34 24-23 24-10 24 6 10 16 5 27H-5C-10 16-24 6-24-10-24-23-15-34 0-34Z"/><path fill="${b}" d="M0-34C7-34 11-22 11-9 11 7 5 17 2.500 27H-2.500C-5 17-11 7-11-9-11-22-7-34 0-34Z"/><path fill="${kayu}" d="M-4.500 32h9l-1 7h-7Z"/><path stroke="${kayu}" d="M-5 27l1 6M5 27l-1 6"/></g>`;
/** Pantulan cahaya di air: garis mendatar yang melebar ke bawah. */
function pantulan(x, y0, y1, warna, benih, lebar = 26) {
  const r = acak(benih);
  return `<path stroke="${warna}" stroke-width="2" stroke-linecap="round" opacity=".75" d="${jangkau(y0, y1, 6.5).map(y => { const u = (y - y0) / (y1 - y0), l = lebar * (0.35 + u * 1.1) * (0.5 + r()); return `M${n(x - l + (r() - 0.5) * 16 * u)} ${y}h${n(2 * l)}`; }).join("")}"/>`;
}
const riak = (y0, y1, warna, benih, o) => { const r = acak(benih); return `<path stroke="${warna}" stroke-width="1.400" stroke-linecap="round" opacity="${o}" d="${Array.from({ length: 74 }, () => { const y = y0 + (y1 - y0) * r() ** 1.3; return `M${n(r() * L)} ${n(y)}h${n(8 + r() * 26 * (y - y0 + 12) / (y1 - y0))}`; }).join("")}"/>`; };
const jendela = (daftar, warna) => `<path fill="${warna}" d="${daftar.map(([x, y, w = 4, h = 5]) => `M${x} ${y}h${w}v${h}h${-w}Z`).join("")}"/>`;
const lampu = (id, x, y, r, warna) => `<radialGradient id="${id}"><stop stop-color="${warna}" stop-opacity=".9"/><stop offset=".25" stop-color="${warna}" stop-opacity=".35"/><stop offset="1" stop-color="${warna}" stop-opacity="0"/></radialGradient><circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id})"/><circle cx="${x}" cy="${y}" r="${n(r * 0.13)}" fill="${warna}"/>`;

// ---------- Adegan. s = suasana: w(t) warna lapisan (0 jauh, 1 dekat), p palet, gelap = lampu menyala ----------

const ADEGAN = {
  sawah: s => {
    const { w, p } = s, petak = [bukit(212, 5, 21, 420), bukit(224, 6, 33, 380), bukit(239, 7, 47, 460), bukit(256, 7, 58, 400)], depan = bukit(277, 6, 71, 420);
    return `${isi(bukit(182, 13, 3, 300), w(0.1))}
${gunung("g1", { x: 655, dasar: 214, tinggi: 118, lebar: 330, benih: 9, kawah: 0.06 }, w(0.24), w(0.02))}
${gunung("g2", { x: 868, dasar: 218, tinggi: 184, lebar: 330, benih: 4 }, w(0.42), w(0.08))}
${gunung("g3", { x: 1330, dasar: 216, tinggi: 120, lebar: 380, benih: 12, kawah: 0.05 }, w(0.26), w(0.04))}${gunung("g4", { x: 190, dasar: 216, tinggi: 140, lebar: 360, benih: 15 }, w(0.3), w(0.04))}
<g fill="${p.awan[0]}" opacity=".85"><path d="M866 36c-3-7 3-13 10-12 2-8 14-10 19-4 7-5 19-2 20 6 9-2 17 3 16 9-10 5-20 1-30 4-12 4-26 4-35-3Z"/></g>
${kabutTipis("k1", 168, 56, p.langit[0], 0.75)}
${hutan(bukit(203, 5, 11, 300), w(0.5), 5, 8)}${kabutTipis("k2", 192, 30, p.langit[0], 0.35)}
${petak.map((f, i) => { const c = deret(p.sawah, i / 3), xs = jangkau(-40, L, 150 + i * 26), r = acak(90 + i);
      return isi(f, c) + `<path fill="${campur(p.langit[1], c, 0.2)}" opacity=".85" d="${xs.map(x => { const a = x + r() * 60, l = 62 + r() * 62, y = f(a + l / 2) + 5 + r() * 2; return `M${n(a)} ${n(y)}q${n(l / 2)} ${n(-3.5 - i * 0.6)} ${n(l)} 0q${n(-l / 2)} ${n(5 + i)} ${n(-l)} 0Z`; }).join("")}"/>` +
        `<path fill="none" stroke="${p.pinggir}" stroke-opacity=".6" stroke-width="1.300" d="${kurva(jangkau(0, L, 40).map(x => [x, f(x)]))}"/>`; }).join("")}
<g fill="${w(0.94)}"><path d="M640 262l30-19 31 19-6 1v17h-3v-17h-43v17h-3v-17Z"/><path d="M648 271h44v3h-44Z"/></g>
${isi(depan, w(1))}<path fill="${w(1)}" d="${kelapa(938, 284, 116, -0.1)}${kelapa(972, 288, 84, 0.12)}${kelapa(1180, 284, 100, 0.1)}${kelapa(1212, 286, 74, -0.14)}${kelapa(420, 284, 108, 0.12)}${kelapa(388, 288, 78, -0.1)}"/>
<path stroke="${w(1)}" stroke-width="1.600" stroke-linecap="round" fill="none" d="${jangkau(6, L, 13).map((x, i) => `M${x} ${n(depan(x) + 3)}q${i % 2 ? 2 : -2} -6 ${i % 3 ? 4 : -4} -${7 + i % 4}`).join("")}"/>
${!s.burung ? "" : kawanan([[742, 118, 1], [764, 108, 0.8], [780, 122, 0.7]], w(0.75))}`;
  },

  dataranTinggi: s => {
    const { w, p } = s, a = bukit(216, 9, 24, 360), b = bukit(244, 10, 37, 420), depan = bukit(272, 8, 52, 420), r = acak(17);
    const pinus = (f, xs, h) => `<path fill="${f[0]}" d="${xs.map(x => cemara(x, f[1](x) + 4, h * (0.7 + r() * 0.6))).join("")}"/>`;
    const rumah = (x, y, k) => `<path fill="${w(0.72)}" d="M${x} ${y}h${26 * k}v${13 * k}h${-26 * k}Z"/><path fill="${w(0.9)}" d="M${x - 4 * k} ${y + k}l${8 * k} ${-11 * k}h${18 * k}l${8 * k} ${11 * k}Z"/>` + (s.gelap ? jendela([[x + 5 * k, y + 4 * k, 5 * k, 5 * k], [x + 16 * k, y + 4 * k, 5 * k, 5 * k]], "#ffdf94") : "");
    return `${gunung("g3", { x: 1240, dasar: 222, tinggi: 130, lebar: 330, benih: 31, kawah: 0.05 }, w(0.2), w(0.02))}${gunung("g4", { x: 300, dasar: 222, tinggi: 150, lebar: 360, benih: 8 }, w(0.24), w(0.02))}
${gunung("g1", { x: 905, dasar: 226, tinggi: 188, lebar: 310, benih: 14, kawah: 0.045 }, w(0.32), w(0.04))}
${gunung("g2", { x: 692, dasar: 228, tinggi: 166, lebar: 300, benih: 22, kawah: 0.04 }, w(0.45), w(0.1))}
${lautanAwan("m1", 178, campur(p.langit[0], p.awan[0], 0.5), 6, 30, 60)}
${pinus([w(0.5), a], jangkau(10, L, 21).map(x => x + r() * 14), 34)}${lautanAwan("m2", 226, campur(p.langit[1], p.awan[0], 0.45), 19, 15, 34)}
${isi(b, w(0.74))}${rumah(706, 238, 1)}${rumah(744, 246, 0.8)}${rumah(1130, 240, 1)}${rumah(470, 238, 0.9)}${pinus([w(0.8), b], [...jangkau(30, 660, 58), ...jangkau(800, L, 52)].map(x => x + r() * 26), 40)}
${isi(depan, w(1))}${pinus([w(1), depan], [612, 640, 924, 956, 985, 1016, 1300, 1338, 1366, 250, 286, 320, 60, 1500], 74)}
${!s.balon ? "" : balon(812, 76, 0.62, s.gelap ? w(0.6) : "#e2574c", s.gelap ? w(0.45) : "#ffd36b", w(0.85)) + balon(968, 58, 0.36, s.gelap ? w(0.5) : "#f08a4b", s.gelap ? w(0.38) : "#fff0c2", w(0.7)) + balon(1120, 92, 0.5, s.gelap ? w(0.5) : "#4d7fc9", s.gelap ? w(0.38) : "#fff0c2", w(0.7)) + balon(420, 84, 0.55, s.gelap ? w(0.5) : "#e2574c", s.gelap ? w(0.38) : "#ffd36b", w(0.7))}`;
  },

  pantaiUtara: s => {
    const { w, p } = s, laut = 172, depan = bukit(284, 5, 63, 360), cat = c => campur(c, w(0.45), s.gelap ? 0.5 : s.hujan ? 0.35 : 0.06);
    const perahu = (x, y, k, a, b) => `<g transform="translate(${x} ${y}) scale(${k})"><path stroke="${w(0.95)}" stroke-width="1.600" fill="none" d="M4-8V-50M4-48 34-14M4-48-28-9"/><path fill="${cat("#fff3d6")}" d="M-12-20H12V-6h-24Z"/><path fill="${s.gelap ? "#ffdf94" : w(0.7)}" d="M-8-17h5v5h-5ZM2-17h5v5H2Z"/><path fill="${cat(a)}" d="M-38-15C-30-4-16-5 0-5 18-5 30-9 42-24 40-8 32 9 18 9H-20C-31 9-37-2-38-15Z"/><path fill="${cat(b)}" d="M-36-7C-28 1-14 0 0 0 18 0 30-3 39-13 37-8 36-5 34-2 26 5 14 6 0 6-14 6-28 6-34 0Z"/><path fill="${cat("#e2574c")}" d="M4-50l13 4-13 5Z"/></g>` +
      `<path stroke="${p.langit[1]}" stroke-width="1.500" stroke-linecap="round" opacity=".6" d="M${x - 34 * k} ${y + 13 * k}h${50 * k}M${x - 12 * k} ${y + 18 * k}h${44 * k}"/>`;
    const layar = (x, y, k) => `<path fill="${campur(p.awan[0], w(0.3), 0.15)}" d="M${x} ${y - 24 * k}q${11 * k} ${11 * k} ${12 * k} ${21 * k}h${-12 * k}ZM${x - 2 * k} ${y - 20 * k}q${-7 * k} ${9 * k} ${-8 * k} ${17 * k}h${8 * k}Z"/><path fill="${w(0.6)}" d="M${x - 12 * k} ${y - 2 * k}h${27 * k}l${-5 * k} ${5 * k}h${-17 * k}Z"/>`;
    return `<linearGradient id="air" x1="0" x2="0" y1="0" y2="1"><stop stop-color="${campur(p.langit[1], p.lapis[0], 0.5)}"/><stop offset=".35" stop-color="${w(0.42)}"/><stop offset="1" stop-color="${w(0.86)}"/></linearGradient>
${gunung("g1", { x: 1005, dasar: laut + 4, tinggi: 74, lebar: 260, benih: 9, kawah: 0.07 }, w(0.2), w(0.04))}${gunung("g2", { x: 360, dasar: laut + 4, tinggi: 90, lebar: 300, benih: 11, kawah: 0.05 }, w(0.2), w(0.04))}
${hutan(bukit(166, 2, 8, 300), w(0.24), 12, 5, 0, 560)}${hutan(bukit(167, 2, 18, 300), w(0.2), 25, 5, 1080, L)}
<path fill="url(#air)" d="M0 ${laut}H${L}V${T}H0Z"/>${s.pantul ? pantulan(s.pantul, laut + 5, 268, p.cahaya, 31) : ""}${riak(laut + 6, 280, p.langit[0], 44, 0.38)}
${layar(832, 180, 0.8)}${layar(872, 184, 1.1)}${layar(1190, 184, 1)}${layar(470, 186, 1.1)}
${s.gelap ? `<linearGradient id="sorot" x1="0" x2="1" y1="0" y2="0"><stop stop-color="#ffeeb0" stop-opacity=".62"/><stop offset="1" stop-color="#ffeeb0" stop-opacity="0"/></linearGradient><path fill="url(#sorot)" d="M690 89 1090 34V142Z"/>` : ""}
<path fill="${w(0.88)}" d="M560 236C590 214 628 206 662 204 700 202 742 210 776 232L800 246H540Z"/><path fill="${w(0.7)}" d="M612 211c22-7 72-10 104-2l-18 9c-28-5-62-5-86-7Z"/>
<linearGradient id="menara" x1="0" x2="1" y1="0" y2="0"><stop stop-color="${cat("#ffffff")}"/><stop offset="1" stop-color="${cat("#b9cdd6")}"/></linearGradient>
<path fill="url(#menara)" d="M664 208 672 104h22l8 104Z"/><path fill="${cat("#d8574f")}" d="M670.300 126h25.400l1.500 20h-28.500ZM666.900 170h32.200l1.600 21h-35.400Z"/><path fill="${w(0.85)}" d="M667 99h32v6h-32ZM671 82h24l-12-13Z"/><path fill="${s.gelap ? "#fff0b8" : cat("#ffe9a8")}" d="M674 82h18v17h-18Z"/><path stroke="${w(0.85)}" stroke-width="1.500" d="M683 82v17"/><path fill="${w(0.8)}" d="M680 196h7v12h-7ZM680 152h6v8h-6Z"/>
<path fill="${cat("#f4efe2")}" d="M712 196h24v14h-24Z"/><path fill="${cat("#c65f4a")}" d="M708 197l16-10 16 10Z"/>${s.gelap ? lampu("lm1", 683, 90, 34, "#ffedb0") + jendela([[721, 200]], "#ffdf94") : ""}
${perahu(916, 226, 1, "#2f7fb5", "#ffd057")}${perahu(1130, 214, 0.8, "#3b9c74", "#fff3d6")}${perahu(420, 232, 0.9, "#d8574f", "#ffd057")}
${isi(bukit(262, 4, 40, 210), w(0.8))}<path fill="none" stroke="${p.langit[0]}" stroke-opacity=".5" stroke-width="1.600" d="${kurva(jangkau(0, L, 26).map(x => [x, bukit(262, 4, 40, 210)(x)]))}"/>
${isi(depan, w(1))}${!s.burung ? "" : kawanan([[776, 96, 1], [798, 86, 0.8], [820, 100, 0.7], [1040, 70, 0.9]], w(0.55))}`;
  },

  pantaiSelatan: s => {
    const { w, p } = s, laut = 160, busa = campur("#ffffff", w(0.4), s.gelap ? 0.6 : s.hujan ? 0.3 : 0.08), pasir = campur(p.langit[1], w(0.62), 0.42);
    const tebing = (id, d, t, t2) => `<linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop stop-color="${w(t)}"/><stop offset="1" stop-color="${w(t2)}"/></linearGradient><path fill="url(#${id})" fill-rule="evenodd" d="${d}"/>`;
    const semak = (titik, t, benih, besar) => { const r = acak(benih), y = x => { const i = Math.max(1, titik.findIndex(q => q[0] >= x)), [a, c] = [titik[i - 1], titik[i]]; return a[1] + (c[1] - a[1]) * (x - a[0]) / (c[0] - a[0]); };
      let x = titik[0][0], d = `M${x} ${titik[0][1] + 8}V${titik[0][1]}`; const akhir = titik.at(-1)[0];
      while (x < akhir) { const l = Math.min(besar * (0.7 + r() * 0.9), akhir - x + 0.1); d += `a${n(l * 0.55)} ${n(l * 0.6)} 0 0 1 ${n(l)} ${n(y(Math.min(akhir, x + l)) - y(x))}`; x += l; }
      return `<path fill="${w(t)}" d="${d}l-2 9L${titik.toReversed().map(([a, c]) => `${a} ${c + 7}`).join("L")}Z"/>`; };
    const garisBusa = (f, tebal, putus, o) => `<path fill="none" stroke="${busa}" stroke-width="${tebal}" stroke-linecap="round" stroke-dasharray="${putus}" opacity="${o}" d="${kurva(jangkau(0, L, 24).map(x => [x, f(x)]))}"/>`;
    const buih = daftar => `<path fill="${busa}" opacity=".9" d="${daftar.map(([x, y, l]) => `M${x} ${y}a${l * 0.14} ${l * 0.12} 0 0 1 ${l * 0.24} ${-l * 0.05}a${l * 0.16} ${l * 0.16} 0 0 1 ${l * 0.3} ${l * 0.01}a${l * 0.13} ${l * 0.1} 0 0 1 ${l * 0.24} ${l * 0.05}q${-l * 0.4} ${l * 0.05} ${-l * 0.78} ${-l * 0.01}Z`).join("")}"/>`;
    const jauh = [[0, 92], [160, 84], [330, 98], [470, 104], [560, 122], [640, 146]], tengah = [[520, 150], [560, 126], [604, 112], [650, 107], [694, 112], [722, 124]], menara = [[904, 146], [918, 134], [936, 130], [952, 137]], kanan = [[1120, 156], [1180, 122], [1300, 108], [1460, 96], [1600, 90]];
    return `<linearGradient id="air" x1="0" x2="0" y1="0" y2="1"><stop stop-color="${campur(p.langit[1], p.lapis[0], 0.45)}"/><stop offset=".42" stop-color="${w(0.44)}"/><stop offset=".78" stop-color="${campur(w(0.4), pasir, 0.5)}"/></linearGradient>
${tebing("t1", "M0 300V92C120 82 260 92 380 100 480 106 560 118 620 138 646 148 664 156 676 161V300Z", 0.26, 0.12)}${semak(jauh, 0.32, 8, 11)}
<path fill="url(#air)" d="M0 ${laut}H${L}V${T}H0Z"/>${s.pantul ? pantulan(s.pantul, laut + 5, 262, p.cahaya, 13, 24) : ""}${riak(laut + 5, 206, p.langit[0], 21, 0.42)}
${tebing("t4", "M900 212C904 196 899 184 904 172 900 160 904 150 910 142 922 132 940 130 950 138 958 148 955 160 960 172 957 186 964 198 966 212Z", 0.42, 0.3)}${semak(menara, 0.5, 23, 7)}
${tebing("t3", "M1106 300V214C1112 196 1106 184 1114 170 1116 158 1130 146 1160 130 1240 108 1420 98 1600 88V300Z", 0.5, 0.36)}${semak(kanan, 0.58, 5, 12)}
${tebing("t2", "M480 300V176C492 158 512 146 534 138 566 120 612 108 652 106 690 107 716 114 728 128 738 142 733 154 739 166 735 178 742 188 740 198 746 208 744 216 749 224H480ZM676 224C672 208 672 192 680 182 688 174 700 176 706 186 712 198 711 212 713 224Z", 0.6, 0.44)}${semak(tengah, 0.7, 14, 9)}
<path fill="${w(0.72)}" opacity=".35" d="M566 134c5 26-5 44 4 88h-13c-5-34 3-60 0-86ZM618 122c7 30-2 58 6 100h-11c-7-42 1-68-4-98ZM652 118c5 22 0 38 5 58h-7c-4-20 0-36-3-58Z"/>
${buih([[668, 226, 50], [726, 227, 46], [894, 214, 42], [936, 215, 40], [560, 226, 70], [1098, 218, 56]])}
${garisBusa(bukit(219, 2, 61, 260), 1.6, "46 16 90 26 30 20", 0.75)}${garisBusa(bukit(233, 3, 28, 240), 2.4, "120 18 60 30 160 22", 0.85)}${garisBusa(bukit(237, 3, 28, 240), 1.2, "70 26 34 18", 0.6)}
<path fill="${pasir}" d="${kurva(jangkau(0, L, 32).map(x => [x, bukit(251, 3, 51, 300)(x)]))}V${T}H0Z"/>${garisBusa(bukit(251, 3, 51, 300), 3.4, "none", 0.95)}
<g fill="${w(0.95)}"><path d="M744 268C756 275 772 278 794 278H852C872 278 886 272 896 259 880 266 864 268 846 268H796C776 268 760 269 744 268Z"/><path fill="none" stroke="${w(0.95)}" stroke-width="2.400" stroke-linecap="round" d="M786 268C782 248 762 252 756 281M850 268C852 248 870 250 878 281M744 283H892M812 268V222M812 226 846 262"/></g><path fill="${s.gelap ? w(0.55) : campur("#ef7d4f", w(0.5), s.hujan ? 0.45 : 0.1)}" d="M814 224C834 232 846 246 850 263L816 258Z"/>
${isi(bukit(282, 4, 88, 420), w(1))}<path fill="${w(1)}" d="${kelapa(966, 288, 134, -0.13)}${kelapa(996, 290, 96, 0.08)}${kelapa(1240, 288, 120, 0.12)}${kelapa(410, 288, 124, 0.1)}${kelapa(376, 290, 88, -0.12)}
${[622, 640, 652, 1180, 1200, 460, 480].map((x, i) => jangkau(-72, 72, 18).map(a => { const q = a * Math.PI / 180, h = 25 + (i * 5 + a + 72) % 9; return `M${x - 1.8} 287Q${n(x + Math.sin(q) * h * 0.4)} ${n(287 - h * 0.8)} ${n(x + Math.sin(q) * h)} ${n(287 - Math.cos(q) * h * 0.9)}Q${n(x + Math.sin(q) * h * 0.5)} ${n(287 - h * 0.45)} ${x + 1.8} 287Z`; }).join("")).join("")}"/>
${!s.burung ? "" : kawanan([[790, 88, 1.1], [816, 78, 0.9], [834, 92, 0.8]], w(0.6))}`;
  },

  kota: s => {
    const { w, p } = s, depan = bukit(284, 2, 40, 500);
    const kampung = (y, t, benih, k, a = 0, b = L) => { const r = acak(benih); let x = a, d = `M${a} ${T}`; const nyala = [];
      while (x < b) { const l = k * (20 + r() * 18), h = k * (9 + r() * 7), g = r(), dasar = y + r() * 3;
        if (g < 0.24) d += `V${n(dasar - h * 0.6)}a${n(l * 0.5)} ${n(l * 0.5)} 0 0 1 ${n(l)} 0`;                                                      // pohon
        else if (g < 0.62) d += `V${n(dasar - h)}l${n(-3 * k)} 0l${n(l * 0.28)} ${n(-h * 0.85)}h${n(l * 0.44 + 6 * k)}l${n(l * 0.28)} ${n(h * 0.85)}h${n(-3 * k)}`;   // limasan
        else if (g < 0.92) d += `V${n(dasar - h)}l${n(-3 * k)} 0l${n(l / 2 + 3 * k)} ${n(-h * 0.8)}l${n(l / 2 + 3 * k)} ${n(h * 0.8)}h${n(-3 * k)}`;             // pelana
        else d += `V${n(dasar - h * 2.4)}h${n(l * 0.6)}v${n(h)}h${n(l * 0.4)}`;                                                                       // bangunan
        if (g >= 0.24 && r() < 0.7) nyala.push([n(x + l * 0.28), n(dasar - h * 0.72), n(2.6 * k), n(3.4 * k)]);
        x += l; }
      return `<path fill="${w(t)}" d="${d}V${T}Z"/>` + (s.gelap ? jendela(nyala, t > 0.55 ? "#ffd982" : campur("#ffd982", w(t), 0.4)) : ""); };
    const joglo = (x, y, k) => { const X = a => n(x + a * k), Y = a => n(y + a * k);
      return (s.gelap ? `<linearGradient id="hangat" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#ffd582" stop-opacity=".95"/><stop offset="1" stop-color="#e88b4a" stop-opacity=".55"/></linearGradient><path fill="url(#hangat)" d="M${X(-74)} ${Y(-34)}H${X(74)}V${Y(-4)}H${X(-74)}Z"/>` : `<path fill="${w(0.6)}" d="M${X(-74)} ${Y(-34)}H${X(74)}V${Y(-4)}H${X(-74)}Z"/>`) +
        `<path fill="${w(0.97)}" d="M${X(-104)} ${Y(-28)}C${X(-80)} ${Y(-38)} ${X(-60)} ${Y(-46)} ${X(-46)} ${Y(-56)}C${X(-38)} ${Y(-66)} ${X(-32)} ${Y(-78)} ${X(-27)} ${Y(-92)}L${X(-30)} ${Y(-99)}L${X(-22)} ${Y(-95)}H${X(22)}L${X(30)} ${Y(-99)}L${X(27)} ${Y(-92)}C${X(32)} ${Y(-78)} ${X(38)} ${Y(-66)} ${X(46)} ${Y(-56)}C${X(60)} ${Y(-46)} ${X(80)} ${Y(-38)} ${X(104)} ${Y(-28)}ZM${X(-88)} ${Y(-4)}H${X(88)}V${Y(4)}H${X(-88)}ZM${X(-96)} ${Y(3)}H${X(96)}V${Y(12)}H${X(-96)}Z"/>` +
        `<path stroke="${w(0.97)}" stroke-width="${n(3.4 * k)}" d="${[-78, -47, -17, 17, 47, 78].map(a => `M${X(a)} ${Y(-32)}V${Y(-2)}`).join("")}"/><path stroke="${w(0.74)}" stroke-width="1.200" fill="none" d="M${X(-46)} ${Y(-56)}H${X(46)}"/>`; };
    const beringin = (x, y, k, t) => { const g = [[0, -74, 34], [-32, -62, 27], [33, -60, 28], [-54, -46, 21], [56, -44, 21], [-18, -92, 23], [20, -92, 22], [-2, -52, 34]];
      return `<path fill="${w(t)}" d="${g.map(([a, b, r]) => `M${n(x + (a - r) * k)} ${n(y + b * k)}a${n(r * k)} ${n(r * k)} 0 1 0 ${n(2 * r * k)} 0a${n(r * k)} ${n(r * k)} 0 1 0 ${n(-2 * r * k)} 0Z`).join("")}M${n(x - 11 * k)} ${y + 4}C${n(x - 5 * k)} ${n(y - 18 * k)} ${n(x - 8 * k)} ${n(y - 34 * k)} ${n(x - 12 * k)} ${n(y - 44 * k)}H${n(x + 12 * k)}C${n(x + 7 * k)} ${n(y - 30 * k)} ${n(x + 6 * k)} ${n(y - 18 * k)} ${n(x + 12 * k)} ${y + 4}Z"/><path stroke="${w(t)}" stroke-width="1.300" d="${[-46, -36, -27, 26, 38, 48].map((a, i) => `M${n(x + a * k)} ${n(y - 40 * k)}v${n((14 + i * 5 % 13) * k)}`).join("")}"/><path fill="${w(t - 0.2)}" opacity=".5" d="${[[-34, -72, 13], [6, -96, 13], [30, -72, 14], [-8, -72, 15]].map(([a, b, r]) => `M${n(x + (a - r) * k)} ${n(y + b * k)}a${n(r * k)} ${n(r * k)} 0 0 1 ${n(2 * r * k)} 0q${n(-r * k)} ${n(-r * 0.5 * k)} ${n(-2 * r * k)} 0Z`).join("")}"/>`; };
    const tiang = (x, i) => `<path stroke="${w(1)}" stroke-width="2.200" stroke-linecap="round" fill="none" d="M${x} 288V236M${x - 8} 240q8 -9 16 0"/><path fill="${s.gelap ? "#fff0b8" : w(0.5)}" d="M${x - 11} 241h6l-1 7h-4ZM${x + 5} 241h6l-1 7h-4ZM${x - 3} 226h6l-1 9h-4Z"/>` + (s.gelap ? lampu("lp" + i, x, 238, 26, "#ffdf94") : "");
    return `${isi(bukit(186, 9, 6, 300), w(0.1))}${gunung("g1", { x: 872, dasar: 214, tinggi: 168, lebar: 330, benih: 4 }, w(0.34), w(0.05))}${gunung("g2", { x: 650, dasar: 214, tinggi: 108, lebar: 320, benih: 9, kawah: 0.06 }, w(0.2), w(0.02))}${gunung("g3", { x: 1380, dasar: 214, tinggi: 110, lebar: 380, benih: 19, kawah: 0.05 }, w(0.22), w(0.02))}
${kabutTipis("k1", 168, 50, p.langit[0], 0.6)}${kampung(218, 0.42, 7, 0.75)}${kabutTipis("k2", 200, 26, p.langit[0], 0.25)}${kampung(238, 0.6, 29, 1)}
${isi(bukit(250, 2, 17, 500), campur(p.sawah[2], w(0.8), 0.35))}
${beringin(660, 276, 0.92, 0.9)}${beringin(1040, 274, 1, 0.9)}${beringin(1290, 276, 0.8, 0.86)}${beringin(330, 276, 0.95, 0.88)}
${joglo(856, 268, 0.92)}${isi(depan, w(1))}${[752, 962, 1170, 500, 200, 1420].map(tiang).join("")}
${!s.burung ? "" : kawanan([[742, 108, 1], [764, 98, 0.8], [786, 112, 0.7]], w(0.7))}`;
  },

  borobudur: s => {
    const { w, p } = s;
    const stupa = (x, y, h, t, id) => { const l = h * 0.46, X = a => n(x + a * l), Y = a => n(y - a * h), r = [];
      for (let i = 0; i < 4; i++) for (let j = -3; j <= 3; j++) { const q = 0.2 + i * 0.095, lebar = 0.66 - i * 0.075, a = (j + (i % 2 ? 0.5 : 0)) / 3.6 * lebar; if (Math.abs(a) < lebar - 0.08) r.push(`M${X(a)} ${Y(q + 0.036)}l${n(l * 0.065)} ${n(h * 0.036)}l${n(-l * 0.065)} ${n(h * 0.036)}l${n(-l * 0.065)} ${n(-h * 0.036)}Z`); }
      return `<linearGradient id="${id}" x1="0" x2="1" y1="0" y2="0"><stop stop-color="${w(t - 0.16)}"/><stop offset=".6" stop-color="${w(t)}"/></linearGradient><path fill="url(#${id})" d="M${X(-1)} ${n(y)}V${Y(0.05)}H${X(-0.9)}V${Y(0.1)}H${X(-0.8)}V${Y(0.145)}C${X(-0.86)} ${Y(0.36)} ${X(-0.72)} ${Y(0.55)} ${X(-0.26)} ${Y(0.61)}H${X(-0.24)}V${Y(0.69)}H${X(-0.13)}L${X(-0.05)} ${Y(1)}H${X(0.05)}L${X(0.13)} ${Y(0.69)}H${X(0.24)}V${Y(0.61)}H${X(0.26)}C${X(0.72)} ${Y(0.55)} ${X(0.86)} ${Y(0.36)} ${X(0.8)} ${Y(0.145)}V${Y(0.1)}H${X(0.9)}V${Y(0.05)}H${X(1)}V${n(y)}Z"/><path fill="${s.gelap ? "#ffd98a" : p.langit[1]}" opacity="${s.gelap ? 0.5 : 0.42}" d="${r.join("")}"/>`; };
    const batu = (y, t, a, b) => `<path fill="${w(t)}" d="M${a} ${y}H${b}V${T}H${a}Z"/><path stroke="${w(t - 0.22)}" stroke-width="1.300" d="M${a} ${y + 5}H${b}M${jangkau(a + 14, b, 28).map(x => `${x} ${y + 5}v7`).join("M")}"/>`;
    const a = bukit(206, 4, 24, 330), b = bukit(238, 5, 45, 300), r = acak(9);
    return `${isi(bukit(184, 12, 3, 260), w(0.12))}${gunung("g1", { x: 730, dasar: 212, tinggi: 150, lebar: 290, benih: 4 }, w(0.32), w(0.04))}${gunung("g2", { x: 590, dasar: 212, tinggi: 118, lebar: 280, benih: 9, kawah: 0.06 }, w(0.22), w(0.02))}${gunung("g3", { x: 1250, dasar: 214, tinggi: 150, lebar: 330, benih: 14, kawah: 0.045 }, w(0.28), w(0.03))}${gunung("g4", { x: 1420, dasar: 214, tinggi: 130, lebar: 300, benih: 22, kawah: 0.04 }, w(0.2), w(0.02))}
${lautanAwan("m1", 188, campur(p.langit[0], p.awan[0], 0.5), 16, 22, 46)}${hutan(a, w(0.46), 13, 8)}<path fill="${w(0.46)}" d="${jangkau(30, L, 74).map(x => kelapa(n(x + r() * 40), n(a(x) + 6), 24 + r() * 12, r() * 0.3 - 0.15)).join("")}"/>
${lautanAwan("m2", 226, campur(p.langit[1], p.awan[0], 0.5), 5, 14, 32)}${hutan(b, w(0.64), 31, 10)}
${batu(262, 0.72, 0, L)}${stupa(646, 262, 58, 0.72, "s1")}${stupa(714, 262, 58, 0.72, "s2")}${stupa(782, 262, 58, 0.72, "s3")}${stupa(1010, 262, 58, 0.72, "s4")}${stupa(1080, 262, 58, 0.72, "s5")}${stupa(1150, 262, 58, 0.72, "s6")}${stupa(576, 262, 58, 0.72, "s7")}${stupa(500, 262, 58, 0.72, "s8")}
${batu(280, 1, 0, L)}${stupa(900, 281, 150, 0.95, "s9")}${stupa(1260, 281, 104, 0.95, "s10")}${stupa(380, 281, 104, 0.95, "s11")}`;
  },

  prambanan: s => {
    const { w, p } = s, depan = bukit(280, 4, 40, 480);
    const candi = (x, y, h, t, id) => { const l = h * 0.3, tingkat = [[1, 0.06], [0.84, 0.1], [0.72, 0.22], [0.76, 0.035], [0.62, 0.095], [0.56, 0.03], [0.46, 0.085], [0.41, 0.026], [0.32, 0.075], [0.27, 0.022], [0.19, 0.06]];
      let q = 0; const kiri = [], ratna = [];
      for (const [a, b] of tingkat) { kiri.push([a, q], [a * 0.985, q + b]); q += b; if (b > 0.05 && q > 0.36) for (const u of [-0.94, -0.6, -0.3, 0, 0.3, 0.6, 0.94]) ratna.push([u * a, q - b, b * 0.92]); }
      const X = a => n(x + a * l), Y = a => n(y - a * h);
      const siluet = [...kiri.map(([a, b]) => `${X(-a)} ${Y(b)}`), `${X(-0.12)} ${Y(q)}`, `${X(-0.13)} ${Y(q + 0.05)}`, `${X(0)} ${Y(1)}`, `${X(0.13)} ${Y(q + 0.05)}`, `${X(0.12)} ${Y(q)}`, ...kiri.toReversed().map(([a, b]) => `${X(a)} ${Y(b)}`)];
      return `<linearGradient id="${id}" x1="0" x2="1" y1="0" y2="0"><stop offset=".1" stop-color="${w(t - 0.2)}"/><stop offset=".62" stop-color="${w(t)}"/></linearGradient><path fill="url(#${id})" d="M${siluet.join("L")}Z${ratna.map(([a, b, c]) => `M${X(a - 0.055)} ${Y(b)}q${n(-l * 0.02)} ${n(-h * c * 0.7)} ${n(l * 0.055)} ${n(-h * c * 1.25)}q${n(l * 0.075)} ${n(h * c * 0.55)} ${n(l * 0.055)} ${n(h * c * 1.25)}Z`).join("")}"/>
<path fill="${w(t - 0.34)}" opacity=".45" d="${ratna.filter(([a]) => a < 0.02).map(([a, b, c]) => `M${X(a - 0.02)} ${Y(b)}v${n(-h * c * 0.8)}h${n(l * 0.035)}v${n(h * c * 0.8)}Z`).join("")}M${X(-0.72)} ${Y(0.2)}H${X(0.1)}V${Y(0.212)}H${X(-0.72)}Z"/><path fill="${s.gelap ? "#ffcf7a" : w(1)}" d="M${X(-0.14)} ${Y(0.06)}V${Y(0.2)}Q${X(0)} ${Y(0.26)} ${X(0.14)} ${Y(0.2)}V${Y(0.06)}Z"/>`; };
    return `${isi(bukit(186, 10, 3, 280), w(0.1))}${gunung("g1", { x: 660, dasar: 220, tinggi: 176, lebar: 310, benih: 4 }, w(0.3), w(0.04))}${gunung("g2", { x: 1300, dasar: 218, tinggi: 120, lebar: 380, benih: 9, kawah: 0.06 }, w(0.22), w(0.02))}
${kabutTipis("k1", 170, 54, p.langit[0], 0.7)}${hutan(bukit(222, 5, 11, 300), w(0.46), 5, 9)}${kabutTipis("k2", 212, 30, p.langit[0], 0.3)}${hutan(bukit(240, 4, 27, 300), w(0.62), 37, 11)}
${candi(778, 270, 122, 0.8, "c1")}${candi(972, 270, 122, 0.8, "c2")}${candi(722, 272, 58, 0.86, "c4")}${candi(1032, 272, 58, 0.86, "c5")}${candi(1180, 270, 100, 0.76, "c6")}${candi(470, 270, 100, 0.76, "c7")}${candi(874, 276, 196, 0.93, "c3")}
${isi(depan, w(1))}${hutan(bukit(284, 2, 9, 200), w(1), 3, 9, 0, 660)}${hutan(bukit(284, 2, 9, 200), w(1), 8, 9, 1060, L)}
${!s.burung ? "" : kawanan([[772, 82, 1], [752, 94, 0.8], [936, 66, 0.8]], w(0.7))}`;
  },
};

/** Matahari dengan lingkar cahaya. */
const mentari = (x, y, r, warna, kuat) => `<radialGradient id="hl"><stop stop-color="${warna}" stop-opacity="${n(0.8 * kuat)}"/><stop offset=".3" stop-color="${warna}" stop-opacity="${n(0.4 * kuat)}"/><stop offset="1" stop-color="${warna}" stop-opacity="0"/></radialGradient>
<circle cx="${x}" cy="${n(y)}" r="${n(r * 4.6)}" fill="url(#hl)"/><circle cx="${x}" cy="${n(y)}" r="${n(r * 1.45)}" fill="${warna}" opacity="${n(0.16 * kuat)}"/><circle cx="${x}" cy="${n(y)}" r="${r}" fill="${warna}" opacity="${n(0.25 + 0.75 * kuat)}"/>`;

/** Bulan menurut fasenya. Di dekat khatulistiwa sabitnya tampak rebah, jadi digambar miring. */
function rembulan(x, y, r, { fase, warna, langit, kuat }) {
  const terang = (1 - Math.cos(2 * Math.PI * fase)) / 2, tumbuh = fase < 0.5, k = Math.cos(2 * Math.PI * fase) * r;
  const sabit = `M0 ${-r}A${r} ${r} 0 0 ${tumbuh ? 1 : 0} 0 ${r}A${n(Math.abs(k))} ${r} 0 0 ${(k > 0) === tumbuh ? 0 : 1} 0 ${-r}Z`;
  return `<radialGradient id="hb"><stop offset=".15" stop-color="${warna}" stop-opacity="${n(0.6 * kuat)}"/><stop offset="1" stop-color="${warna}" stop-opacity="0"/></radialGradient><circle cx="${x}" cy="${y}" r="${n(r * (2.4 + 1.6 * terang))}" fill="url(#hb)"/>
<g transform="translate(${x} ${y}) rotate(${tumbuh ? 48 : -48})" opacity="${n(0.35 + 0.65 * kuat)}"><circle r="${r}" fill="${campur(langit, warna, 0.16)}"/><path fill="${warna}" d="${sabit}"/>${terang > 0.75 ? `<g fill="${langit}" opacity=".13"><circle cx="${-r * 0.3}" cy="${-r * 0.28}" r="${r * 0.26}"/><circle cx="${r * 0.3}" cy="${r * 0.1}" r="${r * 0.19}"/><circle cx="${-r * 0.16}" cy="${r * 0.42}" r="${r * 0.15}"/></g>` : ""}</g>`;
}

function rintik(jumlah, [x0, x1, y0, y1], warna, benih, o) {
  const r = acak(benih);
  return `<path stroke="${warna}" stroke-opacity="${o}" stroke-width="1.400" stroke-linecap="round" d="${Array.from({ length: jumlah }, () => { const l = 9 + r() * 11; return `M${n(x0 + r() * (x1 - x0))} ${n(y0 + r() * (y1 - y0))}l${n(-l * 0.3)} ${n(l)}`; }).join("")}"/>`;
}

/** Letak matahari saat rendah: tempat terbaik di tiap adegan. */
const RENDAH = { sawah: [768, 122, 36], dataranTinggi: [800, 118, 36], pantaiUtara: [858, 126, 33], pantaiSelatan: [840, 120, 36],
                 kota: [752, 112, 34], borobudur: [900, 128, 48], prambanan: [874, 96, 46] };

/** Isi SVG pemandangan (1600 x 300, boleh meluap ke atas) untuk suasana dari suasana.js. */
export function gambarPemandangan(adegan, su) {
  const p = su.palet, basah = su.hujan >= 0.1, rendah = su.matahari > 0 && su.tinggi < 14, [x, y, r] = RENDAH[adegan];
  const s = { p, gelap: su.gelap, hujan: basah, w: t => deret(p.lapis, t), burung: !su.gelap && !basah, balon: !basah && su.tinggi > -4,
              pantul: rendah ? x : su.bulan > 0.3 ? 884 : 0 };
  return (rendah ? mentari(x, Math.max(r + 52, y + (3 - su.tinggi) * 5), r, p.cahaya, su.matahari) : "") + ADEGAN[adegan](s) + (basah ? rintik(su.hujan >= 1 ? 520 : 300, [0, L, -90, 280], p.awan[0], 7, 0.42) : "");
}

/** Langit di kanan atas (390 x 260): matahari tinggi, bulan, bintang, dan awan sesuai tutupannya. */
export function gambarLangit(su) {
  const p = su.palet, basah = su.hujan >= 0.1, r = acak(29), langit = p.langit[4], tebal = basah || su.awan >= 90;
  const gumpal = (i, x, y, s, a, b, o) => `<linearGradient id="aw${i}" x1="0" x2="0" y1="0" y2="1"><stop offset=".15" stop-color="${a}" stop-opacity="${o}"/><stop offset="1" stop-color="${b}" stop-opacity="${n(o * 0.55)}"/></linearGradient>${awan(x, y, s, `url(#aw${i})`)}`;
  const [t, b] = p.awan, gelapkan = c => campur(c, langit, basah ? 0.52 : 0.4);
  const bintang = su.bintang <= 0.05 ? "" : `<g fill="#fff" opacity="${n(su.bintang)}">${Array.from({ length: 52 }, () => { const x = r() * 390, y = r() * 250; return x < 215 && y > 48 ? "" : `<circle cx="${n(x)}" cy="${n(y)}" r="${n(0.5 + r() ** 3 * 1.2)}" opacity="${n(0.35 + r() * 0.65)}"/>`; }).join("")}</g>`;
  return bintang + (su.matahari > 0 && su.tinggi >= 14 ? mentari(302, 92, 33, p.cahaya, su.matahari) : "") + (su.bulan > 0 ? rembulan(306, 94, 25, { fase: su.fase, warna: p.cahaya, langit: p.langit[3], kuat: su.bulan }) : "") +
    (su.awan < 15 && !basah ? "" : tebal ? gumpal(1, 206, 58, 1.75, gelapkan(b), gelapkan(b), 0.9) + gumpal(2, 288, 84, 1.7, gelapkan(t), gelapkan(b), 0.85) + gumpal(3, 236, 112, 1.25, gelapkan(t), gelapkan(b), 0.95)
      : su.awan < 60 ? gumpal(1, 226, 96, 0.82, t, b, 0.95) + gumpal(2, 312, 112, 0.9, t, b, 0.9) : gumpal(1, 220, 74, 1.25, t, b, 0.85) + gumpal(2, 296, 98, 1.3, t, b, 0.9) + gumpal(3, 252, 126, 0.8, t, b, 0.8)) +
    (basah ? rintik(su.hujan >= 1 ? 40 : 22, [222, 392, 164, 236], p.awan[0], 11, 0.55) : "");
}

/** Tepi atas pita keterangan: punggung bukit dengan semak kecil. */
export function gambarTepi(warna, garis, benih) {
  const f = bukit(16, 6, benih, 520);
  return hutan(f, warna, benih + 2, 9) + `<path fill="none" stroke="${garis}" stroke-opacity=".28" stroke-width="1.300" d="${kurva(jangkau(0, L, 40).map(x => [x, f(x) + 6]))}"/>`;
}
export const NAMA_ADEGAN = Object.keys(ADEGAN);
