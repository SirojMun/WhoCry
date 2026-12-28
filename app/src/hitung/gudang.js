// Simpanan data cuaca di HP, supaya yang diunduh hanya yang memang baru. ECMWF menghitung ulang tiap 6 jam, dan yang berubah hanya jam
// sejak awal hitungan itu. Beberapa jam ke depan ikut diunduh, jadi sampai hitungan berikutnya terbit tidak perlu mengunduh lagi.
// Hasilnya sama dengan mengunduh semuanya setiap kali (diuji di tests/gudang.test.mjs). Semua jam dihitung sejak 1970, UTC.

const BERKALA = 6, DISIMPAN = 72, SEJAM = 3600;                                     // dua yang pertama dalam jam

/** Jam mulai dan jam terbitnya hitungan ECMWF terakhir, dari keterangan Open-Meteo. Server mereka perlu sekitar 10 menit untuk seragam. */
export function hitunganTerakhir({ last_run_initialisation_time: mulai, last_run_availability_time: terbit }, kini) {
  const mundur = kini / 1000 - terbit < 600 ? BERKALA : 0;
  return { run: mulai / SEJAM - mundur, siap: Math.floor(terbit / SEJAM) - mundur };
}

/** Terapkan f(deret, i) ke semua deret per jam milik tiap lokasi. */
export const tiap = (balasan, f) => balasan.map(({ hourly }, i) => ({ hourly: Object.fromEntries(Object.entries(hourly).map(([v, x]) => [v, f(x, i, v)])) }));
const potong = (s, awal, akhir) => tiap(s.isi, x => x.slice(awal - s.awal, akhir - s.awal + 1));
const utuh = (balasan, n) => balasan.every(({ hourly }) => Object.values(hourly).every(x => x.length === n && x.every(v => v != null)));

/** unduh(awal, akhir): balasan Open-Meteo semua lokasi; pembaruan(): lihat hitunganTerakhir; baca() dan tulis(s): simpanan di HP; jam(): jam sekarang;
    jauh: berapa jam ke depan yang selalu diminta, 0 untuk data sampai jam sekarang. */
export function gudang({ unduh, pembaruan, baca, tulis, jam, jauh = 0 }) {
  let antre = Promise.resolve(), simpanan;                                          // { awal, sampai, run, siap, dicek, isi }

  async function ambil(awal, akhir) {
    const kini = jam();
    let s = simpanan ?? await baca().catch(() => null);
    if (s && (s.sampai < awal - 1 || s.awal > akhir)) s = null;                     // tidak menyambung dengan yang diperlukan
    if (!s || s.dicek !== kini && akhir >= Math.min(s.run + BERKALA, s.sampai + 1)) {      // jam sebelum itu sudah tidak berubah lagi
      const p = await pembaruan().catch(() => null);                                // tanpa keterangan, semuanya diunduh
      if (!p || s && p.run > s.run && s.run + BERKALA <= awal) s = null;
      else if (s && p.run > s.run) s = { ...s, sampai: Math.min(s.sampai, s.run + BERKALA - 1) };
      s = { awal, sampai: awal - 1, isi: null, ...s, run: Math.max(p?.run ?? 0, s?.run ?? 0), siap: p?.siap ?? 0, dicek: kini };
    }
    const depan = awal < s.awal && [awal, s.awal - 1], belakang = akhir > s.sampai && [s.sampai + 1, akhir < kini ? akhir : Math.max(akhir, s.siap + BERKALA + 1 + jauh)];
    const [a, b] = await Promise.all([depan, belakang].map(r => r && unduh(...r))), bagian = [a, s.isi && potong(s, s.awal, s.sampai), b].filter(Boolean);
    const lengkap = (!a || utuh(a, depan[1] - depan[0] + 1)) && (!b || utuh(b, belakang[1] - belakang[0] + 1));
    s = { ...s, awal: Math.min(awal, s.awal), sampai: belakang ? belakang[1] : s.sampai, isi: bagian.reduce((p, q) => tiap(p, (x, i, v) => x.concat(q[i].hourly[v]))) };
    const hasil = potong(s, awal, akhir);
    if (lengkap) {                                                                  // yang berlubang tidak disimpan, supaya nanti dicoba lagi
      const mula = Math.max(s.awal, Math.min(awal, kini - DISIMPAN + 1)), berubah = a || b || simpanan?.dicek !== s.dicek;
      simpanan = { ...s, awal: mula, isi: potong(s, mula, s.sampai) };
      if (berubah) await tulis(simpanan).catch(() => {});
    }
    return hasil;
  }
  return (awal, akhir) => antre = antre.catch(() => {}).then(() => ambil(awal, akhir));
}
