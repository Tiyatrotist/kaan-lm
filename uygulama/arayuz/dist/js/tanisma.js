// Tanışma (onboarding). Cal AI kalıbından uyarlama (bkz. ARAYUZ_DURUM "Tanışma v2"): üstte geri + ilerleme çubuğu, ekran başına
// tek soru, büyük seçenek kartları, altta tek "Devam"; sonda "hazırlanıyor" halkası ve seçimlerin özeti, ardından kayıt/giriş.
// Uyarlamada bilerek ALINMAYANLAR: kişisel veri soruları (cinsiyet, doğum tarihi, "bizi nereden duydun"), sahte yükleme,
// puan isteme, ödeme duvarı. Her sorunun cihazda bir sonucu var; cevaplar sunucuya gitmez. Skill kaan-tasarim.
import { geriyleKapat } from './geri.js?v=20261207174954';
import { kaanYazisi, isaret, tohumdan, azHareket, el } from './gorunum.js?v=20261207174954';
import { oturumAbone, girisGerekliMi, oturumBilgisi, oturumYukle } from './oturum.js?v=20261207174954';
import { temaDegistir } from './tema.js?v=20261207174954';
import { sesVar, sesAyari, sesAyariKaydet } from './ses.js?v=20261207174954';
import * as depo from './depo.js?v=20261207174954';
import * as api from './api.js?v=20261207174954';
import { yeniliklerGoruldu } from './yenilikler.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const ANAHTAR = 'kaan.tanisma';
export const ILGI_ANAHTAR = 'kaan.ilgi';
const yapildi = () => { try { return localStorage.getItem(ANAHTAR) === '1'; } catch { return true; } };
const titret = () => { try { navigator.vibrate?.(8); } catch { /* yok */ } };
const sure = (ms) => (azHareket() ? 0 : ms);

let kuruldu = false;
let acik = false;
let adim = 0;
let hazirBitti = false;
let geriIzle = null;   // Android geri tuşu: bir önceki adım (ilk adımda ve hazırlanırken yok)
function geriKur() {
  geriIzle?.bitir();
  geriIzle = acik && adim > 0 && ad(adimlar()[adim]) !== 'hazir' ? geriyleKapat(() => { geriIzle = null; git(adim - 1); }) : null;
}

const adimlar = () => [...$('tanisma_adimlar').children].filter((s) => !(s.dataset.adim === 'ses' && !sesVar()));
const ad = (s) => s.dataset.adim;
const secili = (s) => [...s.querySelectorAll('.secenek[aria-checked="true"], .secenek[aria-pressed="true"]')];

function gorselleriKur() {
  if (kuruldu) return;
  kuruldu = true;
  $('tanisma_logo').append(kaanYazisi({ durum: 'gir', kayma: true }));
  $('tanisma_isaret').append(isaret(88, 'dusun', tohumdan('tanisma')));
}

/** Seçim anında uygulanır: tema canlı değişir, diğerleri yerel tercihe yazılır. */
function uygula(adimAdi, deger, dugme) {
  if (adimAdi === 'uzunluk') depo.secimYaz({ efor: Number(deger) <= 60 ? 1 : Number(deger) <= 120 ? 2 : 3 }); // eski uzunluk seçimi → efor durağı
  else if (adimAdi === 'ses') sesAyariKaydet({ ...sesAyari(), oku: deger });
  else if (adimAdi === 'katki') {
    // Seçim bu cihazda tutulur; girişten sonraki izin penceresi bu seçimle dolu gelir ve kullanıcı "Devam et" ile onaylar
    // (açık rıza yine kullanıcının kendi onayıyla verilir). İzinlerini zaten onaylamış kullanıcıda doğrudan uygulanır.
    try { localStorage.setItem('kaan.katki', deger); } catch { /* pencere boş gelir */ }
    const b = oturumBilgisi();
    if (b?.riza?.onaylandi) api.rizaKaydet(deger === 'acik', deger === 'acik').then(() => oturumYukle()).catch(() => {});
  } else if (adimAdi === 'tema') {
    const k = dugme.getBoundingClientRect();
    temaDegistir(deger, { x: k.left + k.width / 2, y: k.top + k.height / 2 });
  }
}

function ilgiKaydet(s) {
  const d = secili(s).map((b) => b.dataset.deger);
  try { localStorage.setItem(ILGI_ANAHTAR, JSON.stringify(d)); } catch { /* sorun değil */ }
  document.dispatchEvent(new CustomEvent('kaan-ilgi'));
}

