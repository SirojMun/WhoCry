// Animasi angin di peta. Hemat baterai: paling cepat 24 gambar per detik, berhenti sendiri setelah 20 detik.
import { keTitik } from "./wilayah.js";

const LAMA = 20000, JEDA = 1000 / 24, ARAH = ["utara", "timur laut", "timur", "tenggara", "selatan", "barat daya", "barat", "barat laut"];

/** Pembaca angin pada satuan peta: (x, y) -> [u, v] km/jam, di antara titik-titik grid. */
export function medanAngin(angin, waktu) {
  const i = Math.max(0, Math.min(angin.u.length - 1, Math.round((waktu - new Date(angin.mulai)) / 36e5 / angin.langkah)));
  const { lats, lons } = angin, [x0, y0] = keTitik(lons[0], lats[0]), [x1, y1] = keTitik(lons.at(-1), lats.at(-1)), [U, V] = [angin.u[i], angin.v[i]];
  return (x, y) => {
    const fx = Math.max(0, Math.min(lons.length - 1.001, (x - x0) / (x1 - x0) * (lons.length - 1))), fy = Math.max(0, Math.min(lats.length - 1.001, (y - y0) / (y1 - y0) * (lats.length - 1)));
    const a = Math.floor(fx), b = Math.floor(fy), p = fx - a, q = fy - b;
    const g = m => m[b][a] * (1 - p) * (1 - q) + m[b][a + 1] * p * (1 - q) + m[b + 1][a] * (1 - p) * q + m[b + 1][a + 1] * p * q;
    return [g(U), g(V)];
  };
}
export function kataAngin([u, v]) {
  const laju = Math.round(Math.hypot(u, v));
  return laju < 1 ? "tenang" : `${laju} km/jam dari ${ARAH[Math.round((Math.atan2(-u, -v) * 180 / Math.PI + 360) % 360 / 45) % 8]}`;
}

/** Menjalankan animasi di kanvas; mengembalikan fungsi untuk menghentikannya. `usai` dipanggil sekali saat berhenti sendiri. */
export function putarAngin(kanvas, medan, [lebar, tinggi, geser], usai) {
  const W = kanvas.clientWidth, H = kanvas.clientHeight, dpr = Math.min(devicePixelRatio || 1, 1.5), k = W / lebar, c = kanvas.getContext("2d");
  kanvas.width = W * dpr; kanvas.height = H * dpr;
  c.scale(dpr, dpr); c.lineCap = "round";
  const lahir = () => ({ x: Math.random() * W, y: Math.random() * H, umur: Math.random() * 60 }), titik = Array.from({ length: Math.min(700, Math.round(W * H / 420)) }, lahir);
  const laju = 0.3 * Math.min(1, Math.max(0.62, W / 800)), mulai = performance.now();
  let hidup = true, jam, bingkai;
  const berhenti = () => { hidup = false; clearTimeout(jam); cancelAnimationFrame(bingkai); document.removeEventListener("visibilitychange", sembunyi); };
  const sembunyi = () => { if (document.hidden && hidup) { berhenti(); usai(); } };
  document.addEventListener("visibilitychange", sembunyi);
  const gambar = () => {
    if (!hidup) return;
    c.globalCompositeOperation = "destination-in"; c.fillStyle = "rgba(0,0,0,.92)"; c.fillRect(0, 0, W, H); c.globalCompositeOperation = "source-over";
    const d = new Path2D();
    for (const t of titik) {
      if (++t.umur > 60 || t.x < 0 || t.x > W || t.y < 0 || t.y > H) { Object.assign(t, lahir(), { umur: 0 }); continue; }
      const [u, v] = medan(t.x / k - geser, t.y / k - geser), l = laju * Math.hypot(u, v) ** -0.25;      // angin pelan dipercepat sedikit supaya arahnya terbaca
      d.moveTo(t.x, t.y); t.x += u * l || 0; t.y -= v * l || 0; d.lineTo(t.x, t.y);
    }
    c.strokeStyle = "rgba(9,18,46,.3)"; c.lineWidth = 2.4; c.stroke(d);
    c.strokeStyle = "rgba(255,255,255,.9)"; c.lineWidth = 1.1; c.stroke(d);
    if (performance.now() - mulai >= LAMA) { berhenti(); usai(); return; }
    jam = setTimeout(() => { bingkai = requestAnimationFrame(gambar); }, JEDA - 8);
  };
  gambar();
  return berhenti;
}
