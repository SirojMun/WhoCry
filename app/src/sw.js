// Menyimpan kerangka aplikasi supaya tetap terbuka tanpa sinyal. Data cuaca dan peringatan tidak lewat sini:
// halamannya sendiri yang menyimpan salinan terakhir dan menampilkan umurnya.
const NAMA = "whocry-app-__VERSI__", BERKAS = __BERKAS__;

self.addEventListener("install", e => e.waitUntil(caches.open(NAMA).then(c => c.addAll(BERKAS))));
// Versi lama dihapus setelah semua jendela lama ditutup, jadi halaman yang sedang terbuka tidak berganti di tengah jalan.
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith("whocry-app-") && n !== NAMA).map(n => caches.delete(n))))));
self.addEventListener("fetch", e => {
  const { pathname, origin } = new URL(e.request.url);
  if (e.request.method === "GET" && origin === location.origin && BERKAS.includes(pathname))
    e.respondWith(caches.match(pathname, { cacheName: NAMA }).then(r => r ?? fetch(e.request)));
});
