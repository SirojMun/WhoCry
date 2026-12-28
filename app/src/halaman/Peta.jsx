import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { kataAngin, medanAngin, putarAngin } from "../angin.js";
import { ALAMAT, SEGAR, useBerkas } from "../data.js";
import { Pilihan, useLebar } from "../komponen/Grafik.jsx";
import { Ikon } from "../komponen/Ikon.jsx";
import { Awal } from "../komponen/Pemandangan.jsx";
import { angka, besar, geser, hari, keteranganData, pukul, umurJam, wib } from "../waktu.js";
import { cari, pendek, peta, WILAYAH } from "../wilayah.js";
import { deret, kontras } from "../warna.js";

const TEPI = 56, LEBAR = peta.lebar + 2 * TEPI, TINGGI = peta.tinggi + 2 * TEPI;
const UBAHAN = {     // warna: nilai rendah -> tinggi, satu nada, makin gelap makin tinggi
  t: { nama: "Suhu", arti: "Makin gelap warnanya, makin panas.", satuan: "°", warna: ["#fff3cf", "#fbc05f", "#e27a2c", "#8f2f12"] },
  hujan: { nama: "Hujan", judul: "Peluang hujan", arti: "Makin gelap warnanya, makin mungkin hujan.", satuan: "%", warna: ["#eaf5ff", "#9accf5", "#3f86d6", "#123c88"], batas: [0, 100] },
  rh: { nama: "Lembap", judul: "Kelembapan", arti: "Makin gelap warnanya, makin lembap udaranya.", satuan: "%", warna: ["#e6f8ef", "#8fd6c0", "#2f9a8c", "#0a4a4c"], batas: [40, 100] },
  cc: { nama: "Awan", judul: "Tutupan awan", arti: "Makin gelap warnanya, makin mendung.", satuan: "%", warna: ["#f6f5fc", "#c3bfdf", "#817bb0", "#3a3566"], batas: [0, 100] },
};
const jendela = j => Math.min(3, Math.floor(j / 6));              // jendela 6 jam yang memuat jam itu
const PIKSEL = LEBAR / 352;                                      // satuan peta untuk 1 piksel di ponsel selebar 360 px; letak angkanya disusun untuk ukuran ini (alat/peta.mjs)

