import { useEffect, useState } from "preact/hooks";
import { MANDIRI } from "#minta";
import { Awal, Pita } from "../komponen/Pemandangan.jsx";

const Saklar = ({ nama, keterangan, nilai, ubah }) => (
  <label class="saklar"><span><strong>{nama}</strong><span class="kecil">{keterangan}</span></span><input type="checkbox" role="switch" checked={nilai} onChange={e => ubah(e.currentTarget.checked)} /></label>
);
const Luar = ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>;

let ajakan = null;                                       // Chrome menyediakan tombol pasang lewat peristiwa ini
addEventListener("beforeinstallprompt", e => { e.preventDefault(); ajakan = e; dispatchEvent(new Event("bisapasang")); });

export function Tentang({ wilayah, suasana, hemat, redup, ubah }) {
  const [bisa, atur] = useState(!!ajakan), terpasang = matchMedia("(display-mode: standalone)").matches;
  useEffect(() => { const f = () => atur(true); addEventListener("bisapasang", f); return () => removeEventListener("bisapasang", f); }, []);
  const pasang = async () => { ajakan.prompt(); await ajakan.userChoice; ajakan = null; atur(false); };
  return <>
    <Awal adegan={wilayah.adegan} suasana={suasana} ringkas><div class="kepala"><div class="nama"><h1>Tentang WhoCry</h1><small>Hasil penelitian, bukan prakiraan resmi</small></div></div></Awal>
    <Pita urutan={0} suasana={suasana}>
      <p>WhoCry memperkirakan cuaca 24 jam ke depan untuk 35 kabupaten/kota di Jawa Tengah dan 5 di DIY. Aplikasi ini bagian dari penelitian skripsi. Untuk urusan keselamatan, ikuti <Luar href="https://www.bmkg.go.id">BMKG</Luar>.</p>
    </Pita>
    <Pita urutan={1} suasana={suasana} judul="Pengaturan">
      <Saklar nama="Mode hemat" keterangan="Tanpa animasi angin. Menghemat baterai dan kuota." nilai={hemat} ubah={x => ubah({ hemat: x })} />
      <Saklar nama="Mode gelap" keterangan="Warna siang dibuat lebih redup." nilai={redup} ubah={x => ubah({ redup: x })} />
      {!terpasang && !MANDIRI && <div class="pasang"><strong>Pasang di HP</strong>{bisa ? <><span class="kecil">Dibuka dari layar utama seperti aplikasi biasa, dan tetap bisa dibuka tanpa sinyal.</span><button type="button" class="tombol" onClick={pasang}>Pasang</button></>
        : <span class="kecil">Buka menu browser, lalu pilih "Instal aplikasi" atau "Tambahkan ke layar utama".</span>}</div>}
    </Pita>
    <Pita urutan={2} suasana={suasana} judul="Cara kerjanya">
      <ol class="langkah">
        <li>Data cuaca terbaru 40 daerah diambil dari model cuaca ECMWF lewat <span class="utuh">Open-Meteo</span>.</li>
        <li>Model GRU, sejenis kecerdasan buatan, membaca 24 jam terakhir di daerahmu dan sekitarnya, lalu memperkirakan 24 jam berikutnya.{MANDIRI && " Hitungannya dikerjakan di HP ini, tanpa server."}</li>
        <li>Hasilnya dirata-rata dengan prakiraan ECMWF. Dalam pengujian 2025–2026, rata-rata ini lebih tepat daripada masing-masing.</li>
        <li>Perkiraan hujannya diubah menjadi peluang per 6 jam, disesuaikan dengan hujan yang dilaporkan bandara Semarang pada 2024.</li>
      </ol>
    </Pita>
    <Pita urutan={3} suasana={suasana} judul="Yang perlu kamu tahu">
      <ul class="butir">
        <li>Angka "sekarang" berasal dari data model, bukan alat ukur di tempatmu. Termometer di rumah bisa menunjukkan angka lain.</li>
        <li>Tiap kabupaten diwakili satu titik di sekitar ibu kotanya. Di lereng gunung atau pantai, cuacanya bisa berbeda.</li>
        <li>Peluang hujan 40% berarti: dari 10 kali peluang itu disebut, sekitar 4 kali memang turun hujan di satu tempat dalam 6 jam itu, sekecil apa pun.</li>
        <li>Peluang itu baru dicocokkan di dua bandara di dataran rendah. Untuk pegunungan, belum tentu cocok.</li>
        <li>Hujan lebat jarang tertebak oleh model ini, jadi peringatannya diambil langsung dari BMKG.</li>
        <li>Bulan digambar sesuai fasenya hari itu, dan matahari mengikuti jam terbit dan terbenamnya.</li>
      </ul>
    </Pita>
    <Pita urutan={3} suasana={suasana} judul="Sumber data">
      <ul class="butir">
        <li><Luar href="https://open-meteo.com">Open-Meteo</Luar> (model ECMWF IFS) untuk cuaca dan angin, lisensi CC BY 4.0</li>
        <li><Luar href="https://www.bmkg.go.id">BMKG</Luar> untuk prakiraan pembanding dan peringatan dini</li>
        <li><Luar href="https://mesonet.agron.iastate.edu">Iowa Environmental Mesonet</Luar> untuk laporan cuaca bandara</li>
        <li><Luar href="https://www.geoboundaries.org">geoBoundaries</Luar> dan BPS untuk batas wilayah, lisensi CC BY 3.0 IGO</li>
        <li>Huruf Plus Jakarta Sans oleh Tokotype, lisensi SIL OFL 1.1</li>
      </ul>
    </Pita>
    <Pita urutan={3} suasana={suasana} judul="Privasi">
      <ul class="butir">
        <li>Tidak ada akun, iklan, atau pelacak. Daerah pilihan dan favoritmu hanya disimpan di perangkat ini.</li>
        <li>Lokasi hanya dibaca saat kamu mengetuk "Pakai lokasi saya". Posisinya dipakai di perangkat ini untuk mencari daerahmu, tanpa disimpan atau dikirim.</li>
        {MANDIRI && <li>Aplikasi ini hanya bisa menghubungi Open-Meteo dan BMKG. Seperti saat membuka situs biasa, keduanya bisa melihat alamat internetmu, dan BMKG bisa tahu daerah yang kamu pilih.</li>}
      </ul>
      {MANDIRI && <p class="kecil">Versi {__VERSI__}. Versi yang lebih baru menggantikan yang lama, dan pilihanmu tetap tersimpan.</p>}
    </Pita>
  </>;
}
