import { Ikon } from "../komponen/Ikon.jsx";
import { Awal, Pita } from "../komponen/Pemandangan.jsx";
import { hari, pukul, wib } from "../waktu.js";

export function IsiPeringatan({ kini, wilayah, suasana, peringatan, tutup }) {
  const saat = t => `${hari(wib(t).kunci, kini)} pukul ${pukul(t)}`, sehari = p => wib(p.mulai).kunci === wib(p.selesai).kunci;
  return <>
    <Awal adegan={wilayah.adegan} suasana={suasana} ringkas>
      <div class="kepala"><h1>Peringatan dini</h1><button type="button" class="bulat" aria-label="Tutup" onClick={tutup}><Ikon nama="silang" ukuran={25} /></button></div>
    </Awal>
    <Pita urutan={0} suasana={suasana}>
      {peringatan.daftar.map(p => (
        <article key={p.id} class="surat">
          <h2>{p.judul}</h2>
          <p class="kecil">Berlaku {saat(p.mulai)} sampai {sehari(p) ? pukul(p.selesai) : saat(p.selesai)}</p>
          <p class="resmi">{p.isi}</p>
          <p class="kecil">Teks asli dari BMKG (Badan Meteorologi, Klimatologi, dan Geofisika), ditampilkan karena {wilayah.nama} termasuk daerahnya.</p>
          {p.gambar && <a class="tautan" href={p.gambar} target="_blank" rel="noopener noreferrer">Buka infografis BMKG <Ikon nama="keluar" ukuran={18} /></a>}
        </article>
      ))}
      {!peringatan.daftar.length && <p>{peringatan.belum ? "Peringatan BMKG belum bisa diperiksa. Lihat langsung di situs BMKG bila cuaca memburuk." : `Tidak ada peringatan dini BMKG yang berlaku untuk ${wilayah.nama}.`}</p>}
      <a class="tautan" href="https://www.bmkg.go.id/peringatan-dini/curah-hujan/nowcasting" target="_blank" rel="noopener noreferrer">Semua peringatan di situs BMKG <Ikon nama="keluar" ukuran={18} /></a>
    </Pita>
  </>;
}
