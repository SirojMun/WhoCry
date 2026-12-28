// Waktu dan kata. Berkas data memakai UTC; semua yang dibaca pengguna memakai WIB.
const JAM = 36e5, HARI = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"];
const BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];

/** Bagian-bagian waktu menurut WIB, tidak bergantung pada zona waktu ponsel. */
export function wib(waktu) {
  const d = new Date(+new Date(waktu) + 7 * JAM);
  return { jam: d.getUTCHours(), menit: d.getUTCMinutes(), kunci: d.toISOString().slice(0, 10) };
}
export const pukul = waktu => { const w = wib(waktu); return `${String(w.jam).padStart(2, "0")}.${String(w.menit).padStart(2, "0")}`; };
export const geser = (waktu, jam) => new Date(+new Date(waktu) + jam * JAM);

export function tanggal(kunci) {
  const d = new Date(`${kunci}T00:00Z`);
  return `${HARI[d.getUTCDay()]} ${d.getUTCDate()} ${BULAN[d.getUTCMonth()]}`;
}
/** "hari ini", "besok", "kemarin", atau tanggalnya, menurut saat dibaca. */
export function hari(kunci, kini) {
  const beda = Math.round((Date.parse(kunci) - Date.parse(wib(kini).kunci)) / 864e5);
  return { "-1": "kemarin", 0: "hari ini", 1: "besok" }[beda] ?? tanggal(kunci);
}
/** Kalimat dari server memuat penanda tanggal {2026-12-25}, diganti saat dibaca. */
export const isiTanggal = (teks, kini) => teks.replace(/\{([\d-]+)\}/g, (_, k) => hari(k, kini));

export const besar = s => s && s[0].toUpperCase() + s.slice(1);
export const angka = (x, desimal = 0) => x == null ? "–" : x.toFixed(desimal).replace(".", ",").replace(/^-(0(,0+)?)$/, "$1");

/** Jam penuh yang sudah lewat sejak data terbit. */
export const umurJam = (terbit, kini) => Math.max(0, Math.floor((kini - new Date(terbit)) / JAM));
export const umur = jam => jam < 1 ? "baru" : jam < 48 ? `${jam} jam lalu` : `${Math.floor(jam / 24)} hari lalu`;
/** "Data pukul 16.00, 2 jam lalu", atau dengan harinya bila bukan hari ini. */
export function keteranganData(terbit, kini) {
  const h = hari(wib(terbit).kunci, kini);
  return `Data ${h === "hari ini" ? "" : h + " "}pukul ${pukul(terbit)}, ${umur(umurJam(terbit, kini))}`;
}
