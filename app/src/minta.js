// Sumber data versi web: server. Aplikasi HP memakai hitung/minta.js sebagai gantinya (lihat vite.config.js).
export const MANDIRI = false;
export const minta = url => fetch(url, { cache: "no-cache", signal: AbortSignal.timeout(12000) });      // no-cache: hanya bertanya "berubah?", 304 bila tidak
