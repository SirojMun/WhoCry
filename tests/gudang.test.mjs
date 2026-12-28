// Simpanan data cuaca di HP: isinya harus selalu sama dengan mengunduh semuanya, tetapi jauh lebih sedikit unduhannya.
import assert from "node:assert/strict";
import { test } from "node:test";
import { gudang, hitunganTerakhir } from "../app/src/hitung/gudang.js";
import { gabung } from "../app/src/hitung/olah.js";

const MULAI = 497000 - 497000 % 24, UBAHAN = ["suhu", "hujan"];
/** Server tiruan: nilainya menunjukkan hitungan ECMWF asalnya, jadi satu jam yang basi langsung ketahuan. `t` waktu sekarang dalam jam. */
function dunia(benih) {
  const acak = () => (benih = (benih * 1103515245 + 12345) % 2 ** 31) / 2 ** 31;
  const w = { t: MULAI + 100, acak, putus: false, tanpaKeterangan: false, berlubang: false, unduhan: 0, jam: 0, simpanan: null };
  const telat = run => ((run * 7919) % 97) / 97, terbit = run => run + 6.3 + telat(run) * 0.9, serentak = run => terbit(run) + telat(run + 1) / 6;   // jam terbit, dan jam semua servernya seragam
  const asal = (h, t, sejak) => { let r = Math.floor(Math.min(h, t) / 6) * 6; while (sejak(r) > t) r -= 6; return r; };
  w.nilai = (h, t = w.t, sejak = terbit) => asal(h, t, sejak) * 1000 + h % 1000;
  w.buka = (jauh = 0) => gudang({
    jauh,
    jam: () => Math.floor(w.t),
    baca: async () => JSON.parse(w.simpanan), tulis: async s => { w.simpanan = JSON.stringify(s); },
    pembaruan: async () => {
      if (w.putus || w.tanpaKeterangan) throw new Error("putus");
      const r = asal(Infinity, w.t, terbit);
      return hitunganTerakhir({ last_run_initialisation_time: r * 3600, last_run_availability_time: terbit(r) * 3600 }, w.t * 36e5);
    },
    unduh: async (awal, akhir) => {
      if (w.putus) throw new Error("putus");
      assert.ok(awal <= akhir && akhir - awal < 90, `rentang ${awal}..${akhir}`);
      w.unduhan++; w.jam += akhir - awal + 1;
      const time = Array.from({ length: akhir - awal + 1 }, (_, i) => awal + i);
      return [0, 1].map(l => ({ hourly: { time, ...Object.fromEntries(UBAHAN.map((v, k) => [v, time.map((h, i) => w.berlubang && i === 2 ? null : w.nilai(h, w.t, serentak) + l / 4 + k / 2)])) } }));
    },
  });
  return w;
}
function periksa(w, balasan, awal, akhir) {
  balasan.forEach(({ hourly }, l) => {
    assert.deepEqual(hourly.time, Array.from({ length: akhir - awal + 1 }, (_, i) => awal + i));
    UBAHAN.forEach((v, k) => hourly[v].forEach((x, i) => {                            // dalam satu jam yang sama dan 10 menit setelah terbit, yang lama masih boleh
      const boleh = [w.t, Math.floor(w.t) - 1 / 6].map(t => w.nilai(awal + i, t) + l / 4 + k / 2);
      assert.ok(boleh.includes(x), `jam ke-${awal + i - Math.floor(w.t)} pada ${w.t}: ${x}, seharusnya ${boleh[0]}`);
    }));
  });
}

test("Isi simpanan selalu sama dengan mengunduh semuanya", async () => {
  for (let benih = 1; benih <= 40; benih++) {
    const w = dunia(benih); let ambil = w.buka();
    for (let n = 0; n < 150; n++) {
      w.t += w.acak() < 0.05 ? 24 + w.acak() * 90 : w.acak() * 5;                     // kadang tidak dibuka beberapa hari
      if (w.acak() < 0.4) ambil = w.buka();                                         // aplikasi ditutup lalu dibuka lagi
      w.putus = w.acak() < 0.08; w.tanpaKeterangan = w.acak() < 0.05; w.berlubang = false;
      const kini = Math.floor(w.t), rentang = w.acak() < 0.25 ? [kini - 65, kini - 18] : [kini - 23, kini];
      try { periksa(w, await ambil(...rentang), ...rentang); } catch (e) { if (!w.putus || e.message !== "putus") throw e; }
    }
  }
});

