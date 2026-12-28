import { ALAMAT, SEGAR, useBerkas } from "../data.js";
import { Grafik, Rincian } from "../komponen/Grafik.jsx";
import { Ikon } from "../komponen/Ikon.jsx";
import { Awal, Pita } from "../komponen/Pemandangan.jsx";
import { angka, besar, geser, hari, isiTanggal, keteranganData, pukul, tanggal, umurJam, wib } from "../waktu.js";

const KEGIATAN = { jemur: "Menjemur", olahraga: "Olahraga", motor: "Naik motor" };
export const WARNA = { model: "#ffffff", bmkg: "#cc9000", kemarin: "#4796ea", nyata: "#e56a3c" };      // terpisah jelas bagi mata buta warna
const kalimat = s => s ? s[0].toUpperCase() + s.slice(1).toLowerCase() : "–";

/** Baris nama wilayah di atas tiap halaman; ketuk untuk mengganti wilayah. */
export function Kepala({ wilayah, bawah, children }) {
  return (
    <div class="kepala">
      <a href="#/wilayah" class="nama">
        <span>{wilayah.nama} <Ikon nama="bawah" ukuran={20} tebal={2.4} /><span class="tersembunyi">, ganti daerah. </span></span>
        {bawah && <small>{bawah}</small>}
      </a>
      {children}
    </div>
  );
}

function Tetes({ peluang, urutan }) {
  const y = 64 * (1 - peluang / 100), bentuk = "M26 1C26 1 49 27 49 42A23 22 0 0 1 3 42C3 27 26 1 26 1Z";
  return (
    <svg class="tetes" width="54" height="66" viewBox="-1 -1 54 66" aria-hidden="true">
      <clipPath id={`tetes${urutan}`}><path d={bentuk} /></clipPath>
      <g clip-path={`url(#tetes${urutan})`}><path fill="#fff" fill-opacity=".15" d="M0 0H52V65H0Z" /><path class="air" style={{ "--n": urutan }} d={`M0 ${y}q13-4 26 0t26 0V66H0Z`} /></g>
      <path fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="1.600" d={bentuk} />
    </svg>
  );
}

function Peringatan({ daftar, belum, kini }) {
  return <>
    {daftar.map(p => (
      <a key={p.id} class="peringatan" href="#/peringatan">
        <Ikon nama="awas" ukuran={28} tebal={2} />
        <span><strong>Peringatan dini BMKG {new Date(p.mulai) > kini ? `pukul ${pukul(p.mulai)}–` : "sampai "}{pukul(p.selesai)}</strong><span>{p.judul}</span></span>
        <Ikon nama="kanan" ukuran={20} tebal={2.2} />
      </a>
    ))}
    {belum && <p class="catatan"><Ikon nama="awas" ukuran={18} /> Peringatan BMKG belum bisa diperiksa</p>}
  </>;
}

function saran(e, kini) {
  const a = new Date(e.mulai), b = new Date(e.selesai), rentang = `${hari(wib(a).kunci, kini)} ${pukul(a)}–${pukul(b)}`;
  if (b <= kini) return ["Sudah lewat", `Tadinya ${rentang}, ${e.alasan}`];
  const kapan = a <= kini ? `sekarang sampai ${pukul(b)}` : rentang;
  return e.baik ? [besar(kapan), besar(e.alasan)] : ["Belum ada waktu yang pas", `Paling mending ${kapan}, ${e.alasan}`];
}

