// Ayarlar penceresi: tema, yaratıcılık (sıcaklık), cevap uzunluğu, model bilgisi, tüm sohbetleri silme.
import * as depo from './depo.js?v=20261207174954';
import { VARSAYILAN_AYAR } from './sabitler.js?v=20261207174954';
import { temaDegistir, tercih } from './tema.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const pencere = $('ayarlar');
const sicaklik = $('ayar_sicaklik');
let hepsiniSilOnay = null;
let onerilen = 0.7; // modelin önerdiği sıcaklık (/v1/model); ayar boşken kaydırgaç bunu gösterir
let geri = { hepsiniSil: () => {} };

const sayiBicimi = (n, k = 2) => n.toLocaleString('tr-TR', { minimumFractionDigits: k, maximumFractionDigits: k });

// Cevap yazısı boyutu: yalnız bu cihazda (yerel tercih), <html data-yazi-boyu>
const YAZI_BOYU = 'kaan.yazi-boyu';
function yaziBoyu() { try { return localStorage.getItem(YAZI_BOYU) || 'normal'; } catch { return 'normal'; } }
function yaziBoyuUygula(d) { document.documentElement.dataset.yaziBoyu = d; }

function degerleriYaz() {
  const a = depo.ayarlariAl();
  sicaklik.value = a.sicaklik ?? onerilen;
  $('ayar_sicaklik_deger').textContent = a.sicaklik == null ? `${sayiBicimi(onerilen)} · önerilen` : sayiBicimi(a.sicaklik);
  document.querySelectorAll('input[name="tema"]').forEach((r) => { r.checked = r.value === tercih(); });
  document.querySelectorAll('input[name="yazi_boyu"]').forEach((r) => { r.checked = r.value === yaziBoyu(); });
}

function kaydirgacOku(o) {
  const once = depo.ayarlariAl();
  // Sıcaklık yalnızca kendi kaydırgacı oynatılınca sabitlenir; yoksa modelin önerisinde kalır
  const a = { ...once, sicaklik: o?.target === sicaklik ? Number(sicaklik.value) : once.sicaklik };
  depo.ayarlariKaydet(a);
  $('ayar_sicaklik_deger').textContent = a.sicaklik == null ? `${sayiBicimi(onerilen)} · önerilen` : sayiBicimi(a.sicaklik);
}

export function ayarlariAc() {
  degerleriYaz();
  ozetleriYaz();
  sifirlaOnay();
  pencere.classList.remove('kapaniyor');
  if (!pencere.open) pencere.showModal();
  if (genis.matches && !acik) ilkSayfayiAc();
}

/** Dışarıdan (çekmecedeki Dürüm Endeksi bağlantısı) Ayarlar'ı doğrudan bir bölümde açar. */
export function bolumdeAc(id) {
  ayarlariAc();
  if (acik && acik.id !== id) { acik.classList.remove('etkin'); acik = null; kok.classList.remove('geride'); }
  sayfaAc(id);
}

// Masaüstünde (≥ 900 px) Claude/ChatGPT ayarları gibi: solda bölüm listesi hep açık, sağda seçili bölüm. Telefonda sayfa yığını.
const genis = matchMedia('(min-width: 900px)');
function ilkSayfayiAc() {
  const ilk = [...pencere.querySelectorAll('.ayar-satir')].find((r) => !r.hidden && getComputedStyle(r).display !== 'none');
  if (ilk) sayfaAc(ilk.dataset.sayfa);
}

const telefon = matchMedia('(max-width: 639px)');
const azHareketMi = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Kapanış. Telefonda sayfa o anki yerinden aşağı kayarak (yavaşlayan eğri) biter, perde onunla söner (skill §2b-3). */
function kapat(sure = 300) {
  if (!pencere.open || pencere.classList.contains('kapaniyor')) return;
  pencere.classList.add('kapaniyor');
  const bitir = () => { geriGit(); pencere.classList.remove('kapaniyor'); pencere.style.transform = ''; pencere.style.transition = ''; pencere.style.removeProperty('--perde-sure'); pencere.close(); };
  if (azHareketMi()) { bitir(); return; }
  if (telefon.matches) {
    pencere.style.setProperty('--perde-sure', `${sure}ms`);
    pencere.style.transition = `transform ${sure}ms cubic-bezier(.2,.8,.2,1)`;
    pencere.style.transform = 'translateY(100%)';
    setTimeout(bitir, sure);
  } else setTimeout(bitir, 240);
}

// ---------------------------------------------------------------- Sayfa yığını (iOS Ayarlar gibi gezinme)
// Kök sayfada satırlar; satıra basınca o bölüm sağdan kayarak açılır. Geri: "‹ Ayarlar" düğmesi, sağa kaydırma, geri tuşu / Esc.
const kok = $('ayar_kok');
let acik = null;   // açık alt sayfa
const altSayfalar = () => [...pencere.querySelectorAll('.ayar-sayfa:not(.kok)')];

