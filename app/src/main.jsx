import { render } from "preact";
import { useEffect, useErrorBoundary, useLayoutEffect, useMemo, useState } from "preact/hooks";
import { MANDIRI } from "#minta";
import "./gaya.css";
import { ALAMAT, MAKS_FAVORIT, SEGAR, useBerkas, usePilihan, useSekarang } from "./data.js";
import { Akurasi } from "./halaman/Akurasi.jsx";
import { Beranda } from "./halaman/Beranda.jsx";
import { IsiPeringatan } from "./halaman/Peringatan.jsx";
import { Peta } from "./halaman/Peta.jsx";
import { PilihWilayah } from "./halaman/PilihWilayah.jsx";
import { Tentang } from "./halaman/Tentang.jsx";
import { Ikon } from "./komponen/Ikon.jsx";
import { keadaanLangit, suasana as hitungSuasana } from "./suasana.js";
import { campur } from "./warna.js";
import { umurJam } from "./waktu.js";
import { cari } from "./wilayah.js";

const MENU = [["", "beranda", "Beranda"], ["peta", "peta", "Peta"], ["akurasi", "akurasi", "Akurasi"], ["tentang", "tentang", "Tentang"]];
const JUDUL = { peta: "Peta", akurasi: "Akurasi", tentang: "Tentang", wilayah: "Pilih daerah", peringatan: "Peringatan dini" };
const cocok = q => matchMedia(q).matches;
const HEMAT = !!navigator.connection?.saveData || cocok("(prefers-reduced-motion: reduce)"), REDUP = cocok("(prefers-color-scheme: dark)");

// ---------- Pindah halaman lewat alamat #/..., jadi tombol kembali di ponsel bekerja seperti biasa ----------

