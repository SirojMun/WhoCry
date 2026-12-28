// Logika aplikasi web yang tidak perlu peramban. Jalankan: node --test tests/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { pencari } from "../app/src/letak.js";
import { keadaanLangit, faseBulan, matahari, suasana } from "../app/src/suasana.js";
import { angka, hari, isiTanggal, keteranganData, pukul, umurJam, wib } from "../app/src/waktu.js";
import { deret, kontras, PALET } from "../app/src/warna.js";
import { aplikasi } from "../worker/app.js";

const minta = (jalur, headers) => new Request("http://app.test" + jalur, { headers });
const RSS = '<rss><channel></channel></rss>';
function pasang({ get = async () => new Response(RSS), jam = () => new Date("2026-12-25T04:00Z") } = {}) {
  const diminta = [];
  return { diminta, layani: aplikasi({
    ambil: async nama => { diminta.push(nama); return nama === "wilayah/33.74.json" ? new Response('{"versi":1}', { headers: { etag: '"abc"' } }) : new Response(null, { status: nama === "peta.json" ? 503 : 404 }); },
    batas: async () => JSON.parse(readFileSync(new URL("../config/wilayah.geojson", import.meta.url), "utf8")), get, jam }) };
}

test("Worker hanya meneruskan berkas data yang dikenal", async () => {
  const { layani, diminta } = pasang();
  assert.equal(await layani(minta("/")), null);
  assert.equal(await layani(minta("/assets/index.js")), null);
  assert.equal((await layani(minta("/data/../rahasia.json"))), null);                       // URL sudah menyederhanakan ".."
  for (const jalur of ["/data/wilayah/99.json", "/data/wilayah/33.74.json.bak", "/data/lain.json", "/data/%2e%2e%2fconfig.json"]) assert.equal((await layani(minta(jalur))).status, 404);
  assert.deepEqual(diminta, []);
  assert.equal((await layani(minta("/data/akurasi/33.99.json"))).status, 404);
  assert.equal((await layani(minta("/data/peta.json"))).status, 502);                       // sumbernya sedang gagal
});

test("Data yang belum berubah tidak dikirim ulang", async () => {
  const { layani } = pasang(), r = await layani(minta("/data/wilayah/33.74.json"));
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { versi: 1 });
  assert.match(r.headers.get("cache-control"), /no-cache/);
  for (const etag of ['"abc"', 'W/"abc"', '"lain", W/"abc"']) {
    const ulang = await layani(minta("/data/wilayah/33.74.json", { "if-none-match": etag }));
    assert.equal(ulang.status, 304);
    assert.equal(await ulang.text(), "");
  }
  assert.equal((await layani(minta("/data/wilayah/33.74.json", { "if-none-match": '"lama"' }))).status, 200);
});

test("BMKG ditanya sekali per 5 menit, dan 1 menit bila gagal", async () => {
  let kini = new Date("2026-12-25T04:00Z"), panggilan = 0, rusak = false;
  const { layani } = pasang({ jam: () => kini, get: async () => { panggilan++; if (rusak) throw new Error("putus"); return new Response(RSS); } });
  const baca = async () => (await layani(minta("/peringatan.json"))).json();
  const maju = menit => { kini = new Date(+kini + menit * 6e4); };
  const [a] = await Promise.all([baca(), baca(), baca()]);
  assert.deepEqual(a, { diperiksa: "2026-12-25T04:00Z", lengkap: true, peringatan: [] });
  assert.equal(panggilan, 1);
  maju(4); await baca(); assert.equal(panggilan, 1);
  maju(2); rusak = true; assert.equal((await baca()).lengkap, false); assert.equal(panggilan, 2);
  maju(0.5); await baca(); assert.equal(panggilan, 2);
  maju(1); rusak = false; assert.equal((await baca()).lengkap, true); assert.equal(panggilan, 3);
});

test("Waktu dibaca dalam WIB", () => {
  assert.deepEqual(wib("2026-12-24T17:30Z"), { jam: 0, menit: 30, kunci: "2026-12-25" });
  assert.equal(pukul("2026-12-25T22:05Z"), "05.05");
  const kini = new Date("2026-12-25T16:59Z");                                                // 23.59 WIB
  assert.equal(hari("2026-12-26", kini), "besok");
  assert.equal(hari("2026-12-26", new Date("2026-12-25T17:01Z")), "hari ini");
  assert.equal(hari("2026-12-23", kini), "Rabu 23 Des");
  assert.equal(isiTanggal("Hujan {2026-12-25} atau {2026-12-26}.", kini), "Hujan hari ini atau besok.");
  assert.equal(keteranganData("2026-12-25T09:00Z", new Date("2026-12-25T11:20Z")), "Data pukul 16.00, 2 jam lalu");
  assert.equal(keteranganData("2026-12-25T16:00Z", new Date("2026-12-25T17:20Z")), "Data kemarin pukul 23.00, 1 jam lalu");
  assert.equal(umurJam("2026-12-25T09:00Z", new Date("2026-12-25T08:00Z")), 0);              // jam ponsel terlambat
  assert.deepEqual([angka(-0.04, 1), angka(26.96, 1), angka(null), angka(99.6)], ["0,0", "27,0", "–", "100"]);
});

