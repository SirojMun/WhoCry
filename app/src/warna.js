// Warna suasana: satu keluarga warna untuk langit, lapisan pemandangan, dan pita keterangan di bawahnya.
// Palet di antara dua keadaan (misalnya siang menuju senja) dicampur di ruang warna OKLab.

// langit: cakrawala -> atas | lapis: jauh, tengah, dekat | sawah: petak jauh -> dekat | awan: terang, bayang
export const PALET = {
  cerah: {
    fajar: { langit: ["#ffe9c4", "#ffc2a1", "#dd8199", "#6b4f95", "#343a78"], lapis: ["#e3a3ad", "#8a5f94", "#2d2453"], sawah: ["#f0b3a4", "#a86f93", "#5a4379"], awan: ["#ffd9c7", "#d99aa9"], cahaya: "#fff6d8", pinggir: "#ffd3b0" },
    siang: { langit: ["#eef8f4", "#b4def2", "#5aa9e2", "#1c64b8", "#0d4794"], lapis: ["#a6cfe6", "#3b87a6", "#0b4550"], sawah: ["#a5d884", "#4cab74", "#176a5b"], awan: ["#ffffff", "#c5e2f3"], cahaya: "#fff6c9", pinggir: "#c9f0c0" },
    senja: { langit: ["#ffe08f", "#ff9f5e", "#df5a6c", "#7a3a86", "#33266a"], lapis: ["#d9737a", "#74386f", "#26133f"], sawah: ["#f58d62", "#a84a72", "#552a63"], awan: ["#ffb98a", "#c65a78"], cahaya: "#fff0bf", pinggir: "#ffb27a" },
    malam: { langit: ["#8d95d6", "#5568b4", "#2c3f88", "#142057", "#080d2c"], lapis: ["#5365ac", "#26356f", "#0a1236"], sawah: ["#4a63a8", "#2a4280", "#16265a"], awan: ["#4a5a9e", "#2b3874"], cahaya: "#f6f3dc", pinggir: "#7d92dc" },
  },
  mendung: {
    siang: { langit: ["#dfe8e6", "#b3c8cf", "#7698a8", "#3f647c", "#2a4a63"], lapis: ["#9ab2bb", "#4c7280", "#163641"], sawah: ["#9dbb96", "#5b8c7a", "#295a58"], awan: ["#e6edee", "#9fb5bf"], cahaya: "#f4f6ec", pinggir: "#c4d9d2" },
    malam: { langit: ["#66788f", "#485b76", "#2f415d", "#1a2942", "#0d1628"], lapis: ["#465a75", "#233449", "#0a1626"], sawah: ["#40566a", "#283d52", "#14263a"], awan: ["#4a5d78", "#2c3d56"], cahaya: "#dfe3e6", pinggir: "#7f95b0" },
  },
  hujan: {
    siang: { langit: ["#aac6c1", "#7ea5a8", "#4a7681", "#2c5160", "#1b3746"], lapis: ["#739a9d", "#355f69", "#0f2c37"], sawah: ["#7ba394", "#44746f", "#1e4a4e"], awan: ["#8fb0b3", "#4f7680"], cahaya: "#d5ebdf", pinggir: "#a9ccc5" },
    malam: { langit: ["#4c6478", "#35495f", "#22344a", "#142336", "#0a1422"], lapis: ["#364b60", "#1b2c3e", "#081320"], sawah: ["#334a5c", "#203546", "#102231"], awan: ["#3a4f65", "#213347"], cahaya: "#c9d6dc", pinggir: "#6f8aa3" },
  },
};

const angka = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const lurus = c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
const lengkung = c => c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055;

function lab(h) {
  const [r, g, b] = angka(h).map(lurus);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
          0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}

function hex([L, a, b]) {
  const [l, m, s] = [L + 0.3963377774 * a + 0.2158037573 * b, L - 0.1055613458 * a - 0.0638541728 * b, L - 0.0894841775 * a - 1.291485548 * b].map(x => x ** 3);
  return "#" + [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]
    .map(c => Math.round(255 * Math.min(1, Math.max(0, lengkung(Math.max(0, c))))).toString(16).padStart(2, "0")).join("");
}

/** Terangnya warna menurut mata, 0 (hitam) sampai 1 (putih). */
export const terangLab = h => lab(h)[0];

/** Campuran dua warna; t = 0 berarti a, t = 1 berarti b. */
export const campur = (a, b, t) => { const p = lab(a), q = lab(b); return hex(p.map((v, i) => v + (q[i] - v) * t)); };

/** Warna pada posisi t (0-1) di sepanjang deretan warna. */
export function deret(warna, t) {
  const p = Math.min(0.9999, Math.max(0, t)) * (warna.length - 1), i = Math.floor(p);
  return campur(warna[i], warna[i + 1], p - i);
}

export const campurPalet = (a, b, t) => t <= 0 ? a : t >= 1 ? b : Object.fromEntries(Object.keys(a).map(k =>
  [k, Array.isArray(a[k]) ? a[k].map((w, i) => campur(w, b[k][i], t)) : campur(a[k], b[k], t)]));

const terang = h => { const [r, g, b] = angka(h).map(lurus); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
/** Rasio kontras WCAG. */
export const kontras = (a, b) => { const [x, y] = [terang(a), terang(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
