import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { gambarLangit, gambarPemandangan, gambarTepi } from "../pemandangan.js";

/** Bagian atas halaman: langit, pemandangan daerah, dan isinya. */
export function Awal({ adegan, suasana, ringkas, kelas = "", children }) {
  const tanah = useMemo(() => ({ __html: gambarPemandangan(adegan, suasana) }), [adegan, suasana]);
  const langit = useMemo(() => ({ __html: gambarLangit(suasana) }), [suasana]);
  return (
    <div class={`awal ${ringkas ? "ringkas" : ""} ${kelas}`}>
      {!ringkas && <svg class="langit" width="390" height="260" viewBox="0 0 390 260" aria-hidden="true" dangerouslySetInnerHTML={langit} />}
      <svg class="tanah" viewBox="0 0 1600 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true" dangerouslySetInnerHTML={tanah} />
      <div class="isi">{children}</div>
    </div>
  );
}

/** Bernilai true sejak elemennya pertama kali terlihat di layar, supaya isinya muncul satu per satu saat digulir. */
function useTampak() {
  const ref = useRef(null), [tampak, atur] = useState(false);
  useEffect(() => {
    const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { atur(true); o.disconnect(); } }, { rootMargin: "0px 0px -7% 0px" });
    o.observe(ref.current);
    return () => o.disconnect();
  }, []);
  return [ref, tampak];
}

/** Pita keterangan; makin ke bawah makin gelap, seperti lapisan bukit. */
export function Pita({ urutan, suasana, judul, keterangan, children }) {
  const warna = suasana.pita[Math.min(urutan, 3)], garis = suasana.palet.pinggir;
  const tepi = useMemo(() => ({ __html: gambarTepi(warna, garis, 5 + urutan * 7) }), [warna, garis]);
  const [ref, tampak] = useTampak();
  return (
    <section class={`pita ${tampak ? "tampak" : "tunggu"}`} ref={ref} style={{ "--gelap": warna }}>
      {urutan > 0 && <svg class="tepi" viewBox="0 0 1600 60" preserveAspectRatio="xMidYMin slice" aria-hidden="true" dangerouslySetInnerHTML={tepi} />}
      <div class="isi">
        <div class="kepala-pita">{judul && <h2>{judul}</h2>}{keterangan && <p class="kecil">{keterangan}</p>}</div>
        <div class="badan-pita">{children}</div>
      </div>
    </section>
  );
}
