// Sağlık yoklaması: açılışta ve 10 sn'de bir /v1/saglik. Durum değişince geri çağırır.
import { saglik } from './api.js?v=20261207174954';
import { SAGLIK_ARALIGI_MS } from './sabitler.js?v=20261207174954';

/** Durumlar: kontrol | yukleniyor | hazir | mesgul | dinleniyor | kapali */
export function sagligiBaslat(degisti) {
  let son = null;
  let veri = null;

  async function yokla() {
    const k = new AbortController();
    const zaman = setTimeout(() => k.abort(), 6000);
    let yeni;
    try {
      veri = await saglik(k.signal);
      yeni = veri.durum === 'yukleniyor' ? 'yukleniyor' : veri.dinleniyor ? 'dinleniyor' : veri.mesgul ? 'mesgul' : 'hazir';
    } catch {
      veri = null;
      yeni = 'kapali';
    } finally {
      clearTimeout(zaman);
    }
    if (yeni !== son) {
      const onceki = son;
      son = yeni;
      degisti(yeni, veri, onceki);
    }
    return yeni;
  }

  yokla();
  setInterval(() => { if (!document.hidden) yokla(); }, SAGLIK_ARALIGI_MS);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) yokla(); });
  return { yokla, durum: () => son, veri: () => veri };
}
