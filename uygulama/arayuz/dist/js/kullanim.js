// Kullanım limiti göstergesi (products/KULLANIM_SOZLESMESI.md): 5 saatlik pencere + haftalık sınır, iki ince çubuk.
// Veri `kullanim` nesnesi (/v1/ben ve /v1/abonelik/modeller). Nesne yoksa (eski kapı) hiçbir şey çizilmez, eski gösterim sürer.
// Yüzde ve kalan süre, uçtan gelen yenilenme saatinden BURADA hesaplanır; dakikada bir tazelenir.
import { el } from './gorunum.js?v=20261207174954';

const TUR = { pencere: { ad: 'Bu pencere', ms: 5 * 3600e3 }, hafta: { ad: 'Bu hafta', ms: 7 * 86400e3 } };
let son = null;               // { pencere: {kullanilan, sinir, yenilenme}, hafta: {...} }
const satirlar = new Set();   // çizilmiş çubuklar
const uyarildi = new Set();   // %80 uyarısı bu oturumda gösterilenler (localStorage kapalıysa yedek)
let durum = null; let zaman = 0;   // alt satırın sahibi: 'dolu' | 'uyari' | null

const gecerli = (k) => !!k && Object.keys(TUR).every((t) => Number.isFinite(k[t]?.sinir) && k[t].sinir > 0 && Number.isFinite(k[t].kullanilan) && k[t].kullanilan >= 0);
export const kullanimVar = () => !!son;
export function kullanimVer(k) { if (!gecerli(k)) return false; son = { pencere: { ...k.pencere }, hafta: { ...k.hafta } }; yenile(); return true; }
export function kullanimSil() { son = null; yenile(); }
export const kullanimTazele = () => yenile();
/** 403 kota_doldu: ilgili sayacı doldurulmuş kopyasını döndürür (kapı `tur` ve `yenilenme` gönderir). */
export function dolduYap(k, tur, yenilenme) {
  const t = tur === 'hafta' ? 'hafta' : 'pencere';
  return k?.[t] ? { ...k, [t]: { ...k[t], kullanilan: k[t].sinir, yenilenme: yenilenme || k[t].yenilenme } } : k;
}

function sureYaz(ms) {
  const dk = Math.max(1, Math.ceil(ms / 60000));
  if (dk < 60) return `${dk} dk`;
  if (dk < 1440) { const sa = Math.floor(dk / 60); const d = dk % 60; return d ? `${sa} sa ${d} dk` : `${sa} sa`; }
  const gun = Math.floor(dk / 1440); const sa = Math.floor((dk % 1440) / 60);
  return gun < 3 && sa ? `${gun} gün ${sa} sa` : `${gun} gün`;
}

function olc(tur) {
  const t = son?.[tur];
  if (!t) return null;
  const y = t.yenilenme ? Date.parse(t.yenilenme) : NaN;
  const kalan = y - Date.now();
  const etkin = kalan > 0;   // yenilenme geçtiyse sunucu sayacı sıfırlamıştır: "henüz kullanılmadı"
  const yuzde = !etkin ? 0 : t.kullanilan >= t.sinir ? 100 : Math.min(99, Math.round((t.kullanilan / t.sinir) * 100));
  return { tur, etkin, yuzde, kalan, baslangic: Math.round((y - TUR[tur].ms) / 1000) };
}

/** Çubuk grubu: turler = ['pencere','hafta']; ince = model panelindeki tek satır. Veri yokken `hidden`. */
export function kullanimKap(turler, ince = false) {
  const kap = el('div', { class: `ku-kap${ince ? ' ku-ince' : ''}`, hidden: true });
  for (const tur of turler) {
    const yuzde = el('span', { class: 'ku-yuzde' }); const sure = el('span', { class: 'ku-sure' }); const dolgu = el('i');
    const kok = el('div', { class: 'ku-satir', role: 'progressbar', 'aria-label': TUR[tur].ad, 'aria-valuemin': '0', 'aria-valuemax': '100' },
      el('span', { class: 'ku-ad', 'aria-hidden': 'true' }, TUR[tur].ad), el('span', { class: 'ku-yol', 'aria-hidden': 'true' }, dolgu), yuzde, sure);
    kok.querySelectorAll('.ku-yuzde, .ku-sure').forEach((e) => e.setAttribute('aria-hidden', 'true'));
    kap.append(kok);
    satirlar.add({ tur, ince, kap, kok, yuzde, sure, dolgu });
  }
  yenile();
  return kap;
}

function yenile() {
  for (const s of satirlar) {
    const o = son ? olc(s.tur) : null;
    s.kap.hidden = !o;
    if (!o) continue;
    const not = o.etkin ? `${sureYaz(o.kalan)} sonra yenilenir` : 'Henüz kullanılmadı';
    s.yuzde.textContent = o.etkin ? `%${o.yuzde}` : '';
    s.sure.textContent = !o.etkin ? not : s.ince ? `· ${sureYaz(o.kalan)}` : not;
    s.dolgu.style.transform = `scaleX(${o.yuzde / 100})`;
    s.kok.toggleAttribute('data-dolu', o.yuzde >= 100);
    s.kok.setAttribute('aria-valuenow', String(o.yuzde));
    s.kok.setAttribute('aria-valuetext', `${TUR[s.tur].ad}: ${o.etkin ? `yüzde ${o.yuzde}, ` : ''}${not}`);
  }
  altSatir();
}

// Yazı kutusunun altındaki satır (#kota): sınır dolunca kalıcı, %80'i geçince pencere başına bir kez ve 10 sn.
function altSatir() {
  const k = document.getElementById('kota');
  if (!k || !son) return;
  const ac = (metin, az) => { k.textContent = metin; k.toggleAttribute('data-az', az); k.setAttribute('data-ku', ''); k.setAttribute('role', 'status'); k.hidden = false; };
  const kapat = () => { clearTimeout(zaman); k.hidden = true; k.removeAttribute('data-ku'); durum = null; };
  const etkin = Object.keys(TUR).map(olc).filter((o) => o.etkin);
  const dolu = etkin.filter((o) => o.yuzde >= 100).sort((a, b) => b.kalan - a.kalan)[0];
  if (dolu) { clearTimeout(zaman); durum = 'dolu'; ac(`Kullanım sınırına ulaştın · ${sureYaz(dolu.kalan)} sonra yenilenir`, true); return; }
  if (durum === 'dolu') kapat();
  const yeni = etkin.filter((o) => o.yuzde >= 80 && uyariIsaretle(o)).sort((a, b) => b.yuzde - a.yuzde)[0];
  if (!yeni) return;
  clearTimeout(zaman); durum = 'uyari';
  ac(`${TUR[yeni.tur].ad}: %${yeni.yuzde} kullanıldı · ${sureYaz(yeni.kalan)} sonra yenilenir`, false);
  zaman = setTimeout(() => { if (durum === 'uyari') kapat(); }, 10000);
}
/** Bu pencere için uyarı daha önce gösterildiyse false; değilse işaretler ve true döner. */
function uyariIsaretle(o) {
  const anahtar = `kaan.ku80.${o.tur}.${o.baslangic}`;
  let var_ = uyarildi.has(anahtar);
  try { var_ = var_ || localStorage.getItem(anahtar) === '1'; localStorage.setItem(anahtar, '1'); } catch { /* yalnız bellekte tutulur */ }
  uyarildi.add(anahtar);
  return !var_;
}

setInterval(() => { if (!document.hidden) yenile(); }, 60000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) yenile(); });
