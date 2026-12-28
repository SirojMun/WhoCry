// Peringatan dini cuaca BMKG untuk Jawa Tengah dan DIY. Dipakai Worker aplikasi, Worker bot, dan server lokal.
// Teks resminya diteruskan apa adanya. Bila BMKG tidak terjangkau, `lengkap` bernilai false: pemakai harus
// menampilkannya sebagai "belum bisa diperiksa", bukan "tidak ada peringatan".

export const FEED = "https://www.bmkg.go.id/alerts/nowcast/id";
const PROVINCES = [[/Jawa Tengah/i, "33."], [/Yogyakarta|\bDIY\b/i, "34."]];
const LINES = 16;         // garis uji per bentuk untuk mengukur luas; Worker gratis dibatasi 10 ms CPU per panggilan
const MIN_SHARE = 0.15;   // bagian yang tumpang tindih agar suatu wilayah dianggap terdampak

// ---------- XML (Worker tidak punya DOMParser) ----------

const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" };
const decode = s => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>|&(?:#(\d+)|#x([\da-f]+)|(\w+));/gi, (m, cdata, dec, hex, name) =>
  cdata ?? (dec || hex ? String.fromCodePoint(dec ? +dec : parseInt(hex, 16)) : ENTITIES[name] ?? m)).trim();
const all = (xml, tag) => [...xml.matchAll(new RegExp(`<${tag}(?:\\s[^>]*)?>([\\s\\S]*?)</${tag}>`, "g"))].map(m => m[1]);
const first = (xml, tag) => decode(all(xml, tag)[0] ?? "");
const iso = d => d.toISOString().slice(0, 16) + "Z";

// ---------- Mencocokkan poligon peringatan dengan kabupaten/kota ----------

/** Titik potong bentuk dengan garis mendatar di y, berurutan: masuk, keluar, masuk, … Semua cincin dihitung bersama
 *  (genap-ganjil), jadi lubang dan bagian terpisah ikut terbaca. */
function cuts(y, rings) {
  const xs = [];
  for (const ring of rings) for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i], b = ring[j];
    if (a[1] > y !== b[1] > y) xs.push((b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]);
  }
  return xs.sort((p, q) => p - q);
}

function area(rings) {
  const pts = rings.flat(), xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const box = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const lines = Array.from({ length: LINES }, (_, i) => box[2] + (i + 0.5) / LINES * (box[3] - box[2]));
  return { rings, box, lines: lines.map(y => [y, cuts(y, rings)]) };
}

/** Bagian luas a yang berada di dalam b. */
function share(a, b) {
  let own = 0, both = 0;
  for (const [y, p] of a.lines) {
    const q = cuts(y, b.rings);
    for (let i = 0; i < p.length; i += 2) {
      own += p[i + 1] - p[i];
      for (let j = 0; j < q.length; j += 2) both += Math.max(0, Math.min(p[i + 1], q[j + 1]) - Math.max(p[i], q[j]));
    }
  }
  return own && both / own;
}

const touch = (a, b) => a.box[0] <= b.box[1] && b.box[0] <= a.box[1] && a.box[2] <= b.box[3] && b.box[2] <= a.box[3];
const distance = ({ box: [x0, x1, y0, y1] }, b) => Math.min(...b.rings.flat().map(([x, y]) => Math.hypot(x - (x0 + x1) / 2, y - (y0 + y1) / 2)));

/** GeoJSON batas wilayah -> bentuk siap pakai; cukup sekali saat Worker menyala. */
export const prepare = geojson => geojson.features.filter(f => f.properties.adm2).map(({ properties, geometry: g }) =>
  ({ code: properties.adm2, ...area(g.type === "Polygon" ? g.coordinates : g.coordinates.flat()) }));

/** Kode wilayah yang terkena. Dihitung dua arah, supaya kecamatan kecil di dalam kabupaten dan poligon besar yang
 *  menelan sebuah kota sama-sama terbaca. Tanpa poligon, seluruh provinsinya dianggap terkena. */
function affected(polygons, title, regions) {
  if (!polygons.length) return regions.filter(r => PROVINCES.some(([re, p]) => re.test(title) && r.code.startsWith(p))).map(r => r.code);
  const codes = polygons.map(ring => area([ring])).flatMap(p => {
    const hit = regions.filter(r => touch(p, r) && (share(p, r) >= MIN_SHARE || share(r, p) >= MIN_SHARE));
    return hit.length ? hit : [regions.reduce((a, b) => distance(p, b) < distance(p, a) ? b : a)];   // mis. Karimunjawa -> Jepara
  }).map(r => r.code);
  return [...new Set(codes)].sort();
}

// ---------- Berkas BMKG ----------

/** RSS seluruh Indonesia -> alamat berkas peringatan yang judulnya menyebut Jawa Tengah atau DIY. */
export function parseFeed(xml) {
  if (!/<rss[\s>]/.test(xml)) throw new Error("balasan BMKG bukan RSS");
  return all(xml, "item").filter(x => PROVINCES.some(([re]) => re.test(first(x, "title")))).map(x => first(x, "link"));
}

/** Satu berkas CAP -> peringatan siap tampil; null bila hanya uji coba atau pembatalan. */
export function parseAlert(xml, regions) {
  const infos = all(xml, "info"), info = infos.find(x => first(x, "language").startsWith("id")) ?? infos[0] ?? "";
  const title = first(info, "headline"), start = new Date(first(info, "effective") || first(xml, "sent")), end = new Date(first(info, "expires"));
  if (!title || isNaN(start) || isNaN(end)) throw new Error("isi peringatan BMKG tidak dikenali");
  if (first(xml, "status") !== "Actual" || first(xml, "msgType") === "Cancel") return null;
  const polygons = all(info, "polygon").map(decode).filter(Boolean).map(p => p.split(/\s+/).map(q => q.split(",").map(Number).reverse()));
  if (!polygons.flat().every(([x, y]) => Math.abs(x) <= 180 && Math.abs(y) <= 90)) throw new Error("poligon peringatan BMKG tidak dikenali");
  return { id: first(xml, "identifier"), judul: title, isi: first(info, "description"), mulai: iso(start), selesai: iso(end),
           gambar: /^https?:\/\//.test(first(info, "web")) ? first(info, "web") : null, wilayah: affected(polygons, title, regions) };
}

/** Semua peringatan yang masih berlaku. Tidak melempar galat; kegagalan terlihat di `lengkap`. */
export async function activeAlerts(regions, { get = fetch, now = new Date() } = {}) {
  const text = async url => {
    const r = await get(url, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error(`BMKG membalas ${r.status}`);
    return r.text();
  };
  const [feed] = await Promise.allSettled([text(FEED).then(parseFeed)]);
  const files = await Promise.allSettled((feed.value ?? []).map(async url => parseAlert(await text(url), regions)));
  const failed = [feed, ...files].filter(r => r.status === "rejected");
  failed.forEach(r => console.error(String(r.reason)));
  return { diperiksa: iso(now), lengkap: !failed.length,
           peringatan: files.flatMap(r => r.value ?? []).filter(a => new Date(a.selesai) > now) };
}
