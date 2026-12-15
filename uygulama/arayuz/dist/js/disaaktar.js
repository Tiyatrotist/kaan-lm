// Sohbeti dışa aktar: Markdown veya JSON dosyası olarak bilgisayara indirir. Hiçbir yere gönderilmez.
import { el } from './gorunum.js?v=20261207174954';

const DOSYA_HARFLERI = { ç: 'c', ğ: 'g', ı: 'i', ö: 'o', ş: 's', ü: 'u', â: 'a', î: 'i', û: 'u' };

function dosyaAdi(baslik) {
  const k = baslik.toLocaleLowerCase('tr-TR').replace(/[çğıöşüâîû]/g, (h) => DOSYA_HARFLERI[h] || h);
  const temiz = k.replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40);
  return temiz || 'sohbet';
}

function markdown(s) {
  const tarih = new Date(s.olusturma).toLocaleString('tr-TR', { dateStyle: 'long', timeStyle: 'short' });
  const satirlar = [`# ${s.baslik}`, '', `_${tarih}_`, ''];
  for (const m of s.mesajlar) {
    if (!m.icerik) continue;
    satirlar.push(`**${m.rol === 'kullanici' ? 'Sen' : 'Kaan'}:**`, '', m.icerik, '');
    if (Array.isArray(m.kaynaklar) && m.kaynaklar.length) {
      satirlar.push('_Kaynaklar:_', '', ...m.kaynaklar.map((k, i) => `${i + 1}. ${k.baslik || 'Başlıksız'} (${k.kaynak || 'Kaynak'})`), '');
    }
  }
  satirlar.push('---', '', '_Kaan küçük bir yapay zekâ modelidir; verdiği bilgiler yanlış olabilir._', '');
  return satirlar.join('\n');
}

/** bicim: 'md' | 'json'. Dönüş: indirilen dosya adı ya da boş sohbetse null. */
export function disaAktar(sohbet, bicim) {
  if (!sohbet || !sohbet.mesajlar.some((m) => m.icerik)) return null;
  const json = bicim === 'json';
  const icerik = json
    ? JSON.stringify({ baslik: sohbet.baslik, olusturma: new Date(sohbet.olusturma).toISOString(), mesajlar: sohbet.mesajlar.filter((m) => m.icerik).map((m) => ({ rol: m.rol, icerik: m.icerik, ...(m.tur ? { tur: m.tur } : {}), ...(m.kaynaklar?.length ? { kaynaklar: m.kaynaklar } : {}) })) }, null, 2)
    : markdown(sohbet);
  const ad = `kaan-${dosyaAdi(sohbet.baslik)}.${json ? 'json' : 'md'}`;
  const blob = new Blob([icerik], { type: json ? 'application/json;charset=utf-8' : 'text/markdown;charset=utf-8' });
  const bag = el('a', { href: URL.createObjectURL(blob), download: ad });
  document.body.append(bag);
  bag.click();
  bag.remove();
  setTimeout(() => URL.revokeObjectURL(bag.href), 2000);
  return ad;
}