function altiYaz() {
  const s = adimlar()[adim];
  const ileri = $('tanisma_ileri');
  const ikincil = $('tanisma_ikincil');
  const soru = s.querySelector('.secenekler');
  ileri.disabled = (soru && secili(s).length === 0) || (ad(s) === 'hazir' && !hazirBitti);
  ileri.textContent = adim === 0 ? 'Başlayalım'
    : ad(s) === 'durust' || ad(s) === 'tanit' ? 'Devam'
      : ad(s) === 'hazir' ? (girisGerekliMi() ? 'Hesabını oluştur' : 'Başla')
        : 'Devam';
  ikincil.hidden = adim !== 0;
  ikincil.textContent = girisGerekliMi() ? 'Hesabım var, giriş yap' : 'Şimdi değil';
  const n = adimlar().length - 1;
  const oran = adim / n;
  $('tanisma_ilerleme').style.setProperty('--oran', String(oran));
  $('tanisma_ilerleme').setAttribute('aria-valuenow', String(Math.round(oran * 100)));
  $('tanisma').toggleAttribute('data-ilk', adim === 0);
  $('tanisma').toggleAttribute('data-son', ad(s) === 'hazir');
}

function git(yeni) {
  const liste = adimlar();
  if (yeni < 0 || yeni >= liste.length || yeni === adim) return;
  const yon = yeni > adim ? 'ileri' : 'geri';
  const eski = liste[adim];
  const s = liste[yeni];
  adim = yeni;
  eski.dataset.gecis = `cik-${yon}`;
  setTimeout(() => { if (eski !== adimlar()[adim]) { eski.hidden = true; delete eski.dataset.gecis; } }, sure(380));
  s.hidden = false;
  s.dataset.gecis = `gir-${yon}`;
  s.querySelector('.secenekler')?.querySelectorAll('.secenek').forEach((b, i) => b.style.setProperty('--sira', String(i)));
  altiYaz();
  s.querySelector('h2')?.focus({ preventScroll: true, focusVisible: false });
  if (ad(s) === 'hazir' && yon === 'ileri') hazirla(s);
  geriKur();
}

/** Son adım: seçimler gerçekten uygulandı; halka dolarken her biri listeye düşer (sahte bekleme yok, ~1,6 sn). */
function hazirla() {
  hazirBitti = false;
  const etiket = (adimAdi) => {
    const s = adimlar().find((x) => ad(x) === adimAdi);
    if (!s) return null;
    const b = secili(s).map((x) => x.querySelector('strong').textContent);
    return b.length ? b.join(', ') : null;
  };
  const satirlar = [
    ['Örnek sorular', etiket('amac') || 'Karışık'],
    ['Cevaplar', etiket('uzunluk')],
    ['Sesli okuma', etiket('ses')],
    ['Görünüm', etiket('tema')],
    ['Gelişime katkı', { acik: 'Açık', kapali: 'Kapalı' }[secili(adimlar().find((x) => ad(x) === 'katki'))[0]?.dataset.deger] || null],
  ].filter(([, d]) => d);
  const liste = $('tanisma_ozet');
  liste.replaceChildren();
  const halka = $('tanisma_halka');
  halka.removeAttribute('data-bitti');
  $('tn_hazir').textContent = 'Seni tanıyorum…';
  const toplam = sure(1600);
  const bas = performance.now();
  let eklenen = 0;
  const kare = (t) => {
    const o = toplam ? Math.min(1, (t - bas) / toplam) : 1;
    const e = 1 - (1 - o) ** 3;
    halka.style.setProperty('--oran', String(e));
    $('tanisma_yuzde').textContent = `${Math.round(e * 100)}%`;
    while (eklenen < satirlar.length && o >= (eklenen + 1) / (satirlar.length + 1)) {
      const [a, d] = satirlar[eklenen++];
      liste.append(el('li', {}, el('span', { class: 'hazir-ad' }, a), el('span', { class: 'hazir-deger' }, d)));
    }
    if (o < 1) { requestAnimationFrame(kare); return; }
    while (eklenen < satirlar.length) {
      const [a, d] = satirlar[eklenen++];
      liste.append(el('li', {}, el('span', { class: 'hazir-ad' }, a), el('span', { class: 'hazir-deger' }, d)));
    }
    halka.setAttribute('data-bitti', '');
    $('tn_hazir').textContent = 'Hazırsın.';
    hazirBitti = true;
    titret();
    altiYaz();
  };
  requestAnimationFrame(kare);
}