export function Peta({ kini, wilayah, suasana, hemat, pilihWilayah }) {
  const { isi: d, gagal } = useBerkas(ALAMAT.peta, kini, SEGAR.terbit), angin = useBerkas(hemat ? null : ALAMAT.angin, kini, SEGAR.angin).isi;
  const [ubahan, ubah] = useState("t"), [geseran, geserKe] = useState(null), [kode, ketuk] = useState(wilayah.kode), [putar, aturPutar] = useState(true);
  const [ref, W] = useLebar(), kanvas = useRef(null), sekarang = d ? Math.min(24, umurJam(d.terbit, kini)) : 0, j = geseran ?? sekarang, v = UBAHAN[ubahan];
  const nilai = (u, i, jam) => u === "hujan" ? d.hujan[i][jendela(jam)] : d[u][i][jam], indeks = useMemo(() => Object.fromEntries((d?.kode ?? []).map((k, i) => [k, i])), [d]);
  const [lo, hi] = v.batas ?? (d ? [Math.min(...d.t.flat()), Math.max(...d.t.flat())] : [0, 1]), warna = x => x == null ? "#8892a0" : deret(v.warna, (x - lo) / (hi - lo || 1));
  const waktu = d && geser(d.terbit, j), medan = useMemo(() => angin && waktu && medanAngin(angin, waktu), [angin, +waktu]);

  useEffect(() => {                                                          // diputar sekali saat peta dibuka, lalu hanya bila diketuk
    if (!medan || !putar || hemat || !W) return;
    return putarAngin(kanvas.current, medan, [LEBAR, TINGGI, TEPI], () => aturPutar(false));
  }, [medan, putar, hemat, W]);
  const ganti = x => { geserKe(x); if (!putar) kanvas.current?.getContext("2d").clearRect(0, 0, 9999, 9999); };
  const sebelum = useRef(null);                                               // jari yang ternyata menggulir halaman (pointercancel) tidak jadi mengubah jamnya

  const u = Math.min(PIKSEL, 1.3 * LEBAR / (W || 360));                       // di layar lebar angkanya hanya membesar sampai 1,3 kali
  const terpilih = kode && cari(kode), isiAngka = u => `${angka(nilai(u, indeks[kode], j))}${UBAHAN[u].satuan}`;
  const kapan = d && `${besar(hari(wib(waktu).kunci, kini))} ${pukul(waktu)}`, rentangHujan = d && [0, 6].map(k => pukul(geser(d.terbit, 6 * jendela(j) + k))).join("–");
  return (
    <Awal adegan={(terpilih || wilayah).adegan} suasana={suasana} ringkas kelas="halaman-peta">
      <div class="kepala"><div class="nama"><h1>{ubahan === "rh" ? v.judul : v.nama} {kapan?.toLowerCase()}</h1><small>{d ? keteranganData(d.terbit, kini) : gagal ? "Data peta belum bisa diambil. Periksa internetmu." : "Mengambil data…"}{d && gagal && ", belum tersambung"}</small></div></div>
      <Pilihan nama="Yang ditampilkan" nilai={ubahan} ubah={ubah} daftar={Object.entries(UBAHAN).map(([k, x]) => [k, x.nama])} />
      <div class="peta" ref={ref} style={{ aspectRatio: `${LEBAR} / ${TINGGI}` }}>
        {d && <svg viewBox={`${-TEPI} ${-TEPI} ${LEBAR} ${TINGGI}`} role="group" aria-label={`${v.judul ?? v.nama} 40 wilayah, ${kapan}. Daftar angkanya ada di bawah peta.`} onClick={e => ketuk(e.target.dataset.kode ?? null)}>
          <path d={peta.lain} fill="#8892a0" />
          {Object.entries(peta.wilayah).map(([k, [bentuk, x]]) => <path key={k} data-kode={k} d={bentuk} fill={warna(nilai(ubahan, indeks[k], j))} class="wilayah" style={{ "--n": (x / peta.lebar).toFixed(2) }} />)}
          {terpilih && !peta.kota.includes(kode) && <path d={peta.wilayah[kode][0]} class="terpilih" />}
          {peta.kota.map(k => <circle key={k} data-kode={k} cx={peta.wilayah[k][1]} cy={peta.wilayah[k][2]} r={14 * u} fill="transparent" />)}
        </svg>}
        <canvas ref={kanvas} aria-hidden="true" />
        {d && <svg class="angka" viewBox={`${-TEPI} ${-TEPI} ${LEBAR} ${TINGGI}`} aria-hidden="true">
          {Object.entries(peta.wilayah).map(([k, [, x, y]]) => {
            const n = nilai(ubahan, indeks[k], j), c = warna(n), teks = angka(n), kota = peta.kota.includes(k), besarnya = u * (teks.length > 2 ? 10.5 : 12.5) * (kota ? 0.94 : 1);
            return <g key={k} style={{ "--n": (x / peta.lebar).toFixed(2) }}>
              {kota && <circle cx={x} cy={y} r={9.7 * u} fill={c} stroke={k === kode ? "#fff" : "#10192e"} stroke-width={u * (k === kode ? 2.5 : 1)} />}
              <text x={x} y={y + 0.355 * besarnya} font-size={besarnya} stroke={c} stroke-width={3 * u} fill={kontras(c, "#000000") > kontras(c, "#ffffff") ? "#000000" : "#ffffff"}>{teks}</text></g>; })}
        </svg>}
      </div>
      {d && <>
        <div class="skala"><span>{v.judul ?? v.nama}{ubahan === "hujan" && `, pukul ${rentangHujan}`}</span><span class="batang"><i>{angka(lo)}{v.satuan}</i><b style={{ background: `linear-gradient(90deg, ${v.warna.join(", ")})` }} /><i>{angka(hi)}{v.satuan}</i></span></div>
        <p class="kecil arti">Angka di peta adalah {(v.judul ?? v.nama).toLowerCase()} tiap daerah{v.satuan === "%" && " dalam persen"}. {v.arti}</p>
        <ul class="tanda-peta">
          <li><svg width="18" height="18" aria-hidden="true"><circle cx="9" cy="9" r="8" fill={warna((lo + hi) / 2)} stroke="#10192e" /></svg>Kota</li>
          {terpilih && <li><svg width="18" height="18" aria-hidden="true"><circle cx="9" cy="9" r="7" fill="none" stroke="#fff" stroke-width="2.500" /></svg>Yang dipilih</li>}
          {medan && <li><svg width="26" height="16" aria-hidden="true"><path d="M2 11C8 5 16 4 24 6" stroke="#fff" stroke-width="2" stroke-linecap="round" fill="none" /></svg>Arah angin</li>}
          <li><svg width="16" height="16" aria-hidden="true"><path d="M2 2H14V14H2Z" fill="#8892a0" /></svg>Waduk dan hutan</li>
        </ul>
        <label class="waktu"><span class="baris"><b>Jam yang ditampilkan</b><b aria-hidden="true">{kapan}</b></span>
          <span class="kecil">Geser bulatan putihnya untuk melihat prediksi sampai 24 jam ke depan.</span><input type="range" min="0" max="24" value={j} onInput={e => ganti(+e.currentTarget.value)} onPointerDown={() => { sebelum.current = geseran; }} onPointerCancel={() => ganti(sebelum.current)} aria-valuetext={kapan} />
          <span class="tik" aria-hidden="true">{[0, 6, 12, 18, 24].map(k => <i key={k}>{pukul(geser(d.terbit, k))}</i>)}</span></label>
        <div class="aksi">
          {j !== sekarang && <button type="button" class="tombol tipis" onClick={() => ganti(null)}><Ikon nama="jam" ukuran={20} />Ke jam sekarang</button>}
          {hemat ? <p class="kecil">Mode hemat menyala, jadi angin tidak ditampilkan.</p> : angin && <button type="button" class="tombol tipis" onClick={() => aturPutar(!putar)}><Ikon nama="angin" ukuran={20} />{putar ? "Hentikan angin" : "Putar angin"}</button>}
        </div>
      </>}
      {d && terpilih && <div class="kartu">
        <h2>{terpilih.nama}</h2>
        <dl><div><dt>Suhu</dt><dd>{isiAngka("t")}</dd></div><div><dt>Peluang hujan</dt><dd>{isiAngka("hujan")}</dd></div><div><dt>Lembap</dt><dd>{isiAngka("rh")}</dd></div><div><dt>Awan</dt><dd>{isiAngka("cc")}</dd></div></dl>
        {medan && <p class="kecil">Angin {kataAngin(medan(peta.wilayah[kode][1], peta.wilayah[kode][2]))}</p>}
        <button type="button" class="tombol" onClick={() => pilihWilayah(kode)}>{kode === wilayah.kode ? "Buka beranda" : "Buka cuaca daerah ini"}</button>
      </div>}
      {d && !terpilih && <p class="kecil ketuk">Ketuk satu daerah untuk melihat angkanya.</p>}
      {d && <details class="rincian"><summary>Daftar 40 wilayah</summary><table><thead><tr><th scope="col">Wilayah</th>{Object.values(UBAHAN).map(x => <th key={x.nama} scope="col">{x.nama}</th>)}</tr></thead>
        <tbody>{WILAYAH.toSorted((a, b) => (nilai(ubahan, indeks[b.kode], j) ?? -99) - (nilai(ubahan, indeks[a.kode], j) ?? -99)).map(w => <tr key={w.kode}><th scope="row">{pendek(w.nama)}</th>{Object.entries(UBAHAN).map(([u, x]) => <td key={u}>{angka(nilai(u, indeks[w.kode], j))}{x.satuan}</td>)}</tr>)}</tbody></table></details>}
    </Awal>
  );
}
