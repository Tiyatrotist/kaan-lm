// Service worker: uygulama kabuğunu önbelleğe alır (ana ekrana eklenince hızlı açılır, API kapalıyken de arayüz gelir).
// Strateji: önce ağ (her seferinde yeniden doğrulama → güncellemeler anında görünür), ağ yoksa önbellek.
// /v1/ (API, sohbet içerikleri) ASLA yakalanmaz ve önbelleğe alınmaz (ARAYUZ_KURALLARI §6).
const SURUM = 'kaan-kabuk-20261207174954';
const KABUK = [
  './', 'index.html', 'favicon.svg', 'manifest.webmanifest',
  'stil/tokenlar.css', 'stil/taban.css', 'stil/bilesenler.css', 'stil/hareket.css', 'yazi/yazi.css',
  'yazi/NotoSerif-Latin-Degisken.woff2', 'yazi/RedHatText-Regular.woff2', 'yazi/RedHatText-Medium.woff2', 'yazi/RedHatDisplay-Medium.woff2', 'yazi/RedHatDisplay-Bold.woff2',
  'js/tema-erken.js', 'js/ana.js', 'js/sabitler.js', 'js/api.js', 'js/depo.js', 'js/tema.js', 'js/durum.js', 'js/gorunum.js', 'js/tas.js',
  'js/menu.js', 'js/efor.js', 'js/kullanim.js', 'js/kod.js', 'js/oturum.js', 'js/kaynak.js', 'js/kenar.js', 'js/sohbet.js', 'js/ayarlar.js', 'js/disaaktar.js', 'js/ses.js', 'js/tanisma.js',
  'js/geri.js', 'js/geri_bildirim.js', 'js/harfler.js', 'js/paylas_kart.js', 'js/yenilikler.js', 'js/kullanici_adi.js', 'js/sesli_sohbet.js', 'js/kopru.js', 'js/belge.js',
  'simge/simge-192.png', 'simge/simge-512.png',
];

self.addEventListener('install', (o) => {
  o.waitUntil(
    caches.open(SURUM)
      .then((c) => c.addAll(KABUK.map((u) => new Request(u, { cache: 'reload' }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener('activate', (o) => {
  o.waitUntil(
    caches.keys()
      .then((anahtarlar) => Promise.all(anahtarlar.filter((k) => k !== SURUM).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

async function agOnce(istek) {
  try {
    const yanit = await fetch(istek.mode === 'navigate' ? istek.url : istek, { cache: 'no-cache' });
    if (yanit.ok) caches.open(SURUM).then((c) => c.put(istek, yanit.clone()));
    return yanit;
  } catch (hata) {
    const onbellek = await caches.match(istek, { ignoreSearch: true });
    if (onbellek) return onbellek;
    if (istek.mode === 'navigate') {
      // Çevrimdışıyken yalnızca uygulamanın kendi adresi kabuğa düşer; başka sayfalar (ör. /tanitim/) yanlış ekranla karışmasın
      const yol = new URL(istek.url).pathname;
      if (yol === '/' || yol.endsWith('/index.html') && !yol.includes('/tanitim/')) {
        const kabuk = await caches.match('index.html');
        if (kabuk) return kabuk;
      }
    }
    throw hata;
  }
}

self.addEventListener('fetch', (o) => {
  const istek = o.request;
  const url = new URL(istek.url);
  if (istek.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/v1/')) return;
  o.respondWith(agOnce(istek));
});
