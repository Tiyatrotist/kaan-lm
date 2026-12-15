// Uygulamanın Dinle ekranını köprüyle açar (products/kapi/kopru.py). Söz adresle (#soru=…) değil sunucu üzerinden gelir:
// Brave'de adresle dönüş sayfayı baştan yüklüyordu. mod 'tek': bir soru alınır, Dinle kapanır. mod 'sesli': Dinle açık kalır,
// sayfa cevabı Dinle'ye yollar (kopruYaz), Dinle cihazda okur ve kendiliğinden yeniden dinler.
// Köprü kurulamazsa eski yol: belirteçsiz açılır, söz #soru=…&ses=1 ile döner (ana.js).
import * as api from './api.js?v=20261207174954';

let hazir = null;   // önceden alınmış belirteç (dokunuştan sonra beklemeden intent açılsın)
let hazirZaman = 0; // kapı boştaki köprüyü 15 dk sonra siler: 10 dk'dan eskisi yenilenir
let acik = null;    // { b, kapat } sürmekte olan köprü

function belirtecAl() {
  if (hazir && Date.now() - hazirZaman > 10 * 60e3) hazir = null;
  if (!hazir) { hazirZaman = Date.now(); hazir = api.kopruAc().then((c) => c.belirtec).catch(() => { hazir = null; return null; }); }
  return hazir;
}
export const kopruHazirla = () => { belirtecAl(); };

function koyuMu() {
  const t = document.documentElement.dataset.tema;
  return t === 'koyu' || (t !== 'acik' && matchMedia('(prefers-color-scheme: dark)').matches);
}

/** Dinle'yi açar. mesaj(tur, metin): 'soru' | 'kapat'. Dönüş: köprü belirteci (yoksa null, eski yol). */
export async function dinlemeyiAc(paket, mod, mesaj) {
  kopruKapat();
  const b = await belirtecAl();
  hazir = null;
  const ek = b ? `S.kopru=${b};S.mod=${mod};` : '';
  location.href = `intent://ac#Intent;scheme=kaan-dinle;package=${paket};S.tema=${koyuMu() ? 'koyu' : 'acik'};${ek}end`;
  if (!b) return null;
  const k = { b, bitti: false };
  acik = k;
  (async () => {
    let hata = 0;
    while (!k.bitti) {
      try {
        const c = await api.kopruOku(b);
        hata = 0;
        for (const m of c.mesajlar || []) {
          if (k.bitti) break;
          if (m.tur === 'kapat' || (mod === 'tek' && m.tur === 'soru')) k.bitti = true;
          mesaj(m.tur, m.metin || '');
        }
        if (!c.acik) k.bitti = true;
      } catch (h) {
        if (h?.durum === 404 || h?.durum === 403 || ++hata >= 5) k.bitti = true;
        else await new Promise((r) => setTimeout(r, 1500));
      }
    }
    if (acik === k) acik = null;
    belirtecAl();   // sıradaki dokunuş için
  })();
  return b;
}

/** Sesli modda cevabı (ya da ara metni / hatayı) Dinle'ye yollar. */
export function dinleyeYaz(tur, metin) {
  if (acik) api.kopruYaz(acik.b, tur, metin).catch(() => { /* Dinle kapanmış olabilir */ });
}
export const kopruVar = () => !!acik;
export function kopruKapat() { if (acik) { acik.bitti = true; acik = null; } }