const bacaRute = () => { const r = location.hash.replace(/^#\/?/, ""); return JUDUL[r] ? r : ""; };
let pernahPindah = false;
const buka = rute => { location.hash = `#/${rute}`; };
/** Menutup halaman pilih daerah atau peringatan: kembali ke halaman sebelumnya. */
const tutup = () => pernahPindah ? history.back() : location.replace("#/");

function useRute() {
  const [rute, atur] = useState(bacaRute);
  useEffect(() => {
    const pindah = () => { pernahPindah = true; atur(bacaRute()); };
    addEventListener("hashchange", pindah);
    return () => removeEventListener("hashchange", pindah);
  }, []);
  useLayoutEffect(() => { if (pernahPindah) { scrollTo(0, 0); document.querySelector("main")?.focus({ preventScroll: true }); } }, [rute]);
  return rute;
}

// ---------- Tirai pembuka (index.html dan gaya.css). Terangkat setelah judulnya terbit dan datanya siap, atau bila diketuk ----------

const akar = document.documentElement, TERCEPAT = 1100, TERLAMA = 3200;      // ms sejak aplikasi dibuka
let jadwal;
function bukaTirai() {
  clearTimeout(jadwal);
  akar.toggleAttribute("data-terbuka", true);
  setTimeout(() => { document.getElementById("tirai")?.remove(); akar.toggleAttribute("data-pernah", true); }, 2300);
}
const angkatTirai = () => { jadwal ??= setTimeout(bukaTirai, akar.hasAttribute("data-hemat") ? 0 : Math.max(0, TERCEPAT - performance.now())); };
document.getElementById("tirai").addEventListener("pointerdown", bukaTirai);
setTimeout(angkatTirai, Math.max(0, TERLAMA - performance.now()));

function Aplikasi() {
  const [galat] = useErrorBoundary(e => console.error(e));
  const [pilihan, ubah] = usePilihan(), rute = useRute(), [batas, aturBatas] = useState(0), [pesanFavorit, pesan] = useState("");
  const kini = useSekarang(batas), wilayah = cari(pilihan.wilayah), hemat = pilihan.hemat ?? HEMAT, redup = pilihan.redup ?? REDUP;
  const berkas = useBerkas(wilayah && ALAMAT.wilayah(wilayah.kode), kini, SEGAR.terbit), resmi = useBerkas(wilayah && ALAMAT.peringatan, kini, SEGAR.peringatan);

  const peringatan = useMemo(() => {
    const semua = resmi.isi?.peringatan.filter(p => new Date(p.selesai) > kini) ?? [];
    return { daftar: semua.filter(p => p.wilayah.includes(pilihan.wilayah)), belum: !!resmi.selesai && (resmi.gagal || !resmi.isi?.lengkap) };
  }, [resmi, kini, pilihan.wilayah]);
  useEffect(() => aturBatas(Math.min(...peringatan.daftar.map(p => +new Date(p.selesai)), 8.64e15)), [peringatan]);       // hilang tepat saat berakhir

  // Keadaan jam ini: nilai awal pada jam terbit, sesudahnya prediksi untuk jam yang sedang berjalan.
  const d = berkas.isi, j = d ? umurJam(d.terbit, kini) : 0, dari = (kunci, deret = d.seri.model[kunci]) => j === 0 ? d.kini[kunci] : deret[j - 1];
  const awan = d && dari("cc"), hujan = d && dari("p"), sekarang = d && { t: dari("t"), terasa: dari("terasa", d.terasa), langit: keadaanLangit(awan, hujan) };
  const suasana = useMemo(() => hitungSuasana(kini, d ? { awan, hujan } : {}, redup), [kini, awan, hujan, redup]);

  useLayoutEffect(() => {
    const gaya = akar.style, { langit } = suasana.palet;
    langit.forEach((w, i) => gaya.setProperty(`--langit${i}`, w));
    suasana.pita.forEach((w, i) => gaya.setProperty(`--pita${i}`, w));
    gaya.setProperty("--air", campur("#9edcff", langit[1], 0.14));
    document.querySelector("meta[name=theme-color]").content = langit[4];
  }, [suasana]);
  useLayoutEffect(() => { akar.toggleAttribute("data-hemat", hemat); }, [hemat]);
  useEffect(() => { if (!wilayah || berkas.isi || berkas.selesai || galat) angkatTirai(); }, [wilayah, berkas, galat]);
  useEffect(() => { document.title = [JUDUL[rute] ?? wilayah?.nama, "WhoCry"].filter(Boolean).join(", "); }, [rute, wilayah]);

  const pilih = kode => { ubah({ wilayah: kode }); pesan(""); scrollTo(0, 0); };
  const ubahFavorit = kode => {
    const ada = pilihan.favorit.includes(kode);
    if (!ada && pilihan.favorit.length >= MAKS_FAVORIT) {
      pesan(`Favorit sudah ${MAKS_FAVORIT}. Hapus satu dulu untuk menyimpan ${cari(kode).nama}.`);
      if (rute !== "wilayah") buka("wilayah");
    } else { ubah({ favorit: ada ? pilihan.favorit.filter(k => k !== kode) : [...pilihan.favorit, kode] }); pesan(""); }
  };
  if (galat) return <main class="rusak"><h1>Ada yang tidak beres</h1><p>Coba muat ulang halamannya.</p><button type="button" class="tombol" onClick={() => location.reload()}>Muat ulang</button></main>;

  const umum = { kini, wilayah, suasana }, memilih = !wilayah || rute === "wilayah";
  return <>
    <main tabIndex="-1">
      {memilih ? <PilihWilayah suasana={suasana} pilihan={pilihan} ubahFavorit={ubahFavorit} pesanFavorit={pesanFavorit} tutup={tutup} pilihWilayah={k => { pilih(k); if (rute === "wilayah") tutup(); }} />
        : rute === "peta" ? <Peta {...umum} hemat={hemat} pilihWilayah={k => { pilih(k); buka(""); }} />
        : rute === "akurasi" ? <Akurasi {...umum} berkas={berkas} />
        : rute === "tentang" ? <Tentang {...umum} hemat={hemat} redup={redup} ubah={ubah} />
        : rute === "peringatan" ? <IsiPeringatan {...umum} peringatan={peringatan} tutup={tutup} />
        : <Beranda {...umum} berkas={berkas} sekarang={sekarang} peringatan={peringatan} pilihan={pilihan} ubahFavorit={ubahFavorit} />}
    </main>
    {wilayah && <nav class="menu" aria-label="Halaman">
      {MENU.map(([r, ikon, nama]) => <a key={r} href={`#/${r}`} aria-current={rute === r ? "page" : undefined}><Ikon nama={ikon} ukuran={25} /><span>{nama}</span></a>)}
    </nav>}
  </>;
}

render(<Aplikasi />, document.getElementById("app"));
if (import.meta.env.PROD && !MANDIRI) addEventListener("load", () => navigator.serviceWorker?.register("/sw.js"));
