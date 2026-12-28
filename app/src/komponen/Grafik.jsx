import { useEffect, useRef, useState } from "preact/hooks";
import { angka, geser, hari, pukul, wib } from "../waktu.js";

/** Lebar elemen; hanya berubah saat layar diputar atau jendela diubah. */
export function useLebar() {
  const ref = useRef(null), [lebar, atur] = useState(0);
  useEffect(() => {
    const o = new ResizeObserver(([e]) => requestAnimationFrame(() => atur(Math.round(e.contentRect.width))));     // digambar di bingkai berikutnya; Safari mengeluh bila di bingkai yang sama
    o.observe(ref.current);
    return () => o.disconnect();
  }, []);
  return [ref, lebar];
}

const PUTUS = { utuh: undefined, titik: "0.1 6", putus: "7 6" };
const Contoh = ({ s }) => (
  <svg width="26" height="10" aria-hidden="true"><path stroke={s.warna} stroke-width={s.gaya === "utuh" ? 3 : 2.4} stroke-linecap="round" stroke-dasharray={PUTUS[s.gaya]} d="M2 5H24" />{s.bulatan && <circle cx="13" cy="5" r="3.500" fill={s.warna} />}</svg>
);

/**
 * Grafik garis 24 jam. seri: [{ nama, warna, gaya: "utuh"|"titik"|"putus", titik: [[jam, nilai], ...], bulatan }].
 * Sentuh, geser, atau pakai tombol panah untuk membaca nilai tiap jam.
 */
