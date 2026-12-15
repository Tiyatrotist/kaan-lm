// Cevabı paylaş: soru + Kaan'ın cevabı cihazda bir görsel karta (PNG) çizilir, telefonun paylaş menüsüyle gönderilir.
// Sunucuya hiçbir şey gitmez. Model çıktısı yalnız canvas'a metin olarak yazılır (HTML'e girmez).
import { logoTuvali, tohumdan } from './gorunum.js?v=20261207174954';

const G = 1080;              // kart genişliği (Instagram/WhatsApp için kare–dikey)
const KENAR = 88;
const IC = G - KENAR * 2;
const EN_UZUN = 1920;        // dikey hikâye boyu; cevap sığmazsa "…" ile kesilir
const UYARI = 'Kaan küçük bir yapay zekâ modelidir; yanılabilir.';

function renkler() {
  const s = getComputedStyle(document.documentElement);
  const r = (ad, yedek) => s.getPropertyValue(ad).trim() || yedek;
  return {
    zemin: r('--zemin', '#F3F4F4'), yuzey: r('--yuzey-2', '#E6E9E9'), murekkep: r('--murekkep', '#1A1C1D'),
    gri: r('--murekkep-2', '#586062'), cizgi: r('--cizgi', '#D5D9DA'), vurgu: r('--vurgu', '#066B65'),
  };
}

/** Metni genişliğe göre satırlara böler; paragraflar korunur, tek başına sığmayan uzun kelime harf harf bölünür. */
export function satirla(ctx, metin, genislik) {
  const satirlar = [];
  for (const paragraf of metin.replace(/\r/g, '').split(/\n+/)) {
    const kelimeler = paragraf.trim().split(/\s+/).filter(Boolean);
    if (!kelimeler.length) continue;
    if (satirlar.length) satirlar.push(''); // paragraf arası boş satır
    let satir = '';
    for (let k of kelimeler) {
      while (ctx.measureText(k).width > genislik) { // aşırı uzun kelime (bağlantı vb.)
        let i = k.length - 1;
        while (i > 1 && ctx.measureText(k.slice(0, i)).width > genislik) i--;
        if (satir) { satirlar.push(satir); satir = ''; }
        satirlar.push(k.slice(0, i));
        k = k.slice(i);
      }
      const aday = satir ? `${satir} ${k}` : k;
      if (ctx.measureText(aday).width <= genislik) satir = aday;
      else { satirlar.push(satir); satir = k; }
    }
    if (satir) satirlar.push(satir);
  }
  return satirlar;
}

/** En fazla `adet` satır; kesilirse son satır "…" ile biter. */
function kirp(ctx, satirlar, adet, genislik) {
  if (satirlar.length <= adet) return satirlar;
  const s = satirlar.slice(0, adet);
  while (s.length && !s.at(-1)) s.pop();
  let son = s.pop() || '';
  while (son && ctx.measureText(`${son}…`).width > genislik) son = son.slice(0, -1).trimEnd();
  s.push(`${son}…`);
  return s;
}

function yuvarlak(ctx, x, y, g, y2, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, g, y2, r);
  ctx.fill();
}

