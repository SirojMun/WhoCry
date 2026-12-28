// Daftar 40 wilayah dan pemandangannya. Nama diambil dari config/locations.csv supaya sama dengan yang dipakai model.
import csv from "../../config/locations.csv?raw";
import { pencari, proyeksi } from "./letak.js";
import peta from "./peta-wilayah.json";

const ADEGAN = {
  borobudur: ["33.08"], prambanan: ["33.10", "34.04"], kota: ["33.71", "33.72", "34.71"],
  dataranTinggi: ["33.04", "33.07", "33.22", "33.23", "33.73"],
  pantaiSelatan: ["33.01", "33.05", "33.06", "34.01", "34.02", "34.03"],
  pantaiUtara: ["33.17", "33.18", "33.20", "33.21", "33.24", "33.25", "33.26", "33.27", "33.28", "33.29", "33.74", "33.75", "33.76"],
};
export const WILAYAH = csv.trim().split(/\r?\n/).slice(1).map(baris => {
  const [kode, nama] = baris.split(",");
  return { kode, nama, provinsi: kode.startsWith("33") ? "Jawa Tengah" : "DI Yogyakarta",
           adegan: Object.keys(ADEGAN).find(a => ADEGAN[a].includes(kode)) ?? "sawah" };
});
export const cari = kode => WILAYAH.find(w => w.kode === kode);
export const pendek = nama => nama.replace("Kabupaten ", "Kab. ");

/** Nama yang memuat semua kata yang diketik; "kab klaten" dan "jogja" juga dikenali. */
export function saring(teks) {
  const kata = teks.toLowerCase().replace(/\b(jogja|yogya|jogjakarta)\b/g, "yogyakarta").replace(/\bsolo\b/g, "surakarta").replace(/\bkab\b\.?/g, "kabupaten").split(/\s+/).filter(Boolean);
  return WILAYAH.filter(w => kata.every(k => w.nama.toLowerCase().includes(k)));
}

export { peta };
export const keTitik = proyeksi(peta);
let cariDi;
export const wilayahDi = (...posisi) => (cariDi ??= pencari(peta))(...posisi);          // bentuknya baru disusun saat pertama dipakai
