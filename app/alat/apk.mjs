// Menyusun aplikasi Android dari versi mandiri, lalu memasangnya bila HP tersambung lewat kabel.
//   npm run apk            versi jadi: dist-hp/WhoCry.apk
//   npm run apk -- uji     versi yang bisa diperiksa dari Chrome laptop (chrome://inspect)
// Cukup memakai Android SDK dan Java dari Android Studio, tanpa Gradle.
import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { promisify } from "node:util";
import { build } from "vite";

const UJI = process.argv.includes("uji"), win = process.platform === "win32", exe = win ? ".exe" : "";
const SDK = process.env.ANDROID_HOME ?? join(process.env.LOCALAPPDATA ?? "", "Android/Sdk"), JAVA = join(process.env.JAVA_STUDIO ?? "C:/Program Files/Android/Android Studio/jbr", "bin");
const terbaru = d => join(d, readdirSync(d).sort((a, b) => a.localeCompare(b, "en", { numeric: true })).at(-1));
const ALAT = terbaru(join(SDK, "build-tools")), ANDROID = join(terbaru(join(SDK, "platforms")), "android.jar"), ADB = join(SDK, `platform-tools/adb${exe}`);
const KUNCI = join(homedir(), ".android/debug.keystore");          // kunci pengembangan bawaan Android, hanya ada di laptop ini. Bila hilang, WhoCry di HP harus dihapus dulu sebelum memasang versi baru
const KERJA = resolve("dist-hp/kerja"), HASIL = resolve("dist-hp/WhoCry.apk"), di = nama => join(KERJA, nama);
const jalan = async (program, ...isi) => (await promisify(execFile)(program, isi, { maxBuffer: 1e8 })).stdout.trim();
const java = (nama, ...isi) => jalan(join(JAVA, nama + exe), ...isi);

// Nomornya naik tiap menit dan kuncinya selalu sama, jadi HP menganggapnya pembaruan dari WhoCry yang sudah terpasang.
const kini = new Date(), versi = new Date(+kini + 7 * 36e5).toISOString().slice(0, 16).replace("T", ".").replace(":", "").replaceAll("-", "."), nomor = Math.floor(kini / 6e4) - 29e6;
process.env.WHOCRY_VERSI = versi;                                 // dibaca vite.config.js, tampil di halaman Tentang
console.log(await jalan("python", "../scripts/export_app_model.py"));
await build({ mode: "hp", logLevel: "warn", build: { emptyOutDir: true } });
rmSync(KERJA, { recursive: true, force: true }); mkdirSync(di("kelas"), { recursive: true });

const kode = (async () => {
  await java("javac", "-nowarn", "--release", "11", "-encoding", "utf-8", "-cp", ANDROID, "-d", di("kelas"), "android/src/id/whocry/MainActivity.java");
  await java("java", "-cp", join(ALAT, "lib/d8.jar"), "com.android.tools.r8.D8", "--release", "--min-api", "29", "--lib", ANDROID, "--output", KERJA, ...readdirSync(di("kelas/id/whocry")).map(f => di(`kelas/id/whocry/${f}`)));
})();
await jalan(join(ALAT, `aapt2${exe}`), "compile", "--dir", "android/res", "-o", di("gambar.zip"));
await jalan(join(ALAT, `aapt2${exe}`), "link", "-o", di("a.apk"), "-I", ANDROID, "--manifest", "android/AndroidManifest.xml", "-A", "dist-hp/isi", "--min-sdk-version", "29", "--target-sdk-version", "36",
  "--version-code", String(nomor), "--version-name", versi, ...(UJI ? ["--debug-mode"] : []), di("gambar.zip"));
await kode;
await java("jar", "--update", "--file", di("a.apk"), "-C", KERJA, "classes.dex");
if (!existsSync(KUNCI)) await java("keytool", "-genkeypair", "-keystore", KUNCI, "-storepass", "android", "-keypass", "android", "-alias", "androiddebugkey", "-dname", "CN=Android Debug,O=Android,C=US", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10950");
await jalan(join(ALAT, `zipalign${exe}`), "-f", "4", di("a.apk"), di("b.apk"));
await java("java", "-jar", join(ALAT, "lib/apksigner.jar"), "sign", "--ks", KUNCI, "--ks-pass", "pass:android", "--out", HASIL, di("b.apk"));
await java("java", "-jar", join(ALAT, "lib/apksigner.jar"), "verify", HASIL);
rmSync(KERJA, { recursive: true });
console.log(`${HASIL}  versi ${versi} (${nomor}), ${(statSync(HASIL).size / 1024).toFixed(0)} KB${UJI ? ", versi uji" : ""}`);

const hp = (await jalan(ADB, "devices").catch(() => "")).split(/\r?\n/).filter(b => /\tdevice$/.test(b)).map(b => b.split("\t")[0]);
if (!hp.length) console.log("Tidak ada HP yang tersambung. Sambungkan lewat kabel lalu ulangi, atau kirim berkasnya ke HP dan buka di sana.");
for (const id of hp) console.log(`${id}: ${await jalan(ADB, "-s", id, "install", "-r", HASIL).catch(e => `gagal, ${(e.stderr || e.message).trim()}`)}`);
