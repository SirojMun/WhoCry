// Sumber data aplikasi HP: tanpa server. Cuaca diambil langsung dari Open-Meteo dan BMKG, lalu prediksinya dihitung di sini.
// Alamat dan bentuk jawabannya sama dengan server, jadi halamannya tidak perlu tahu bedanya.
import { aplikasi } from "../../../worker/app.js";
import { batas } from "../letak.js";
import peta from "../peta-wilayah.json";
import akurasi from "./model/akurasi.json";
import alamatBobot from "./model/bobot.bin?url";
import model from "./model/model.json";
import { gudang, hitunganTerakhir, tiap } from "./gudang.js";
import { bacaBobot, JAM, prediksi, siapkan, tetangga } from "./model.js";
import { bacaBmkg, berkasBanding, berkasPeta, berkasWilayah, bulat, iso } from "./olah.js";

const SEJAM = 36e5, CUACA = "https://api.open-meteo.com/v1/forecast", KETERANGAN = "https://api.open-meteo.com/data/ecmwf_ifs/static/meta.json", BMKG = "https://www.bmkg.go.id/publik/cuaca/";
const MAPAN = 18;                             // jam; nilai ECMWF yang lebih baru masih bisa berubah
const LINTANG = Array.from({ length: 12 }, (_, i) => -6 - i / 4), BUJUR = Array.from({ length: 16 }, (_, i) => 108.25 + i / 4);

const jamIni = () => Math.floor(Date.now() / SEJAM), jeda = () => new Promise(r => setTimeout(r));
async function unduh(url, tunggu = 15000, opsi = {}) {
  const r = await fetch(url, { ...opsi, signal: AbortSignal.timeout(tunggu), credentials: "omit", referrerPolicy: "no-referrer" });
  if (!r.ok) throw new Error(`${new URL(url).host} membalas ${r.status}`);
  return r;
}
/** Data per jam dari Open-Meteo untuk beberapa titik, dari jam `awal` sampai `akhir` (jam sejak 1970, UTC). */
async function openMeteo(titik, ubahan, awal, akhir, lain = {}) {
  const saat = j => iso(j * SEJAM).slice(0, 16), isi = new URLSearchParams({ latitude: titik.map(t => t.lat), longitude: titik.map(t => t.lon), hourly: ubahan, models: "ecmwf_ifs", start_hour: saat(awal), end_hour: saat(akhir), timeformat: "unixtime", ...lain });
  return [await (await unduh(`${CUACA}?${decodeURIComponent(isi)}`)).json()].flat();
}

/** Cuaca 40 daerah. Permintaannya sama untuk semua orang, jadi tidak menunjukkan daerah yang dipilih. */
const simpanan = async () => await globalThis.caches?.open("whocry-masukan-2").catch(() => null), KUNCI = "/masukan";
const cuaca = gudang({
  unduh: (awal, akhir) => openMeteo(model.lokasi, model.ubahan, awal, akhir),
  pembaruan: async () => hitunganTerakhir(await (await unduh(KETERANGAN, 6000, { cache: "no-cache" })).json(), Date.now()),
  baca: async () => (await (await simpanan())?.match(KUNCI))?.json() ?? null,
  tulis: async isi => (await simpanan())?.put(KUNCI, new Response(JSON.stringify(isi))),
  jam: jamIni,
});
async function sekarang() { const kini = jamIni(), balasan = await cuaca(kini - JAM + 1, kini); return { balasan, data: siapkan(balasan, model) }; }

let geo, bobot;
async function hitung(i, data) {
  bobot ??= unduh(alamatBobot).then(r => r.arrayBuffer()).then(b => bacaBobot(b, model));
  bobot.catch(() => { bobot = null; });
  return prediksi(i, data, model, await bobot, geo ??= tetangga(model.lokasi));
}
const nomor = kode => { const i = model.lokasi.findIndex(l => l.kode === kode); if (i < 0) throw new Error(`wilayah ${kode} tidak dikenal`); return i; };

const BERKAS = {
  async wilayah(kode) {
    const i = nomor(kode), prakiraan = unduh(`${BMKG}${model.lokasi[i].adm4}`, 6000).then(r => r.json()).catch(() => null);
    const { balasan, data } = await sekarang(), y = await hitung(i, data), b = await prakiraan;
    return berkasWilayah({ kode, terbit: data.terbit, y, h: balasan[i].hourly, model, bmkg: b && bacaBmkg(b, data.terbit, Date.now()) });
  },
  async peta() {
    const { balasan, data } = await sekarang(), Y = [];
    for (const i of model.lokasi.keys()) { Y.push(await hitung(i, data)); if (i % 4 === 3) await jeda(); }      // layar tetap menanggapi sentuhan
    return berkasPeta({ terbit: data.terbit, Y, balasan, model });
  },
  async angin() {
    const awal = Math.floor(jamIni() / 3) * 3, titik = LINTANG.flatMap(lat => BUJUR.map(lon => ({ lat, lon })));
    const d = (await openMeteo(titik, ["wind_speed_10m", "wind_direction_10m"], awal, awal + 27, { temporal_resolution: "hourly_3" })).map(x => x.hourly);
    const medan = k => d[0].time.map((_, t) => LINTANG.map((_, a) => BUJUR.map((_, b) => { const h = d[a * BUJUR.length + b]; return bulat(-h.wind_speed_10m[t] * k(h.wind_direction_10m[t] * Math.PI / 180)); })));
    return { versi: 1, mulai: iso(d[0].time[0] * 1000), langkah: 3, lats: LINTANG, lons: BUJUR, u: medan(Math.sin), v: medan(Math.cos) };
  },
  /** Tanpa kode: hasil pemeriksaan terakhir di laptop. Dengan kode: prediksi yang 24 jamnya sudah lewat, dihitung ulang lalu dibandingkan dengan kenyataannya. */
  async akurasi(kode) {
    if (!kode) return akurasi;
    const i = nomor(kode), akhir = jamIni() - MAPAN, dua = await cuaca(akhir - 2 * JAM + 1, akhir), [masuk, nyata] = [0, JAM].map(n => tiap(dua, x => x.slice(n, n + JAM))), data = siapkan(masuk, model);
    return berkasBanding({ terbit: data.terbit, y: await hitung(i, data), h: nyata[i].hourly, model });
  },
};

/** Isi satu peringatan tidak pernah berubah (pembaruannya memakai alamat baru), jadi cukup diunduh sekali. */
async function ambilBmkg(url, opsi) {
  const simpanan = url.endsWith("_alert.xml") && await globalThis.caches?.open("whocry-peringatan-1").catch(() => null), ada = await simpanan?.match?.(url);
  if (ada) return ada;
  const r = await fetch(url, { ...opsi, credentials: "omit", referrerPolicy: "no-referrer" });
  if (simpanan && r.ok) { const lama = await simpanan.keys(); await Promise.all(lama.slice(0, Math.max(0, lama.length - 9)).map(k => simpanan.delete(k))); simpanan.put(url, r.clone()).catch(() => {}); }
  return r;
}

const layani = aplikasi({
  ambil: async nama => { const [jenis, kode] = nama.replace(/\.json$/, "").split("/"); return new Response(JSON.stringify(await BERKAS[jenis](kode))); },
  batas: async () => batas(peta), get: ambilBmkg,
});
export const MANDIRI = true;
export const minta = async url => await layani(new Request(new URL(url, location.href))) ?? new Response(null, { status: 404 });