export function Grafik({ seri, mulai, kini, satuan = "°", judul, tinggi = 210 }) {
  const [ref, W] = useLebar(), [h, pilih] = useState(null);
  const isi = seri.filter(s => s.titik.length), semua = isi.flatMap(s => s.titik.map(t => t[1])).filter(v => v != null);
  const [A, B, K] = [30, 38, 6], lo = Math.min(...semua), hi = Math.max(...semua), jeda = Math.max(0.6, (hi - lo) * 0.09);
  const x = j => K + j * (W - 2 * K) / 24, y = v => A + (hi + jeda - v) / (hi - lo + 2 * jeda) * (tinggi - A - B);
  const garis = t => t.filter(q => q[1] != null).map(([j, v], i) => `${i ? "L" : "M"}${x(j).toFixed(1)} ${y(v).toFixed(1)}`).join("");
  const utama = isi[0]?.titik.filter(q => q[1] != null) ?? [], puncak = utama.reduce((a, b) => b[1] > a[1] ? b : a, utama[0]), dasar = utama.reduce((a, b) => b[1] < a[1] ? b : a, utama[0]);
  const nilai = (s, j) => s.titik.reduce((a, b) => Math.abs(b[0] - j) < Math.abs(a[0] - j) ? b : a);
  const baca = e => { const k = e.currentTarget.getBoundingClientRect(); pilih(Math.max(0, Math.min(24, Math.round((e.clientX - k.left - K) / (W - 2 * K) * 24)))); };
  const tombol = e => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); pilih(Math.max(0, Math.min(24, (h ?? (d > 0 ? -1 : 25)) + d))); } else if (e.key === "Escape") pilih(null); };
  const label = ([j, v], atas) => <><circle cx={x(j)} cy={y(v)} r="4.500" fill={isi[0].warna} /><text class="nilai" x={x(j)} y={y(v) + (atas ? -11 : 21)} text-anchor={j < 2 ? "start" : j > 22 ? "end" : "middle"}>{angka(v)}{satuan}</text></>;
  const lewat = (kini - new Date(mulai)) / 36e5, posisi = j => ({ x: Math.min(W - 4, Math.max(4, x(j))), "text-anchor": j < 4 ? "start" : j > 20 ? "end" : "middle" });
  const jamTeks = j => `${hari(wib(geser(mulai, j)).kunci, kini)} ${pukul(geser(mulai, j))}`;
  return (
    <figure class="grafik">
      <figcaption>
        {isi.map(s => <span key={s.nama}><Contoh s={s} />{s.nama}{h != null && Math.abs(nilai(s, h)[0] - h) <= 1 && <b> {angka(nilai(s, h)[1], satuan === "°" ? 1 : 0)}{satuan}</b>}</span>)}
      </figcaption>
      <div ref={ref} class="kanvas" style={{ height: tinggi }}>
        {W > 0 && utama.length > 0 && (
          <svg width={W} height={tinggi} tabIndex="0" role="img" aria-label={`${judul}. Tertinggi ${angka(puncak[1])}${satuan} ${jamTeks(puncak[0])}, terendah ${angka(dasar[1])}${satuan} ${jamTeks(dasar[0])}.`}
            onPointerMove={baca} onPointerDown={baca} onPointerLeave={() => pilih(null)} onKeyDown={tombol} onBlur={() => pilih(null)}>
            {[0, 6, 12, 18, 24].map(j => <g key={j}><path class="kisi" d={`M${x(j)} ${A - 12}V${tinggi - B + 5}`} /><text class="jam" x={x(j)} y={tinggi - 7} text-anchor={j === 0 ? "start" : j === 24 ? "end" : "middle"}>{pukul(geser(mulai, j))}</text></g>)}
            <path fill={isi[0].warna} opacity=".1" d={`${garis(utama)}V${tinggi - B}H${x(utama[0][0])}Z`} />
            {isi.toReversed().map(s => <g key={s.nama}><path fill="none" stroke={s.warna} stroke-width={s.gaya === "utuh" ? 3 : 2.4} stroke-dasharray={PUTUS[s.gaya]} stroke-linejoin="round" stroke-linecap="round" d={garis(s.titik)} />{s.bulatan && s.titik.map(([j, v]) => <circle key={j} cx={x(j)} cy={y(v)} r="3.500" fill={s.warna} />)}</g>)}
            {h == null && lewat >= 0.5 && lewat < 24 && <g><path stroke="#fff" stroke-opacity=".6" stroke-width="1.500" stroke-dasharray="2 4" d={`M${x(lewat)} ${A - 10}V${tinggi - B}`} /><text {...posisi(lewat)} y="13">Sekarang</text></g>}
            {h == null ? <>{label(puncak, true)}{Math.abs(puncak[0] - dasar[0]) > 2 && label(dasar, false)}</> : (
              <g>
                <path stroke="#fff" stroke-opacity=".8" stroke-width="1.500" d={`M${x(h)} ${A - 8}V${tinggi - B}`} />
                {isi.map(s => { const [j, v] = nilai(s, h); return Math.abs(j - h) <= 1 && v != null && <circle key={s.nama} cx={x(j)} cy={y(v)} r="5.500" fill={s.warna} stroke="var(--gelap)" stroke-width="2" />; })}
                <text class="nilai" {...posisi(h)} y="13">{jamTeks(h)}</text>
              </g>
            )}
          </svg>
        )}
      </div>
    </figure>
  );
}

/** Angka grafik dalam bentuk tabel, untuk yang tidak bisa atau tidak ingin membaca garis. */
export function Rincian({ judul, kolom, baris }) {
  return (
    <details class="rincian">
      <summary>{judul}</summary>
      <div class="gulir"><table><thead><tr>{kolom.map(k => <th key={k} scope="col">{k}</th>)}</tr></thead>
        <tbody>{baris.map(b => <tr key={b[0]}>{b.map((s, i) => i ? <td key={i}>{s}</td> : <th key={i} scope="row">{s}</th>)}</tr>)}</tbody></table></div>
    </details>
  );
}

export const Pilihan = ({ nama, nilai, daftar, ubah }) => (
  <div class="pilihan" role="group" aria-label={nama}>
    {daftar.map(([kode, teks]) => <button key={kode} type="button" aria-pressed={kode === nilai} onClick={() => ubah(kode)}>{teks}</button>)}
  </div>
);