test("Prakiraan 24 jam ke depan selalu dari hitungan ECMWF terbaru, dengan sedikit unduhan", async () => {
  for (let benih = 1; benih <= 40; benih++) {
    const w = dunia(benih); let ambil = w.buka(24);
    for (let n = 0; n < 120; n++) {
      w.t += w.acak() < 0.05 ? 24 + w.acak() * 90 : w.acak() * 5;
      if (w.acak() < 0.4) ambil = w.buka(24);
      w.putus = w.acak() < 0.08; w.tanpaKeterangan = w.acak() < 0.05;
      const kini = Math.floor(w.t);
      try { periksa(w, await ambil(kini + 1, kini + 24), kini + 1, kini + 24); } catch (e) { if (!w.putus || e.message !== "putus") throw e; }
    }
  }
  const w = dunia(4);
  for (let hari = 0; hari < 30; hari++) for (const jam of [5.6, 7, 8.5, 10, 12.2, 14, 16, 18, 20, 21.5]) { w.t = MULAI + 240 + hari * 24 + jam - 7; const kini = Math.floor(w.t); periksa(w, await w.buka(24)(kini + 1, kini + 24), kini + 1, kini + 24); }
  assert.ok(w.unduhan / 30 <= 4.5, `${w.unduhan / 30} unduhan per hari`);
});

test("Sepuluh kali buka sehari cukup beberapa unduhan kecil", async () => {
  const w = dunia(3); let ambil = w.buka();
  for (let hari = 0; hari < 30; hari++) for (const jam of [5.6, 7, 8.5, 10, 12.2, 14, 16, 18, 20, 21.5]) { w.t = MULAI + 240 + hari * 24 + jam - 7; ambil = w.buka(); const kini = Math.floor(w.t); periksa(w, await ambil(kini - 23, kini), kini - 23, kini); }
  assert.ok(w.unduhan / 30 <= 4.5 && w.jam / 30 < 65, `${w.unduhan / 30} unduhan dan ${w.jam / 30} jam data per hari; tanpa simpanan 10 dan 240`);
  const sebelum = w.unduhan, kini = Math.floor(w.t);
  periksa(w, await ambil(kini - 65, kini - 18), kini - 65, kini - 18);                // halaman akurasi memakai data yang sudah ada
  assert.equal(w.unduhan, sebelum);
});

test("Permintaan bersamaan tidak mengunduh dua kali, dan data berlubang tidak disimpan", async () => {
  const w = dunia(5), ambil = w.buka(), kini = Math.floor(w.t);
  w.berlubang = true;
  await ambil(kini - 23, kini);
  assert.equal(w.simpanan, null);
  w.berlubang = false; w.unduhan = 0;
  await Promise.all([ambil(kini - 23, kini), ambil(kini - 23, kini), ambil(kini - 23, kini)]);
  assert.equal(w.unduhan, 1);
});

test("rata-rata dengan prakiraan ECMWF, dan menolak yang berlubang", () => {
  const depan = { temperature_2m: [30, 28], relative_humidity_2m: [70, 80], cloud_cover: [0, 100], precipitation: [0, 4] }, y = [[28, 80, 50, 1], [26, 90, 50, 2]];
  assert.deepEqual(gabung(y, depan), [[29, 75, 25, 0.5], [27, 85, 75, 3]]);
  assert.throws(() => gabung(y, { ...depan, precipitation: [0, null] }), /berlubang/);
  assert.throws(() => gabung(y, { ...depan, cloud_cover: [0] }), /berlubang/);
});