test("Matahari, bulan, dan warna langit mengikuti waktu", () => {
  const terbit = [...Array(240)].map((_, i) => new Date(Date.UTC(2026, 11, 24, 21, i))).find(t => matahari(t).tinggi > -0.833);
  assert.ok(Math.abs(terbit - Date.UTC(2026, 11, 24, 22, 19)) < 8 * 6e4, pukul(terbit));     // sekitar 05.19 WIB di Semarang
  assert.ok(Math.abs(faseBulan("2026-12-24T01:28Z") - 0.5) < 0.03);                          // purnama 24 Desember 2026
  const siang = suasana(new Date("2026-12-25T05:00Z"), { awan: 10, hujan: 0 }), malam = suasana(new Date("2026-12-25T17:00Z"), { awan: 10, hujan: 0 });
  assert.deepEqual(siang.palet, PALET.cerah.siang);
  assert.deepEqual([siang.gelap, siang.bulan, malam.gelap, malam.matahari], [false, 0, true, 0]);
  assert.ok(malam.bulan > 0.9 && malam.bintang > 0.9);
  assert.equal(suasana(new Date("2026-12-25T05:00Z"), { awan: 98, hujan: 3 }).matahari, 0);
  for (let jam = 0; jam < 24; jam++) for (const c of [{ awan: 5, hujan: 0 }, { awan: 97, hujan: 0 }, { awan: 98, hujan: 4 }])
    for (const pita of suasana(new Date(Date.UTC(2026, 11, 25, jam, 20)), c).pita) assert.ok(kontras(pita, "#ffffff") > 7, `${jam} ${pita}`);
});

test("Kata keadaan langit dan warna peta", () => {
  assert.deepEqual([[5, 0], [40, 0], [70, 0.05], [95, 0], [95, 0.4], [95, 3], [95, 12], [null, 0]].map(([a, h]) => keadaanLangit(a, h)),
    ["Cerah", "Cerah berawan", "Berawan", "Mendung", "Gerimis", "Hujan", "Hujan lebat", ""]);
  assert.equal(deret(["#000000", "#ffffff"], 0), "#000000");
  assert.equal(kontras("#ffffff", "#000000"), 21);
});

test("Posisi GPS tidak pernah diam-diam masuk ke wilayah tetangga", () => {
  const baca = nama => readFileSync(new URL(nama, import.meta.url), "utf8"), di = pencari(JSON.parse(baca("../app/src/peta-wilayah.json")));
  for (const baris of baca("../config/locations.csv").trim().split(/\r?\n/).slice(1)) { const [kode, , , lat, lon] = baris.split(","); assert.deepEqual(di(+lon, +lat, 20), [kode]); }
  let benih = 7;
  const acak = () => (benih = (benih * 1103515245 + 12345) % 2 ** 31) / 2 ** 31, kota = ["33.71", "33.72", "33.73", "33.75", "33.76", "34.71"];
  const dalam = (cincin, x, y) => cincin.reduce((d, r) => r.reduce((d, [ax, ay], i) => { const [bx, by] = r.at(i - 1); return ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax ? !d : d; }, d), false);
  for (const { properties: { adm2 }, geometry: { coordinates } } of JSON.parse(baca("../config/wilayah.geojson")).features.filter(f => kota.includes(f.properties.adm2))) {
    const X = coordinates.flat().map(p => p[0]), Y = coordinates.flat().map(p => p[1]), rentang = v => Math.min(...v) + acak() * (Math.max(...v) - Math.min(...v));
    for (let n = 0; n < 150;) { const x = rentang(X), y = rentang(Y); if (dalam(coordinates, x, y)) { n++; assert.ok(di(x, y, 20).includes(adm2), `${adm2} pada ${x}, ${y}`); } }
  }
});

test("Posisi yang kasar menghasilkan beberapa pilihan", () => {
  const di = pencari(JSON.parse(readFileSync(new URL("../app/src/peta-wilayah.json", import.meta.url), "utf8")));
  assert.deepEqual(di(110.845, -7.558, 25), ["33.72"]);                                       // Kota Surakarta
  assert.deepEqual(di(110.853, -7.555, 2000).slice(0, 2).sort(), ["33.13", "33.72"]);         // posisi yang sama kasarnya: Surakarta atau Karanganyar
  assert.deepEqual(di(110.43, -5.853), ["33.20"]);                                            // Karimunjawa
  assert.deepEqual(di(106.82, -6.2), []);                                                     // Jakarta
});