function ozetleriYaz() {
  const tema = { sistem: 'Sistem', acik: 'Açık', koyu: 'Koyu' }[tercih()] || '';
  $('ozet_gorunum').textContent = tema;
  const oku = pencere.querySelector('input[name="ses_oku"]:checked');
  $('ozet_ses').textContent = oku ? oku.nextElementSibling.textContent : '';
  pencere.querySelectorAll('.ayar-satir').forEach((r) => { r.hidden = !!$(r.dataset.sayfa)?.hidden; });
}

function sayfaAc(id) {
  const hedef = $(id);
  if (!hedef || hedef === acik) return;
  acik?.classList.remove('etkin');   // masaüstünde bölümden bölüme geçiş (telefonda acik burada hep boş)
  acik = hedef;
  pencere.querySelectorAll('[data-sayfa]').forEach((d) => d.toggleAttribute('aria-current', d.dataset.sayfa === id));
  hedef.classList.add('etkin');
  pencere.dispatchEvent(new CustomEvent('ayar-sayfa', { detail: id }));   // premium.js sayfa açılınca veriyi tazeler
  hedef.scrollTop = 0;
  kok.classList.add('geride');
  pencere.dataset.alt = '';
  if (!genis.matches) hedef.querySelector('.geri-dugme')?.focus({ preventScroll: true });
}

function geriGit() {
  if (!acik) return false;
  const eski = acik;
  acik = null;
  kok.classList.remove('geride');
  delete pencere.dataset.alt;
  eski.classList.remove('etkin');
  pencere.querySelectorAll('[aria-current]').forEach((d) => d.removeAttribute('aria-current'));
  pencere.querySelector(`.ayar-satir[data-sayfa="${eski.id}"]`)?.focus({ preventScroll: true });
  ozetleriYaz();
  return true;
}

function sayfalariKur() {
  for (const sayfa of altSayfalar()) {
    const ust = document.createElement('div');
    ust.className = 'ayar-alt-ust';
    ust.innerHTML = '<button type="button" class="geri-dugme"><svg class="simge" aria-hidden="true"><use href="#i-sol"/></svg><span>Ayarlar</span></button><h3></h3>';
    ust.querySelector('h3').textContent = sayfa.dataset.baslik;
    ust.querySelector('button').addEventListener('click', geriGit);
    sayfa.prepend(ust);
  }
  pencere.addEventListener('click', (o) => {
    const t = o.target.closest('[data-sayfa]');
    if (t && pencere.contains(t)) sayfaAc(t.dataset.sayfa);
  });
  pencere.addEventListener('change', (o) => { if (o.target.name === 'ses_oku' || o.target.name === 'tema') ozetleriYaz(); });
}

/** Dokunma: aşağı çekme sayfayı kapatır (en üstteyken), alt sayfada sağa kaydırma geri götürür. İkisi de parmağı izler. */
function dokunmaYonet() {
  let s = null;
  pencere.addEventListener('touchstart', (o) => {
    if (o.touches.length !== 1 || o.target.closest('input[type="range"], textarea, select')) return;
    const t = o.touches[0];
    s = { x: t.clientX, y: t.clientY, t: performance.now(), tur: null, d: 0, ust: !!o.target.closest('.ayarlar-ust, .ayar-alt-ust') };
  }, { passive: true });
  pencere.addEventListener('touchmove', (o) => {
    if (!s) return;
    const t = o.touches[0];
    const dx = t.clientX - s.x;
    const dy = t.clientY - s.y;
    if (s.tur === null) {
      if (Math.abs(dx) < 8 && Math.abs(dy) < 8) return;
      if (acik && !genis.matches && dx > 0 && Math.abs(dx) > Math.abs(dy) * 1.2) s.tur = 'geri';
      else if (telefon.matches && dy > 0 && Math.abs(dy) > Math.abs(dx) && (s.ust || (acik || kok).scrollTop <= 0)) s.tur = 'kapat';
      else { s = null; return; }
      (s.tur === 'geri' ? [acik, kok] : [pencere]).forEach((e) => { e.style.transition = 'none'; });
    }
    o.preventDefault();
    if (s.tur === 'kapat') {
      s.d = Math.max(0, dy - 8);
      pencere.style.transform = `translateY(${s.d}px)`;
    } else {
      const w = pencere.clientWidth;
      s.d = Math.max(0, Math.min(w, dx));
      acik.style.transform = `translateX(${s.d}px)`;
      kok.style.transform = `translateX(${-0.3 * (w - s.d)}px)`;
      kok.style.opacity = String(0.55 + 0.45 * (s.d / w));
    }
  }, { passive: false });
  const birak = () => {
    if (!s?.tur) { s = null; return; }
    const hiz = s.d / Math.max(1, performance.now() - s.t);
    if (s.tur === 'kapat') {
      const yukseklik = pencere.getBoundingClientRect().height;
      if (s.d > Math.min(140, yukseklik * 0.25) || hiz > 0.5) {
        const sure = Math.round(Math.min(340, Math.max(160, (yukseklik - s.d) / Math.max(hiz, 1.4))));
        s = null;
        kapat(sure);
        return;
      }
      pencere.style.transition = '';
      pencere.style.transform = '';
    } else {
      const w = pencere.clientWidth;
      const sayfa = acik;
      const don = s.d > w / 3 || hiz > 0.45;
      const sure = Math.round(Math.min(320, Math.max(160, (don ? w - s.d : s.d) / Math.max(hiz, 1.2))));
      [sayfa, kok].forEach((e) => { e.style.transition = `transform ${sure}ms cubic-bezier(.2,.8,.2,1), opacity ${sure}ms linear`; });
      sayfa.style.transform = don ? `translateX(${w}px)` : 'translateX(0)';
      kok.style.transform = don ? 'translateX(0)' : `translateX(${-0.3 * w}px)`;
      kok.style.opacity = don ? '1' : '0.55';
      setTimeout(() => {
        [sayfa, kok].forEach((e) => { e.style.transition = e.style.transform = e.style.opacity = ''; });
        if (don) geriGit();
      }, sure);
    }
    s = null;
  };
  pencere.addEventListener('touchend', birak);
  pencere.addEventListener('touchcancel', birak);
}