/** Kartı çizer, <canvas> döndürür. soru boş olabilir. */
export async function kartCiz({ soru, cevap, kimlik = 'kaan' }) {
  await Promise.all([
    document.fonts.load('400 44px "Kaan Yazi"'), document.fonts.load('500 36px "Kaan Metin"'), document.fonts.load('400 30px "Kaan Metin"'),
  ]).catch(() => {});
  const R = renkler();
  const c = document.createElement('canvas');
  const ctx = c.getContext('2d');

  const SORU_YAZI = '500 38px "Kaan Metin", system-ui, sans-serif', SORU_SATIR = 54;
  const CEVAP_YAZI = '400 44px "Kaan Yazi", Georgia, serif', CEVAP_SATIR = 72;
  const NOT_YAZI = '400 28px "Kaan Metin", system-ui, sans-serif';

  // Ölç: üst logo 84 + boşluk 72 · soru kutusu · 56 · cevap · 72 · alt şerit 120
  ctx.font = SORU_YAZI;
  const soruSat = soru ? kirp(ctx, satirla(ctx, soru, IC - 72), 4, IC - 72) : [];
  const soruY = soruSat.length ? soruSat.length * SORU_SATIR + 64 : 0;
  ctx.font = CEVAP_YAZI;
  const sabit = KENAR + 84 + 72 + (soruY ? soruY + 56 : 0) + 72 + 120 + KENAR;
  const cevapSat = kirp(ctx, satirla(ctx, cevap, IC), Math.max(3, Math.floor((EN_UZUN - sabit) / CEVAP_SATIR)), IC);
  c.width = G;
  c.height = Math.max(G, Math.min(EN_UZUN, sabit + cevapSat.length * CEVAP_SATIR));

  ctx.fillStyle = R.zemin;
  ctx.fillRect(0, 0, c.width, c.height);
  ctx.textBaseline = 'alphabetic';

  // Üst: taş logo + slogan
  let y = KENAR;
  const logo = logoTuvali(84, tohumdan(kimlik));
  ctx.drawImage(logo, KENAR - 6, y);
  ctx.font = NOT_YAZI;
  ctx.fillStyle = R.gri;
  ctx.textAlign = 'right';
  ctx.fillText('Harfi harfine Türkçe.', G - KENAR, y + 78); // logonun taban çizgisiyle aynı hizada
  ctx.textAlign = 'left';
  y += 84 + 72;

  // Soru: sohbetteki gibi yüzey-2 balon
  if (soruSat.length) {
    ctx.fillStyle = R.yuzey;
    yuvarlak(ctx, KENAR, y, IC, soruY, 32);
    ctx.font = SORU_YAZI;
    ctx.fillStyle = R.murekkep;
    soruSat.forEach((s, i) => ctx.fillText(s, KENAR + 36, y + 32 + 40 + i * SORU_SATIR));
    y += soruY + 56;
  }

  // Cevap: serif, "yazılı sayfa"
  ctx.font = CEVAP_YAZI;
  ctx.fillStyle = R.murekkep;
  cevapSat.forEach((s, i) => ctx.fillText(s, KENAR, y + 50 + i * CEVAP_SATIR));

  // Alt şerit: kıl çizgi + uyarı (KURALLAR §5: uyarı görünür kalır) + adres
  const alt = c.height - KENAR - 48;
  ctx.fillStyle = R.cizgi;
  ctx.fillRect(KENAR, alt - 44, IC, 2);
  ctx.font = NOT_YAZI;
  ctx.fillStyle = R.gri;
  ctx.fillText(UYARI, KENAR, alt + 20);
  ctx.textAlign = 'right';
  ctx.fillStyle = R.vurgu;
  ctx.fillText(location.host, G - KENAR, alt + 20);
  ctx.textAlign = 'left';
  return c;
}

/** Kartı üretip paylaşır. Paylaş menüsü yoksa (masaüstü) PNG olarak indirir. Dönüş: 'paylasildi' | 'indirildi' | 'vazgecildi'. */
export async function cevabiPaylas({ soru, cevap, kimlik }) {
  const c = await kartCiz({ soru, cevap, kimlik });
  const blob = await new Promise((t) => c.toBlob(t, 'image/png'));
  const dosya = new File([blob], 'kaan-cevap.png', { type: 'image/png' });
  if (navigator.canShare?.({ files: [dosya] })) {
    try {
      await navigator.share({ files: [dosya] });
      return 'paylasildi';
    } catch (h) {
      if (h?.name === 'AbortError') return 'vazgecildi';
      // paylaşım başarısızsa indirmeye düş
    }
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = dosya.name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  return 'indirildi';
}
