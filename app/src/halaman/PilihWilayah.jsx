import { useEffect, useRef, useState } from "preact/hooks";
import { MAKS_FAVORIT } from "../data.js";
import { Ikon } from "../komponen/Ikon.jsx";
import { Awal } from "../komponen/Pemandangan.jsx";
import { cari, saring, wilayahDi } from "../wilayah.js";

const inti = w => w.nama.replace(/^(Kabupaten|Kota) /, "");
const urut = (a, b) => inti(a).localeCompare(inti(b), "id") || a.nama.localeCompare(b.nama, "id");
const PESAN = {
  luar: "Kamu sedang di luar Jawa Tengah dan DIY. Pilih daerahnya dari daftar di bawah.",
  1: "Izin lokasi ditolak. Tidak apa-apa, pilih daerahmu dari daftar di bawah.",
  lain: "Lokasi belum bisa dibaca. Nyalakan lokasi di HP, atau pilih daerahmu dari daftar di bawah.",
};

/** Mencari daerah dari GPS: berhenti begitu daerahnya pasti, paling lama 8 detik sesudah posisi pertama. */
function useLokasi(ketemu) {
  const [status, ubah] = useState(null), berhenti = useRef(() => {});
  useEffect(() => () => berhenti.current(), []);
  const cariLokasi = () => {
    if (!navigator.geolocation || !isSecureContext) return ubah("lain");           // tanpa HTTPS browser menolak sendiri, bukan penggunanya
    let terbaik, batas;
    const usai = hasil => { berhenti.current(); if (hasil) ubah(hasil); else if (terbaik.kode.length === 1) ketemu(terbaik.kode[0]); else ubah(terbaik.kode.length ? terbaik.kode : "luar"); };
    const terima = ({ coords: { longitude, latitude, accuracy } }) => {             // posisinya hanya dipakai di sini: tidak disimpan, tidak dikirim
      if (terbaik && accuracy >= terbaik.meter) return;
      terbaik = { meter: accuracy, kode: wilayahDi(longitude, latitude, accuracy) };
      if (terbaik.kode.length === 1 || accuracy <= 30) usai(); else batas ??= setTimeout(usai, 8000);
    };
    berhenti.current(); ubah("mencari");
    const id = navigator.geolocation.watchPosition(terima, e => { if (!terbaik) usai(e.code === 1 ? 1 : "lain"); }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 6e4 });
    const jaga = setTimeout(() => terbaik || ubah("lain"), 20000);                    // dialog izinnya dibiarkan; bila nanti diizinkan, hasilnya tetap dipakai
    berhenti.current = () => { navigator.geolocation.clearWatch(id); clearTimeout(batas); clearTimeout(jaga); };
  };
  return [status, cariLokasi];
}

export function PilihWilayah({ suasana, pilihan, pilihWilayah, ubahFavorit, pesanFavorit, tutup }) {
  const [teks, atur] = useState(""), [status, lokasi] = useLokasi(pilihWilayah), kini = cari(pilihan.wilayah), pertama = !kini;
  const jawaban = useRef(null);                                                     // jawabannya bisa berada di bawah layar, jadi digulir ke sana
  useEffect(() => { if (status && status !== "mencari") jawaban.current.scrollIntoView({ block: "center", behavior: "smooth" }); }, [status]);
  const hasil = saring(teks).sort(urut), favorit = pilihan.favorit.map(cari).filter(Boolean);
  const Baris = ({ w }) => { const f = pilihan.favorit.includes(w.kode); return (
    <li><button type="button" class="pilih" aria-current={w.kode === pilihan.wilayah ? "true" : undefined} onClick={() => pilihWilayah(w.kode)}>{w.nama}{w.kode === pilihan.wilayah && <Ikon nama="centang" ukuran={20} tebal={2.4} />}</button>
      <button type="button" class="bulat" aria-pressed={f} aria-label={`${f ? "Hapus" : "Simpan"} ${w.nama} ${f ? "dari" : "ke"} favorit`} onClick={() => ubahFavorit(w.kode)}><Ikon nama="bintang" ukuran={23} isi={f} /></button></li>); };
  return <>
    <Awal adegan={kini?.adegan ?? "borobudur"} suasana={suasana} ringkas={!pertama} kelas={pertama ? "pertama" : ""}>
      {pertama ? <><h1 class="sambutan">Cuaca daerahmu, 24 jam ke depan</h1><p class="ringkasan">Peluang hujan, waktu enaknya menjemur, dan peringatan BMKG untuk Jawa Tengah dan DIY.</p></>
        : <div class="kepala"><h1>Pilih daerah</h1><button type="button" class="bulat" aria-label="Tutup" onClick={tutup}><Ikon nama="silang" ukuran={25} /></button></div>}
    </Awal>
    <section class="pita daftar" style={{ background: suasana.pita[0] }}><div class="isi"><div class="badan-pita">
      <button type="button" class="tombol penuh" onClick={lokasi} disabled={status === "mencari"}><Ikon nama="lokasi" ukuran={22} />{status === "mencari" ? "Mencari lokasi…" : "Pakai lokasi saya"}</button>
      <div role="status" ref={jawaban}>{Array.isArray(status) ? <div class="kartu"><strong>Posisimu dekat batas daerah. Kamu sedang di mana?</strong>
        {status.slice(0, 4).map(k => <button key={k} type="button" class="tombol" onClick={() => pilihWilayah(k)}>{cari(k).nama}</button>)}</div>
        : <p class="kecil">{PESAN[status] ?? "Posisimu hanya dipakai di perangkat ini dan tidak dikirim ke mana pun."}</p>}</div>
      <label class="cari"><Ikon nama="cari" ukuran={22} /><input type="search" value={teks} placeholder="Cari kabupaten atau kota" aria-label="Cari kabupaten atau kota" autocomplete="off" enterkeyhint="search" onInput={e => atur(e.currentTarget.value)} /></label>
      <p class="kecil"><Ikon nama="bintang" ukuran={16} tebal={2} /> Ketuk bintangnya untuk menyimpan daerah ke favorit, paling banyak {MAKS_FAVORIT}.</p>
      <p class="kecil pesan" role="status">{pesanFavorit}</p>
      {!teks && favorit.length > 0 && <><h2>Favorit <small>{favorit.length} dari {MAKS_FAVORIT}</small></h2><ul>{favorit.map(w => <Baris key={w.kode} w={w} />)}</ul></>}
      {hasil.length === 0 && <p>Tidak ada daerah bernama "{teks}" di Jawa Tengah dan DIY.</p>}
      {["Jawa Tengah", "DI Yogyakarta"].map(prov => { const isi = hasil.filter(w => w.provinsi === prov); return isi.length > 0 && <div key={prov}><h2>{prov}</h2><ul>{isi.map(w => <Baris key={w.kode} w={w} />)}</ul></div>; })}
    </div></div></section>
  </>;
}
