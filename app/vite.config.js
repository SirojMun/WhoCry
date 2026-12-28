import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";
import { defineConfig } from "vite";
import { aplikasi } from "../worker/app.js";

const DATA = new URL("../data/live/app/", import.meta.url), lokal = nama => fileURLToPath(new URL(nama, import.meta.url));
const BATAS_KB = 200;                                   // M3: unduhan pertama, terkompresi
const sidik = isi => createHash("sha1").update(isi).digest("hex").slice(0, 16);

// Server lokal: kode Worker yang sama, tetapi datanya dari folder data/live/app (isi dengan `npm run data`).
const layani = aplikasi({
  ambil: nama => readFile(new URL(nama, DATA)).then(isi => new Response(isi, { headers: { etag: `"${sidik(isi)}"` } }), () => new Response(null, { status: 404 })),
  batas: async () => JSON.parse(await readFile(new URL("../config/wilayah.geojson", import.meta.url), "utf8")),
});
async function perantara(req, res, next) {
  try {
    const r = await layani(new Request(new URL(req.url, "http://localhost"), { method: req.method, headers: req.headers }));
    if (!r) return next();
    res.writeHead(r.status, Object.fromEntries(r.headers));
    res.end(Buffer.from(await r.arrayBuffer()));
  } catch (e) { next(e); }
}
const dataLokal = { name: "whocry-data", configureServer: s => { s.middlewares.use(perantara); }, configurePreviewServer: s => { s.middlewares.use(perantara); } };

// Halaman hanya boleh menghubungi alamat di sini; permintaan ke alamat lain ditolak browser. Data untuk aplikasi HP datang
// langsung dari Open-Meteo dan BMKG, sedangkan versi web hanya berbicara dengan servernya sendiri.
const LUAR = ["https://api.open-meteo.com", "https://single-runs-api.open-meteo.com", "https://www.bmkg.go.id"];
const pagar = mandiri => ({
  name: "whocry-pagar", apply: "build",
  transformIndexHtml: html => (mandiri ? html.replace(/<link rel="(manifest|icon|apple-touch-icon)".*\n/g, "") : html).replace('<meta charset="utf-8">', `$&
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src ${["'self'", ...(mandiri ? LUAR : [])].join(" ")}; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'">`),
});

// Sesudah build versi web: susun service worker dari berkas yang benar-benar ada, lalu tolak bila terlalu besar.
const penutup = {
  name: "whocry-penutup", apply: "build",
  async closeBundle() {
    const HASIL = new URL("dist/", import.meta.url), nama = (await readdir(HASIL, { recursive: true, withFileTypes: true })).filter(f => f.isFile()).map(f => relative(lokal("dist/"), join(f.parentPath, f.name)).replaceAll("\\", "/")).filter(n => n !== "sw.js").sort();
    const isi = Object.fromEntries(await Promise.all(nama.map(async n => [n, await readFile(new URL(n, HASIL))])));
    const luring = nama.filter(n => n.startsWith("assets/") || n === "ikon-48.png").map(n => `/${n}`);
    const sw = (await readFile(new URL("src/sw.js", import.meta.url), "utf8")).replace("__VERSI__", sidik(nama.map(n => sidik(isi[n])).join())).replace("__BERKAS__", JSON.stringify(["/", ...luring]));
    await writeFile(new URL("sw.js", HASIL), sw);
    const ukuran = nama.map(n => [n, /\.(woff2|png|webp)$/.test(n) ? isi[n].length : gzipSync(isi[n]).length]), total = ukuran.reduce((a, [, u]) => a + u, gzipSync(sw).length) / 1024;
    console.log(`Unduhan pertama ${total.toFixed(1)} KB terkompresi, batasnya ${BATAS_KB} KB (${ukuran.map(([n, u]) => `${n.replace("assets/", "")} ${(u / 1024).toFixed(1)}`).join(", ")})`);
    if (total > BATAS_KB) throw new Error(`Unduhan pertama ${total.toFixed(1)} KB melebihi ${BATAS_KB} KB`);
  },
};

const jsx = { runtime: "automatic", importSource: "preact" };
export default defineConfig(({ mode }) => {
  const mandiri = mode === "hp";                        // aplikasi HP: tanpa server, prediksinya dihitung di HP
  return {
    define: { __VERSI__: JSON.stringify(process.env.WHOCRY_VERSI ?? "uji") },
    oxc: { jsx }, optimizeDeps: { rolldownOptions: { transform: { jsx } } },
    resolve: { alias: { "#minta": lokal(mandiri ? "src/hitung/minta.js" : "src/minta.js") } },
    plugins: [...(mandiri ? [] : [dataLokal, penutup]), pagar(mandiri)],
    publicDir: mandiri ? false : "public",
    server: { fs: { allow: [".."] } },
    build: { target: "es2022", modulePreload: { polyfill: false }, assetsInlineLimit: 0, outDir: mandiri ? "dist-hp/isi" : "dist",
             assetsDir: mandiri ? "" : "assets" },          // aapt2 di Windows salah menulis nama berkas yang berada di dalam folder
  };
});