export function tanismaGoster() {
  const t = $('tanisma');
  if (acik) return;
  acik = true;
  gorselleriKur();
  adim = 0;
  hazirBitti = false;
  adimlar().forEach((s, i) => { s.hidden = i !== 0; delete s.dataset.gecis; });
  t.querySelectorAll('.secenek').forEach((b) => { b.setAttribute(b.hasAttribute('aria-pressed') ? 'aria-pressed' : 'aria-checked', 'false'); });
  t.hidden = false;
  t.classList.remove('kapaniyor');
  $('uygulama').inert = true;
  altiYaz();
  setTimeout(() => $('tanisma_ileri').focus({ preventScroll: true, focusVisible: false }), 400);
}

function bitir() {
  geriIzle?.bitir();
  geriIzle = null;
  try { localStorage.setItem(ANAHTAR, '1'); } catch { /* bir dahaki açılışta yeniden gösterilir */ }
  yeniliklerGoruldu();   // yeni gelen, "neler yeni" penceresini hemen ardından görmesin
  const t = $('tanisma');
  t.classList.add('kapaniyor');
  setTimeout(() => {
    t.hidden = true;
    t.classList.remove('kapaniyor');
    acik = false;
    $('uygulama').inert = !$('giris').hidden || !$('yas').hidden;
    if (!$('giris').hidden) $('giris_google')?.focus({ preventScroll: true, focusVisible: false });   // sıradaki: kayıt / giriş
  }, sure(420));
}

/** Bir kez açar: yeni gelen için girişten ÖNCE (giriş ekranının üstünde; son adım → kayıt/giriş), girişli ama izlememiş
 *  (eski beta) kullanıcı için girişten sonra. Açılış animasyonu ve yaş ekranı bitene kadar bekler. */
function gerekirseAc(b) {
  if ((!b && !girisGerekliMi()) || yapildi() || acik) return;
  const bekle = () => {
    const acilis = $('acilis');
    const hazir = (!acilis || acilis.hasAttribute('data-gizli')) && (b ? $('giris').hidden : true) && $('yas').hidden && !document.querySelector('dialog[open]');
    if (hazir) tanismaGoster(); else setTimeout(bekle, 400);
  };
  bekle();
}

export function tanismaBaslat() {
  const t = $('tanisma');
  $('tanisma_adimlar').addEventListener('click', (o) => {
    const b = o.target.closest('.secenek');
    if (!b) return;
    const s = b.closest('.tanisma-adim');
    if (b.hasAttribute('aria-pressed')) {
      b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'));
      ilgiKaydet(s);
    } else {
      s.querySelectorAll('.secenek').forEach((x) => x.setAttribute('aria-checked', String(x === b)));
      uygula(ad(s), b.dataset.deger, b);
    }
    titret();
    altiYaz();
  });
  $('tanisma_ileri').addEventListener('click', () => {
    if (adim >= adimlar().length - 1) bitir(); else git(adim + 1);
  });
  $('tanisma_geri').addEventListener('click', () => git(adim - 1));
  $('tanisma_ikincil').addEventListener('click', bitir);
  t.addEventListener('keydown', (o) => { if (o.key === 'Escape' && adim > 0) { o.preventDefault(); git(adim - 1); } });
  // sağa kaydırma = geri (iOS gezinme hareketi); hazırlanma sürerken geri yok
  let d = null;
  t.addEventListener('touchstart', (o) => { d = o.touches.length === 1 ? { x: o.touches[0].clientX, y: o.touches[0].clientY } : null; }, { passive: true });
  t.addEventListener('touchend', (o) => {
    if (!d) return;
    const c = o.changedTouches[0];
    const dx = c.clientX - d.x;
    const dy = c.clientY - d.y;
    d = null;
    if (dx > 70 && Math.abs(dy) < 50 && adim > 0 && ad(adimlar()[adim]) !== 'hazir') git(adim - 1);
  }, { passive: true });
  $('tanisma_ac')?.addEventListener('click', () => { document.getElementById('ayarlar')?.close(); tanismaGoster(); });
  oturumAbone(gerekirseAc);
}
