// Kullanıcı adı: adı olmayan girişli kullanıcıya (yenilikler ve izin penceresinden sonra) bir kez sorulur; "Sonra" denirse
// bir sonraki açılışta yeniden sorulur. Ayarlar → Hesap ve güvenlik → Kullanıcı adı'ndan değiştirilir (7 günde bir, kapı denetler).
// Kurallar kapıda (products/kapi/kullanici_adi.py); burada yalnız anında geri bildirim için kaba ön denetim yapılır.
import * as api from './api.js?v=20261207174954';
import { oturumAbone, oturumBilgisi, oturumYukle } from './oturum.js?v=20261207174954';
import { YENILIKLER } from './yenilikler.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const SONRA = 'kaan.kadi_sonra';

/** Kapıdaki küçültmeyle aynı: Türkçe I→ı, İ→i, baştaki @ ve boşluk atılır. */
export const kucult = (s) => String(s || '').trim().replace(/^@+/, '').replace(/I/g, 'ı').replace(/İ/g, 'i').toLowerCase();

/** Görünen addan öneri: "Ayşe Nur Kaya" → "ayşe.nur.kaya" (geçersiz harfler atılır). */
export function oneri(ad) {
  let s = kucult(ad).replace(/\s+/g, '.').replace(/[^a-z0-9çğıöşü_.]/g, '').replace(/\.{2,}/g, '.').replace(/^[^a-zçğıöşü]+/, '');
  s = s.slice(0, 20).replace(/[._]+$/, '');
  return s.length >= 3 ? s : '';
}

/** Sunucuya sormadan söylenebilen biçim hatası (yoksa null). */
function bicimHatasi(s) {
  if (!s) return '';
  if (/[^a-z0-9çğıöşü_.]/.test(s)) return 'Yalnız harf, rakam, alt çizgi ( _ ) ve nokta kullanabilirsin.';
  if (!/^[a-zçğıöşü]/.test(s)) return 'Harfle başlamalı.';
  if (s.length < 3) return 'En az 3 karakter olmalı.';
  if (/\.\./.test(s)) return 'İki nokta yan yana olamaz.';
  if (/[._]$/.test(s)) return 'Nokta ya da alt çizgiyle bitemez.';
  return null;
}

let sira = 0;          // son yazılanın sorusu: eski cevaplar yenisini ezmesin
let zaman = 0;
let uygunAd = null;

function durumYaz(metin, tur = '') {
  const d = $('kadi_durum');
  d.textContent = metin;
  d.dataset.tur = tur;
}

function denetle() {
  const girdi = $('kadi_girdi');
  const s = kucult(girdi.value);
  const no = ++sira;
  uygunAd = null;
  $('kadi_kaydet').disabled = true;
  clearTimeout(zaman);
  const b = bicimHatasi(s);
  if (b !== null) { durumYaz(b, b ? 'hata' : ''); return; }
  if (s === oturumBilgisi()?.kullanici?.kullanici_adi) { durumYaz('Şu anki kullanıcı adın.', ''); return; }
  durumYaz('Bakılıyor…', 'bekle');
  zaman = setTimeout(async () => {
    try {
      const c = await api.kullaniciAdiUygun(s);
      if (no !== sira) return;
      if (c.uygun) { uygunAd = c.ad; $('kadi_kaydet').disabled = false; durumYaz(`@${c.ad} kullanılabilir.`, 'tamam'); }
      else durumYaz(c.neden || 'Bu ad kullanılamaz.', 'hata');
    } catch (h) {
      if (no === sira) durumYaz(h?.message || 'Şu an bakılamadı. Biraz sonra yeniden dene.', 'hata');
    }
  }, 350);
}

function kapat(sonra = false) {
  const p = $('kadi_pencere');
  if (!p.open) return;
  if (sonra) { try { sessionStorage.setItem(SONRA, '1'); } catch { /* sorun değil */ } }
  p.classList.add('kapaniyor');
  setTimeout(() => { p.classList.remove('kapaniyor'); p.close(); }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 240);
}

/** Pencereyi açar. Değiştirme ise mevcut ad, ilk seçimse görünen addan öneri doldurulur. */
export function kullaniciAdiSor() {
  const p = $('kadi_pencere');
  if (p.open) return;
  const k = oturumBilgisi()?.kullanici || {};
  const ilk = !k.kullanici_adi;
  $('kadi_baslik').textContent = ilk ? 'Kullanıcı adını seç' : 'Kullanıcı adını değiştir';
  $('kadi_sonra').textContent = ilk ? 'Sonra' : 'Vazgeç';
  $('kadi_girdi').value = k.kullanici_adi || oneri(k.ad);
  durumYaz('');
  p.showModal();
  denetle();
  $('kadi_girdi').focus();
  $('kadi_girdi').select();
}

async function kaydet() {
  const ad = uygunAd;
  if (!ad) return;
  const d = $('kadi_kaydet');
  d.disabled = true;
  d.setAttribute('aria-busy', 'true');
  try {
    await api.kullaniciAdiKaydet(ad);
    await oturumYukle();
    durumYaz(`Kullanıcı adın artık @${ad}.`, 'tamam');
    navigator.vibrate?.(10);
    setTimeout(() => kapat(), 450);
  } catch (h) {
    durumYaz(h?.message || 'Kaydedilemedi. Biraz sonra yeniden dene.', 'hata');
    d.disabled = false;
  } finally {
    d.removeAttribute('aria-busy');
  }
}

/** Girişli, adı yok, önünde başka ekran yokken (yenilikler görüldükten sonra) bir kez sorar. */
function gerekirseSor(b) {
  if (!b || b.kullanici?.kullanici_adi || !b.kullanici) return;
  try { if (sessionStorage.getItem(SONRA) === '1') return; } catch { /* sor */ }
  const bekle = () => {
    const g = oturumBilgisi();
    if (!g || g.kullanici?.kullanici_adi) return;
    let yenilikGoruldu = true;
    let tanismaBitti = true;
    try {
      yenilikGoruldu = (localStorage.getItem('kaan.yenilik') || '') >= YENILIKLER[0].kimlik;
      tanismaBitti = localStorage.getItem('kaan.tanisma') === '1';
    } catch { /* açık say */ }
    const acilis = $('acilis');
    const hazir = tanismaBitti && yenilikGoruldu && (!acilis || acilis.hasAttribute('data-gizli')) && $('giris').hidden && $('yas').hidden
      && $('tanisma').hidden && $('sesli').hidden && !(g.riza && !g.riza.onaylandi) && !document.querySelector('dialog[open]');
    if (hazir) setTimeout(() => { if (!document.querySelector('dialog[open]')) kullaniciAdiSor(); else bekle(); }, 700);
    else setTimeout(bekle, 800);
  };
  bekle();
}

export function kullaniciAdiBaslat() {
  const p = $('kadi_pencere');
  if (!p) return;
  $('kadi_girdi').addEventListener('input', denetle);
  $('kadi_form').addEventListener('submit', (o) => { o.preventDefault(); kaydet(); });
  $('kadi_sonra').addEventListener('click', () => kapat(true));
  p.addEventListener('cancel', (o) => { o.preventDefault(); kapat(true); });
  p.addEventListener('click', (o) => { if (o.target === p) kapat(true); });
  $('hesap_kadi')?.addEventListener('click', kullaniciAdiSor);
  let soruldu = false;
  oturumAbone((b) => { if (!soruldu && b) { soruldu = true; gerekirseSor(b); } });
}
