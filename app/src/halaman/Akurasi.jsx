import { useState } from "preact/hooks";
import { MANDIRI } from "#minta";
import { ALAMAT, SEGAR, useBerkas } from "../data.js";
import { Grafik, Pilihan, Rincian } from "../komponen/Grafik.jsx";
import { Ikon } from "../komponen/Ikon.jsx";
import { Awal, Pita } from "../komponen/Pemandangan.jsx";
import { angka, besar, geser, hari, pukul, tanggal, wib } from "../waktu.js";
import { Kepala, WARNA } from "./Beranda.jsx";

const VARIABEL = [["t", "Suhu", "°", 1], ["rh", "Kelembapan", " poin", 1], ["cc", "Tutupan awan", " poin", 1]];

function Banding({ judul, satuan, desimal, baris, maks }) {
  return (
    <div class="banding"><h3>{judul}</h3>
      {baris.map(([nama, nilai, warna]) => <div key={nama}><span>{nama}</span><b>{angka(nilai, desimal)}{satuan}</b><i style={{ width: `${Math.max(2, 100 * nilai / maks)}%`, background: warna }} /></div>)}
    </div>
  );
}

export function Akurasi({ kini, wilayah, suasana, berkas }) {
  const { isi: a, gagal } = useBerkas(ALAMAT.akurasi, kini, SEGAR.harian), lalu = useBerkas(ALAMAT.akurasiWilayah(wilayah.kode), kini, SEGAR.banding).isi, d = berkas.isi;
  const [periode, aturPeriode] = useState("7"), [v1, ubahV1] = useState("t"), [v2, ubahV2] = useState("t");
  const galat = a?.wilayah[wilayah.kode]?.[periode], kalah = galat && VARIABEL.filter(([k]) => galat[k][0] >= galat[k][1]).map(([, n]) => n.toLowerCase());
  const DUA = [["t", "Suhu"], ["rh", "Kelembapan"]], satuan = v => v === "t" ? "°" : "%";
  const jendela = (terbit, i) => [0, 6].map(k => pukul(geser(terbit, 6 * i + k)).slice(0, 2)).join("–");
  return <>
    <Awal adegan={wilayah.adegan} suasana={suasana} ringkas><h1 class="tersembunyi">Akurasi</h1><Kepala wilayah={wilayah} bawah="Seberapa tepat prediksinya?" /></Awal>
    <Pita urutan={0} suasana={suasana} judul="Rata-rata meleset" keterangan={galat && `Dari ${a.terbit[periode]} kali prediksi terbit sampai ${hari(wib(a.dihitung).kunci, kini)}. Makin pendek batangnya, makin tepat.`}>
      <Pilihan nama="Periode" nilai={periode} ubah={aturPeriode} daftar={[["7", "7 hari"], ["30", "30 hari"]]} />
      {galat ? <>
        {VARIABEL.map(([k, n, s, ds]) => <Banding key={k} judul={n} satuan={s} desimal={ds} maks={Math.max(...galat[k])} baris={[["Prediksi ini", galat[k][0], WARNA.model], ["Sama seperti kemarin", galat[k][1], WARNA.kemarin]]} />)}
        {kalah.length > 0 && <p>Untuk {kalah.join(" dan ")}, menebak "sama seperti kemarin" justru lebih tepat atau sama tepatnya di periode ini.</p>}
        <p class="kecil">"Sama seperti kemarin" adalah tebakan paling sederhana, dipakai sebagai pembanding. Poin adalah selisih angka persennya, misalnya disebut 80% dan nyatanya 84% berarti meleset 4 poin. Kenyataannya diambil dari data ECMWF, bukan alat ukur.</p>
      </> : <p>{gagal ? "Data akurasi belum bisa diambil. Periksa internetmu." : a ? "Belum ada data akurasi untuk daerah ini." : "Mengambil data…"}</p>}
    </Pita>
    {lalu && <Pita urutan={1} suasana={suasana} judul="Prediksi lawan kenyataan" keterangan={`Prediksi ${lalu.ulang ? "dari data" : "terbit"} ${hari(wib(lalu.terbit).kunci, kini)} pukul ${pukul(lalu.terbit)}, yang 24 jamnya sudah lewat${lalu.ulang ? ", dihitung ulang di HP ini" : ""}. Makin berimpit garisnya, makin tepat.`}>
      <Pilihan nama="Yang ditampilkan" nilai={v1} ubah={ubahV1} daftar={DUA} />
      <Grafik key={v1} judul={`${v1 === "t" ? "Suhu" : "Kelembapan"}, prediksi lawan kenyataan`} mulai={lalu.terbit} kini={kini} satuan={satuan(v1)} seri={[
        { nama: "Prediksi ini", warna: WARNA.model, gaya: "utuh", titik: lalu[v1].prediksi.map((x, i) => [i + 1, x]) },
        { nama: "Kenyataan", warna: WARNA.nyata, gaya: "putus", titik: lalu[v1].nyata.map((x, i) => [i + 1, x]) }]} />
      <h3>Peluang hujan waktu itu, dan yang terjadi</h3>
      <ol class="cek">{lalu.hujan.map((p, i) => <li key={i}><span class="kecil">{jendela(lalu.terbit, i)}</span><strong>{p}%</strong><span class={lalu.hujan_nyata[i] ? "turun ya" : "turun"}>{lalu.hujan_nyata[i] ? "Hujan" : "Tidak"}</span></li>)}</ol>
      <p class="kecil">"Hujan" di sini berarti minimal 1 mm menurut data ECMWF, karena alat ukur tidak ada di semua daerah.</p>
      <Rincian judul="Lihat per jam" kolom={["Jam", "Suhu", "Nyata", "Lembap", "Nyata"]} baris={lalu.t.prediksi.map((x, i) => [`${besar(hari(wib(geser(lalu.terbit, i + 1)).kunci, kini))} ${pukul(geser(lalu.terbit, i + 1))}`, `${angka(x, 1)}°`, `${angka(lalu.t.nyata[i], 1)}°`, `${angka(lalu.rh.prediksi[i])}%`, `${angka(lalu.rh.nyata[i])}%`])} />
    </Pita>}
    {a?.hujan.length > 0 && <Pita urutan={2} suasana={suasana} judul="Kalau disebut 70%, benar hujan?" keterangan="Dicocokkan dengan laporan hujan di bandara Semarang dan YIA, 2025–2026. Idealnya kedua tanda berimpit.">
      <ul class="jujur">{a.hujan.map(g => <li key={g.disebut}>
        <svg viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><path d="M0 5H100" /></svg>
        <i class="disebut" style={{ left: `${g.disebut}%` }} /><i class="terjadi" style={{ left: `${g.terjadi}%` }} /><span>Disebut {g.disebut}%, hujan turun {g.terjadi}%</span></li>)}</ul>
      <p class="kunci"><span><i class="disebut" />Peluang yang disebut</span><span><i class="terjadi" />Seberapa sering hujan turun</span></p>
    </Pita>}
    {d && <Pita urutan={3} suasana={suasana} judul="Bandingkan prakiraan" keterangan="24 jam ke depan menurut tiga cara.">
      <Pilihan nama="Yang dibandingkan" nilai={v2} ubah={ubahV2} daftar={DUA} />
      <Grafik key={v2} judul={`Perbandingan ${v2 === "t" ? "suhu" : "kelembapan"} 24 jam ke depan`} mulai={d.terbit} kini={kini} satuan={satuan(v2)} seri={[
        { nama: "Prediksi ini", warna: WARNA.model, gaya: "utuh", titik: [[0, d.kini[v2]], ...d.seri.model[v2].map((x, i) => [i + 1, x])] },
        { nama: "Sama seperti kemarin", warna: WARNA.kemarin, gaya: "putus", titik: d.seri.kemarin[v2].map((x, i) => [i + 1, x]) },
        { nama: "BMKG", warna: WARNA.bmkg, gaya: "titik", bulatan: true, titik: d.bmkg?.slot.map(s => [s[0], s[v2 === "t" ? 1 : 2]]) ?? [] }]} />
      {!d.bmkg && <p class="kecil">Prakiraan BMKG untuk daerah ini belum tersedia, jadi garisnya tidak ada.</p>}
      <Rincian judul="Lihat per jam" kolom={["Jam", "Prediksi ini", "Kemarin", "BMKG"]} baris={d.seri.model[v2].map((x, i) => {
        const w = geser(d.terbit, i + 1), b = d.bmkg?.slot.find(s => s[0] === i + 1)?.[v2 === "t" ? 1 : 2], tulis = (n, ds) => n == null ? "–" : `${angka(n, ds)}${satuan(v2)}`, ds = v2 === "t" ? 1 : 0;
        return [`${besar(hari(wib(w).kunci, kini))} ${pukul(w)}`, tulis(x, ds), tulis(d.seri.kemarin[v2][i], ds), tulis(b, 0)]; })} />
    </Pita>}
    {a?.stasiun.length > 0 && <Pita urutan={3} suasana={suasana} judul="Dibandingkan BMKG, dengan alat ukur" keterangan="Hanya di dua bandara, karena di sana ada alat ukur sehingga perbandingannya adil.">
      {a.stasiun.map(s => { const maks = Math.max(...s.t); return <div key={s.kode} class="bandara">
        <Banding judul={s.nama} satuan="°" desimal={1} maks={maks} baris={[["Prediksi ini", s.t[0], WARNA.model], ["BMKG", s.t[1], WARNA.bmkg]]} />
        <p class="kecil">Suhu meleset rata-rata, {s.n} jam yang sama, {tanggal(wib(s.dari).kunci)} sampai {tanggal(wib(s.sampai).kunci)}.</p></div>; })}
    </Pita>}
    <Pita urutan={3} suasana={suasana}><p class="kecil">{a && `${MANDIRI ? "Rata-ratanya dihitung" : "Dihitung"} ${hari(wib(a.dihitung).kunci, kini)} pukul ${pukul(a.dihitung)}${MANDIRI ? " dan diperbarui bersama versi aplikasinya" : ""}. `}Hasil penelitian, bukan prakiraan resmi.</p><a class="tautan" href="#/tentang">Cara kerjanya <Ikon nama="kanan" ukuran={18} /></a></Pita>
  </>;
}
