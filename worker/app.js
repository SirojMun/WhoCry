// Worker aplikasi: meneruskan data prediksi dan memeriksa peringatan BMKG. Alamat lain (berkas web) dijawab null,
// supaya dilayani pemanggilnya. Hanya memakai Request dan Response standar, jadi server lokal (app/vite.config.js)
// menjalankan kode yang sama dengan Cloudflare.
import { activeAlerts, prepare } from "./peringatan.js";

const BERKAS = /^\/data\/((?:wilayah\/|akurasi\/)\d\d\.\d\d|peta|angin|akurasi)\.json$/;
const MENIT = 6e4;

const inti = etag => etag.trim().replace(/^W\//, "");
/** Balasan JSON; 304 tanpa isi bila ponsel sudah punya versi yang sama. */
function balas(request, isi, etag) {
  const headers = { "content-type": "application/json; charset=utf-8", "cache-control": "private, no-cache", ...(etag && { etag }) };
  const sama = etag && request.headers.get("if-none-match")?.split(",").some(e => inti(e) === inti(etag));
  return new Response(sama ? null : isi, { status: sama ? 304 : 200, headers });
}

/**
 * ambil(nama): Response berkas dari branch data-live, misalnya "wilayah/33.74.json" (penyimpanan 5 menit diatur di sana).
 * batas(): GeoJSON batas wilayah. get dan jam hanya diganti saat pengujian.
 */
export function aplikasi({ ambil, batas, get, jam = () => new Date() }) {
  let wilayah, hasil;
  const peringatan = () => {                                       // BMKG ditanya paling sering 5 menit sekali; bila gagal, 1 menit
    const kini = jam();
    if (hasil && kini < hasil.sampai) return hasil.isi;
    const isi = (async () => activeAlerts(wilayah ??= prepare(await batas()), { get, now: kini }))();
    hasil = { isi, sampai: +kini + 5 * MENIT };
    isi.then(x => { if (!x.lengkap) hasil.sampai = +kini + MENIT; }, () => { hasil = null; });
    return isi;
  };
  return async request => {
    const { pathname } = new URL(request.url), nama = pathname.match(BERKAS)?.[1];
    if (!nama && pathname !== "/peringatan.json" && !pathname.startsWith("/data/")) return null;
    if (request.method !== "GET") return new Response(null, { status: 405 });
    if (pathname === "/peringatan.json") return balas(request, JSON.stringify(await peringatan()));
    const r = nama && await ambil(`${nama}.json`);
    if (!r?.ok) return new Response(null, { status: !r || r.status === 404 ? 404 : 502 });
    return balas(request, r.body, r.headers.get("etag"));
  };
}
