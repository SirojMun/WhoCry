// Dari jam dan cuaca menjadi suasana: warna, letak matahari dan bulan, serta lampu yang menyala.
import { campur, campurPalet, PALET, terangLab } from "./warna.js";

const RAD = Math.PI / 180, LINTANG = -7.3, BUJUR = 110.2;      // tengah wilayah; selisih antarkabupaten hanya beberapa menit
const antara = (x, a, b) => Math.min(1, Math.max(0, (x - a) / (b - a)));

/** Tinggi matahari (derajat) dan sudut jamnya; negatif berarti sebelum tengah hari. */
export function matahari(waktu) {
  const h = (new Date(waktu) - Date.UTC(2000, 0, 1, 12)) / 864e5, g = (357.529 + 0.98560028 * h) * RAD;
  const bujur = (280.459 + 0.98564736 * h + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * RAD, miring = 23.439 * RAD;
  const deklinasi = Math.asin(Math.sin(miring) * Math.sin(bujur)), rekta = Math.atan2(Math.cos(miring) * Math.sin(bujur), Math.cos(bujur));
  const sudut = (280.46061837 + 360.98564736629 * h + BUJUR) * RAD - rekta;
  const tinggi = Math.asin(Math.sin(LINTANG * RAD) * Math.sin(deklinasi) + Math.cos(LINTANG * RAD) * Math.cos(deklinasi) * Math.cos(sudut)) / RAD;
  return { tinggi, jam: Math.atan2(Math.sin(sudut), Math.cos(sudut)) / RAD };
}
/** Fase bulan 0-1: 0 bulan baru, 0,5 purnama. */
export const faseBulan = waktu => (((new Date(waktu) - Date.UTC(2000, 0, 6, 18, 14)) / 864e5 / 29.530588853) % 1 + 1) % 1;

/** awan dalam persen, hujan dalam mm/jam; keduanya boleh kosong bila data belum ada. */
export function suasana(waktu, { awan = 40, hujan = 0 } = {}, redup = false) {
  const { tinggi, jam } = matahari(waktu), pagi = jam < 0, tepi = PALET.cerah[pagi ? "fajar" : "senja"];
  const berat = antara(awan ?? 40, 70, 95), basah = hujan >= 0.1 ? 0.75 + 0.25 * antara(hujan, 0.1, 1) : 0, malam = antara(tinggi, 7, -7);
  let palet = tinggi > 5 ? campurPalet(tepi, PALET.cerah.siang, antara(tinggi, 6, 17)) : campurPalet(tepi, PALET.cerah.malam, antara(tinggi, -4, -11));
  const kelabu = cuaca => campurPalet(PALET[cuaca].siang, PALET[cuaca].malam, malam);
  palet = campurPalet(palet, kelabu("mendung"), berat * (tinggi > 14 || tinggi < -8 ? 1 : 0.7));       // semburat senja tetap tersisa
  palet = campurPalet(palet, kelabu("hujan"), basah);
  if (redup) palet = { ...campurPalet(palet, PALET.hujan.malam, 0.55 * antara(tinggi, -8, 4)), cahaya: campur(palet.cahaya, "#ffc04a", 0.5 * antara(tinggi, 4, 14)) };   // mataharinya tetap kuning, supaya tidak terbaca sebagai bulan

  const fase = faseBulan(waktu), bulanTerbit = Math.cos((jam - fase * 360) * RAD) > 0.05 && fase > 0.04 && fase < 0.96;
  const dekat = palet.lapis[2], dasar = campur(dekat, "#000000", Math.min(0.5, Math.max(0.12, 1 - 0.175 / terangLab(dekat))));   // makin ke bawah makin gelap, tetapi tidak pernah hitam
  return {
    palet, pagi, tinggi, fase, awan: awan ?? 40, hujan: hujan ?? 0, berat,
    gelap: tinggi < (berat > 0.5 || basah ? 3 : -0.5),                  // lampu rumah, menara, dan perahu
    matahari: tinggi > -5 ? (1 - 0.72 * berat) * (basah ? 0 : 1) : 0,
    bulan: tinggi < -5 && bulanTerbit ? (1 - 0.8 * berat) * (basah ? 0 : 1) : 0,
    bintang: antara(tinggi, -5, -13) * (1 - berat) * (basah ? 0 : 1),
    pita: [0, 0.36, 0.7, 1].map(t => campur(dekat, dasar, t)),
  };
}

export const keadaanLangit = (awan, hujan) => awan == null ? "" : hujan >= 10 ? "Hujan lebat" : hujan >= 1 ? "Hujan" : hujan >= 0.1 ? "Gerimis" :
  awan < 20 ? "Cerah" : awan < 60 ? "Cerah berawan" : awan < 90 ? "Berawan" : "Mendung";