function sifirlaOnay() {
  clearTimeout(hepsiniSilOnay);
  const d = $('hepsini_sil');
  d.textContent = 'Tüm sohbetleri sil';
  d.removeAttribute('data-onay');
}

/** Süre biçimi: 75 sn → "1 dk", 4000 sn → "1 sa 6 dk" */
function sureYaz(sn) {
  if (sn < 60) return `${Math.round(sn)} sn`;
  const dk = Math.floor(sn / 60);
  if (dk < 60) return `${dk} dk`;
  const sa = Math.floor(dk / 60);
  return sa < 24 ? `${sa} sa ${dk % 60} dk` : `${Math.floor(sa / 24)} gün ${sa % 24} sa`;
}

/** model: /v1/model cevabı; saglik: /v1/saglik cevabı (ikisi de boş olabilir). */
export function modelBilgisiYaz(model, saglik) {
  const dl = $('model_bilgi');
  dl.replaceChildren();
  const satir = (ad, deger) => {
    const d = document.createElement('div');
    const dt = document.createElement('dt');
    const dd = document.createElement('dd');
    dt.textContent = ad;
    dd.textContent = deger;
    d.append(dt, dd);
    dl.append(d);
  };
  if (!model) {
    satir('Durum', 'Bilgi alınamadı');
    $('model_uyari').textContent = '';
    return;
  }
  if (typeof model.onerilen?.sicaklik === 'number') onerilen = model.onerilen.sicaklik;
  satir('Ad', model.ad);
  satir('Sürüm', model.surum);
  $('ozet_surum').textContent = model.surum || '';
  if (model.parametre_sayisi) satir('Boyut', `${(model.parametre_sayisi / 1e6).toLocaleString('tr-TR', { maximumFractionDigits: 1 })} milyon parametre`);
  if (model.baglam_uzunlugu) satir('Hafıza', `${model.baglam_uzunlugu.toLocaleString('tr-TR')} parça`);
  if (saglik?.calisma_sn != null) satir('Açık kalma süresi', sureYaz(saglik.calisma_sn));
  $('model_uyari').textContent = `${model.uyari || ''} Hafıza dolunca en eski mesajlar unutulur.`.trim();
}

export function ayarlarBaslat({ hepsiniSil }) {
  geri = { hepsiniSil };
  $('ayarlar_kapat').addEventListener('click', () => kapat());
  sayfalariKur();
  dokunmaYonet();
  pencere.addEventListener('cancel', (o) => { o.preventDefault(); if (genis.matches || !geriGit()) kapat(); });   // masaüstünde Esc doğrudan kapatır
  genis.addEventListener('change', () => { if (pencere.open && genis.matches && !acik) ilkSayfayiAc(); });   // geri tuşu / Esc: önce bir üst sayfa
  pencere.addEventListener('click', (o) => { if (o.target === pencere) kapat(); });
  pencere.addEventListener('close', sifirlaOnay);
  sicaklik.addEventListener('input', kaydirgacOku);
  document.querySelectorAll('input[name="tema"]').forEach((r) => {
    r.addEventListener('change', () => {
      const k = r.getBoundingClientRect();
      temaDegistir(r.value, { x: k.left + k.width / 2, y: k.top + k.height / 2 });
    });
  });
  yaziBoyuUygula(yaziBoyu());
  document.querySelectorAll('input[name="yazi_boyu"]').forEach((r) => r.addEventListener('change', () => {
    try { localStorage.setItem(YAZI_BOYU, r.value); } catch { /* sorun değil */ }
    yaziBoyuUygula(r.value);
  }));
  $('ayar_sifirla').addEventListener('click', () => {
    depo.ayarlariKaydet(VARSAYILAN_AYAR);
    degerleriYaz();
  });
  $('hepsini_sil').addEventListener('click', (o) => {
    const d = o.currentTarget;
    if (d.hasAttribute('data-onay')) { sifirlaOnay(); geri.hepsiniSil(); kapat(); return; }
    d.setAttribute('data-onay', '');
    d.textContent = 'Emin misiniz? Tekrar basın';
    hepsiniSilOnay = setTimeout(sifirlaOnay, 4000);
  });
  $('ayarlar_ac').addEventListener('click', ayarlariAc);
}
