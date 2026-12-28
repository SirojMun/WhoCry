// node --test tests/peringatan.test.mjs
// Semua berkas di tests/data asli dari BMKG: 24 Desember 2026, dan bmkg_peringatan_perbatasan.xml 25 Desember 2026.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { activeAlerts, FEED, parseAlert, parseFeed, prepare } from "../worker/peringatan.js";

const read = f => readFileSync(new URL(f, import.meta.url), "utf8");
const RSS = read("data/bmkg_rss.xml"), CAP = read("data/bmkg_peringatan.xml");
const regions = prepare(JSON.parse(read("../config/wilayah.geojson")));
const LINK = "https://www.bmkg.go.id/alerts/nowcast/id/CJH20261224003_alert.xml";
const withArea = polygon => CAP.replace(/<polygon>[\s\S]*<\/polygon>/, polygon && `<polygon>${polygon}</polygon>`);
const box = (s, w, n, e) => `${s},${w} ${s},${e} ${n},${e} ${n},${w} ${s},${w}`;
const codes = (xml) => parseAlert(xml, regions).wilayah;
/** Pengganti fetch: alamat yang tidak terdaftar membalas 503. */
const server = pages => async url => new Response(pages[url] ?? "", { status: url in pages ? 200 : 503 });
const during = new Date("2026-12-24T11:00Z");

test("RSS: hanya Jawa Tengah dan DIY yang diambil", () => {
  assert.deepEqual(parseFeed(RSS), [LINK]);
  const diy = RSS.replace("Petir di Banten", "Petir di DI Yogyakarta");
  assert.equal(parseFeed(diy).length, 2);
});

test("RSS: halaman galat bukan daftar kosong", () => {
  assert.throws(() => parseFeed("<html>Sedang dalam perbaikan</html>"));
});

test("peringatan asli: wilayah cocok dengan nama kecamatan di teks resmi", () => {
  const a = parseAlert(CAP, regions);
  // Sidareja; Pekuncen; Banyuputih, Gringsing, Tersono; Kandangserang; Belik, Watukumpul; Balapulang, Bojong, Bumijawa, Margasari; Bumiayu dst.
  assert.deepEqual(a.wilayah, ["33.01", "33.02", "33.25", "33.26", "33.27", "33.28", "33.29"]);
  assert.deepEqual([a.mulai, a.selesai], ["2026-12-24T10:05Z", "2026-12-24T12:30Z"]);
  assert.equal(a.judul, "Hujan Lebat disertai Petir di Jawa Tengah");
  assert.match(a.isi, /^Hujan lebat disertai petir akan terjadi[\s\S]*19:30 WIB\.$/);
});

test("peringatan asli di perbatasan: kabupaten tetangga yang hanya tersentuh tidak ikut", () => {
  // Majenang, Wanareja; Baturraden, Kedungbanteng; Weru; Baturetno dst.; Jekulo, Mejobo; Susukan, Tengaran (5-12% luasnya jatuh di Boyolali)
  assert.deepEqual(codes(read("data/bmkg_peringatan_perbatasan.xml")), ["33.01", "33.02", "33.11", "33.12", "33.19", "33.22"]);
});

test("poligon besar juga menjaring kota kecil di dalamnya", () => {
  const hit = codes(withArea(box(-7.75, 110.0, -7.2, 110.6)));
  assert.ok(hit.includes("33.71"), "Kota Magelang");
  assert.ok(hit.includes("33.08"), "Kabupaten Magelang");
  assert.ok(!hit.includes("33.72"), "Surakarta di luar kotak");
});

test("poligon di Karimunjawa masuk Kabupaten Jepara, walau pulaunya tidak ada di peta", () => {
  assert.deepEqual(codes(withArea(box(-5.88, 110.38, -5.78, 110.5))), ["33.20"]);
});

test("tanpa poligon, seluruh provinsi dianggap terkena", () => {
  assert.equal(codes(withArea("")).length, 35);
  assert.equal(codes(withArea(" ")).length, 35);
  assert.equal(codes(withArea("").replace("<headline>Hujan Lebat disertai Petir di Jawa Tengah", "<headline>Hujan Lebat di DI Yogyakarta")).length, 5);
});

test("uji coba dan pembatalan dilewati, isi yang tidak dikenali ditolak", () => {
  assert.equal(parseAlert(CAP.replace("<status>Actual", "<status>Test"), regions), null);
  assert.equal(parseAlert(CAP.replace("<msgType>Alert", "<msgType>Cancel"), regions), null);
  assert.throws(() => parseAlert("<html></html>", regions));
  assert.throws(() => parseAlert(CAP.replace(/<expires>.*<\/expires>/, ""), regions));
  assert.throws(() => parseAlert(withArea("-7.1 110.2 rusak"), regions), /poligon/);
});

test("hanya peringatan yang masih berlaku", async () => {
  const get = server({ [FEED]: RSS, [LINK]: CAP });
  const now = await activeAlerts(regions, { get, now: during });
  assert.deepEqual([now.lengkap, now.peringatan.length, now.diperiksa], [true, 1, "2026-12-24T11:00Z"]);
  const later = await activeAlerts(regions, { get, now: new Date("2026-12-24T12:30Z") });
  assert.deepEqual([later.lengkap, later.peringatan.length], [true, 0]);
});

test("gagal memeriksa tidak pernah terbaca sebagai aman", async t => {
  t.mock.method(console, "error", () => {});
  const cases = { "RSS gagal": {}, "RSS berisi halaman galat": { [FEED]: "<html></html>" }, "isi peringatan gagal": { [FEED]: RSS } };
  for (const [name, pages] of Object.entries(cases)) {
    const r = await activeAlerts(regions, { get: server(pages), now: during });
    assert.deepEqual([r.lengkap, r.peringatan], [false, []], name);
  }
  const down = await activeAlerts(regions, { get: async () => { throw new Error("tanpa jaringan"); }, now: during });
  assert.equal(down.lengkap, false);
});
