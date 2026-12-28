// Mengambil data: tampilkan yang tersimpan dulu, lalu tanyakan yang baru. Tidak ada pengecekan berkala.
import { useEffect, useState } from "preact/hooks";
import { minta } from "#minta";

const SIMPANAN = "whocry-data-2", MENIT = 6e4;
globalThis.caches?.delete("whocry-data-1").catch(() => {});                                  // prediksi sebelum dirata-rata dengan prakiraan ECMWF
export const ALAMAT = {
  wilayah: kode => `/data/wilayah/${kode}.json`, peta: "/data/peta.json", angin: "/data/angin.json",
  akurasi: "/data/akurasi.json", akurasiWilayah: kode => `/data/akurasi/${kode}.json`, peringatan: "/peringatan.json",
};
// Selama masih segar, server tidak perlu ditanya karena berkas berikutnya belum mungkin ada.
const dalam = (waktu, menit) => kini => Math.abs(kini - new Date(waktu)) < menit * MENIT;       // jam HP yang terlambat tidak membuat data tampak selalu segar
export const SEGAR = {
  terbit: d => kini => d.bmkg !== null && dalam(d.terbit, 60)(kini),                            // prakiraan BMKG yang tadi gagal dicoba lagi
  angin: d => dalam(d.mulai, 3 * 60), harian: d => dalam(d.dihitung, 24 * 60),
  banding: d => kini => !!d.ulang && dalam(d.terbit, 48 * 60)(kini),
  peringatan: d => kini => d.lengkap && dalam(d.diperiksa, 5)(kini),
};

const buka = () => globalThis.caches?.open(SIMPANAN).catch(() => null) ?? Promise.resolve(null);
const baca = async url => (await (await buka())?.match(url))?.json().catch(() => null) ?? null;

async function unduh(url) {
  const r = await minta(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const salinan = r.clone(), isi = await r.json();                                             // halaman masuk (HTML) dianggap gagal
  (await buka())?.put(url, salinan).catch(() => {});
  return isi;
}

/** { isi, gagal, selesai }. Diperiksa ulang hanya ketika `kini` berganti: aplikasi dibuka, kembali ke layar, atau ganti jam. */
export function useBerkas(url, kini, segar) {
  const [s, atur] = useState({});
  useEffect(() => {
    if (!url) return;
    let batal = false;
    const simpan = baru => batal || atur(lama => ({ ...(lama.url === url ? lama : { url, isi: null }), ...baru }));
    (async () => {
      const lama = await baca(url);
      if (batal) return;
      if (lama) simpan({ isi: lama });                                                          // keterangan gagal dibiarkan sampai ada jawaban baru
      if (lama && segar(lama)(kini)) return simpan({ gagal: false, selesai: true });
      try { simpan({ isi: await unduh(url), gagal: false, selesai: true }); } catch { simpan({ gagal: true, selesai: true }); }
    })();
    return () => { batal = true; };
  }, [url, kini]);
  return s.url === url ? s : {};
}

/** Waktu sekarang. Berganti saat aplikasi kembali ke layar, saat sinyal kembali, dan sekali pada `batas` atau pergantian jam. */
export function useSekarang(batas) {
  const [kini, atur] = useState(() => new Date());
  useEffect(() => {
    const segarkan = () => document.visibilityState === "visible" && atur(new Date());
    document.addEventListener("visibilitychange", segarkan);
    addEventListener("online", segarkan);
    return () => { document.removeEventListener("visibilitychange", segarkan); removeEventListener("online", segarkan); };
  }, []);
  useEffect(() => {
    const jamBerikut = (Math.floor(kini / 36e5) + 1) * 36e5, target = Math.min(jamBerikut, batas > kini ? +batas : Infinity);
    const t = setTimeout(() => document.visibilityState === "visible" && atur(new Date()), target - Date.now() + 500);
    return () => clearTimeout(t);
  }, [kini, +batas]);
  return kini;
}

// ---------- Pilihan pengguna, hanya di ponsel ini ----------

const KUNCI = "whocry", BAWAAN = { wilayah: null, favorit: [], hemat: null, redup: null };
export const MAKS_FAVORIT = 5;
export function usePilihan() {
  const [p, atur] = useState(() => { try { return { ...BAWAAN, ...JSON.parse(localStorage.getItem(KUNCI)) }; } catch { return BAWAAN; } });
  return [p, baru => atur(lama => { const x = { ...lama, ...baru }; try { localStorage.setItem(KUNCI, JSON.stringify(x)); } catch { /* mode privat */ } return x; })];
}