export function Beranda({ kini, wilayah, suasana, berkas, sekarang, peringatan, pilihan, ubahFavorit }) {
  const d = berkas.isi, akurasi = useBerkas(d && ALAMAT.akurasi, kini, SEGAR.harian).isi, favorit = pilihan.favorit.includes(wilayah.kode);
  const jam = d ? umurJam(d.terbit, kini) : 0, lama = d && kini - new Date(d.terbit) > 3 * 36e5, habis = jam >= 24, meleset = akurasi?.wilayah[wilayah.kode]?.["7"]?.t[0];
  const jendela = d?.hujan.map((p, i) => {
    const slot = d.bmkg?.slot.filter(s => Math.floor((s[0] - 1) / 6) === i) ?? [];
    return { p, teks: [0, 6].map(k => pukul(geser(d.terbit, 6 * i + k)).slice(0, 2)).join("–"), lewat: jam >= 6 * (i + 1), bmkg: kalimat(d.bmkg?.hujan[i] || slot.at(-1)?.[4]) };
  });
  return <>
    <Awal adegan={wilayah.adegan} suasana={suasana} kelas={habis || berkas.gagal && !d ? "penuh" : ""}>
      <Kepala wilayah={wilayah} bawah={d ? keteranganData(d.terbit, kini) : "Cuaca 24 jam ke depan"}>
        <button type="button" class="favorit" aria-pressed={favorit} onClick={() => ubahFavorit(wilayah.kode)}><Ikon nama="bintang" ukuran={25} isi={favorit} />Favorit</button>
      </Kepala>
      <Peringatan {...peringatan} kini={kini} />
      {lama && !habis && <p class="catatan"><Ikon nama="jam" ukuran={18} /> Data lama, cuacanya bisa sudah berubah</p>}
      {d && berkas.gagal && <p class="catatan"><Ikon nama="jam" ukuran={18} /> Belum tersambung, ini data terakhir</p>}
      {!d ? <div class="utama" role="status">
          <h1 class="derajat" aria-hidden="true"><span>–°</span></h1>
          <p class="ringkasan">{berkas.gagal ? "Data belum bisa diambil. Periksa internetmu, lalu coba lagi." : "Mengambil data…"}</p>
          {berkas.gagal && <button type="button" class="tombol" onClick={() => location.reload()}>Coba lagi</button>}
        </div>
        : habis ? <div class="utama"><p class="ringkasan besar">Data ini sudah lebih dari 24 jam, jadi tidak bisa dipakai lagi. Sambungkan internet, lalu buka ulang.</p></div>
        : <div class="utama">
            <h1 class="derajat" aria-label={`Sekarang ${angka(sekarang.t)} derajat`}><span>{angka(sekarang.t)}°</span></h1>
            <p class="langit-kini">{sekarang.langit}, terasa {angka(sekarang.terasa)}°</p>
            <p class="ringkasan">{isiTanggal(d.ringkasan[Math.floor(jam / 6)], kini)}</p>
          </div>}
    </Awal>
    {d && !habis && <>
      <Pita urutan={0} suasana={suasana} judul="Peluang hujan">
        <ol class="jendela">
          {jendela.map((w, i) => <li key={i} class={w.lewat ? "lewat" : ""}><Tetes peluang={w.p} urutan={i} /><strong>{w.p}%</strong><span>{w.lewat ? "lewat" : w.teks}</span></li>)}
        </ol>
        <p class="kecil">Kemungkinan hujan tiap 6 jam, misalnya pukul <span class="utuh">{jendela[0].teks}</span>. Makin penuh tetesnya, makin besar peluangnya.</p>
        {d.bmkg ? <><p class="menurut">Menurut BMKG pada jam yang sama</p><ol class="jendela bmkg">{jendela.map((w, i) => <li key={i} class={w.lewat ? "lewat" : ""}>{w.bmkg}</li>)}</ol></>
          : <p class="kecil">Prakiraan BMKG untuk daerah ini belum tersedia.</p>}
      </Pita>
      <Pita urutan={1} suasana={suasana} judul="Kapan enaknya" keterangan="Waktu terbaik dalam 24 jam ke depan. Lingkaran hijau artinya cocok.">
        <ul class="kegiatan">
          {d.enaknya.map(e => { const [kapan, alasan] = saran(e, kini), baik = e.baik && new Date(e.selesai) > kini;
            return <li key={e.id}><span class={baik ? "tanda baik" : "tanda"}><Ikon nama={e.id} ukuran={27} /></span><div><span class="kecil">{KEGIATAN[e.id]}</span><strong>{kapan}</strong><span class="kecil">{alasan}</span></div></li>; })}
        </ul>
      </Pita>
      <Pita urutan={2} suasana={suasana} judul="Suhu 24 jam ke depan" keterangan="Sentuh garisnya untuk membaca suhu pada jam tertentu.">
        <Grafik judul="Suhu 24 jam ke depan" mulai={d.terbit} kini={kini} seri={[
          { nama: "Prediksi ini", warna: WARNA.model, gaya: "utuh", titik: [[0, d.kini.t], ...d.seri.model.t.map((v, i) => [i + 1, v])] },
          { nama: "BMKG", warna: WARNA.bmkg, gaya: "titik", bulatan: true, titik: d.bmkg?.slot.map(s => [s[0], s[1]]) ?? [] }]} />
        <Rincian judul="Lihat per jam" kolom={["Jam", "Suhu", "Terasa", "Lembap", "Awan"]}
          baris={d.seri.model.t.map((t, i) => [`${besar(hari(wib(geser(d.terbit, i + 1)).kunci, kini))} ${pukul(geser(d.terbit, i + 1))}`, `${angka(t)}°`, `${angka(d.terasa[i])}°`, `${angka(d.seri.model.rh[i])}%`, `${angka(d.seri.model.cc[i])}%`])} />
      </Pita>
      <Pita urutan={3} suasana={suasana}>
        {meleset != null && <p class="penutup">{kini - new Date(akurasi.dihitung) < 48 * 36e5 ? "Seminggu terakhir" : `Dalam seminggu sampai ${tanggal(wib(akurasi.dihitung).kunci)}`}, suhu di sini meleset <span class="utuh">rata-rata {angka(meleset, 1)}°.</span></p>}
        <a class="tautan" href="#/akurasi">Lihat akurasinya</a>
        <details class="rincian"><summary>Arti angka dan gambarnya</summary>
          <ul class="butir">
            <li><b>Data pukul {pukul(d.terbit)}</b> adalah jam data cuaca terakhir yang dipakai untuk menghitung prediksinya.</li>
            <li><b>Angka besar</b> adalah suhu sekarang menurut data model, bukan dari termometer.</li>
            <li><b>Terasa</b> adalah suhu yang dirasakan badan. Makin lembap udaranya, makin gerah rasanya.</li>
            <li><b>Gerimis</b> berarti kurang dari 1 mm dalam sejam, dan <b>hujan lebat</b> 10 mm atau lebih.</li>
            <li><b>Kartu kuning</b> hanya muncul bila ada peringatan dini resmi dari BMKG untuk daerahmu.</li>
            <li><b>Pemandangannya</b> mengikuti daerah yang dipilih, cuacanya, dan jam sekarang.</li>
          </ul></details>
        <p class="kecil">Hasil penelitian, bukan prakiraan resmi. Data dari ECMWF lewat Open-Meteo dan dari BMKG.</p>
      </Pita>
    </>}
  </>;
}
