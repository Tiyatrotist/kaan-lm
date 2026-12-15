// Belge ekle (products/BELGE_SOZLESMESI.md §3): dosya tarayıcıda metne çevrilir (pdf.js, mammoth), parça parça sunucuya gider.
// Tek belge; metin yalnız bellekte durur (localStorage'a yazılmaz). Kütüphaneler yalnız dosya seçilince yüklenir.
import { belgeAc, belgeEkle, belgeHazir, belgeSil, ApiHatasi } from './api.js?v=20261207174954';
import { el, simge } from './gorunum.js?v=20261207174954';

const PDFJS = '../vendor/pdfjs-4.10.38/pdf.min.mjs';
const PDFJS_ISCI = '/vendor/pdfjs-4.10.38/pdf.worker.min.mjs';
const MAMMOTH = '/vendor/mammoth-1.13.0/mammoth.browser.min.js';
const PARCA = 24000;          // sözleşme: parça başına en fazla karakter
const GOVDE_ENFAZLA = 60000;  // nginx sınırı 64 KB; JSON kaçışları (\n, \f) baytı büyütür
const METIN_ENFAZLA = 300000; // belge başına en fazla karakter (~100 sayfa)
const DOSYA_ENFAZLA = 40 * 1024 * 1024;
const NOT_ANAHTAR = 'kaan-belge-not';
const $ = (id) => document.getElementById(id);

let destek = false;
let b = null; // {durum, ad, id, sayfa, karakter, ozet, mesaj, uyari, oran, kontrol, iptal}

const bayt = (s) => new TextEncoder().encode(JSON.stringify({ metin: s })).length;

/** Metni ≤ 24.000 karakterlik, gövdesi ≤ 60 KB parçalara böler; kesim boşlukta olur, birleştirince metin aynen çıkar. */
export function parcala(metin) {
  const out = [];
  let m = metin;
  while (m) {
    let n = Math.min(PARCA, m.length);
    while (n > 1 && bayt(m.slice(0, n)) > GOVDE_ENFAZLA) n = Math.floor(n * 0.8);
    if (n < m.length) {
      const bosluk = m.slice(Math.max(1, n - 400), n).search(/\s\S*$/);
      if (bosluk >= 0) n = Math.max(1, n - 400) + bosluk + 1;
    }
    out.push(m.slice(0, n));
    m = m.slice(n);
  }
  return out;
}

/** Uzun adı ortadan kısaltır, uzantıyı korur. */
export function adKisalt(ad, en = 28) {
  if (ad.length <= en) return ad;
  const uz = ad.match(/\.[^.]{1,5}$/)?.[0] || '';
  const g = ad.slice(0, ad.length - uz.length);
  const kal = Math.max(4, en - uz.length - 1);
  const on = Math.ceil(kal * 0.65);
  return `${g.slice(0, on)}…${g.slice(g.length - (kal - on))}${uz}`;
}

// ---------------------------------------------------------------- Dosya → metin

class Uyari extends Error {}

async function metinCikar(dosya, ilerle) {
  const ad = dosya.name.toLowerCase();
  const uzanti = ad.slice(ad.lastIndexOf('.'));
  if (dosya.size > DOSYA_ENFAZLA) throw new Uyari('Dosya çok büyük (en fazla 40 MB).');
  if (uzanti === '.txt' || uzanti === '.md') {
    if (dosya.type && !/^text\//.test(dosya.type)) throw new Uyari('Bu dosya düz metin değil.');
    return { metin: await dosya.text() };
  }
  if (uzanti === '.docx') {
    await new Promise((ok, hata) => {
      if (window.mammoth) return ok();
      const s = el('script', { src: MAMMOTH });
      s.onload = ok;
      s.onerror = () => hata(new Uyari('Belge okuyucu yüklenemedi. Bağlantını denetleyip yeniden dene.'));
      document.head.append(s);
    });
    try {
      const r = await window.mammoth.extractRawText({ arrayBuffer: await dosya.arrayBuffer() });
      return { metin: r.value };
    } catch { throw new Uyari('Bu Word dosyası okunamadı; bozuk ya da şifreli olabilir.'); }
  }
  if (uzanti === '.pdf') {
    let pdfjs;
    try {
      pdfjs = await import(PDFJS);
      pdfjs.GlobalWorkerOptions.workerSrc = PDFJS_ISCI;
    } catch { throw new Uyari('Belge okuyucu yüklenemedi. Bağlantını denetleyip yeniden dene.'); }
    let pdf;
    try { pdf = await pdfjs.getDocument({ data: new Uint8Array(await dosya.arrayBuffer()) }).promise; } catch (h) {
      throw new Uyari(h?.name === 'PasswordException' ? 'Bu PDF şifreli; şifresiz bir kopyasını ekle.' : 'Bu PDF okunamadı; bozuk olabilir.');
    }
    const sayfalar = [];
    let uzunluk = 0;
    let kesildi = false;
    try {
      for (let i = 1; i <= pdf.numPages; i++) {
        const sayfa = await pdf.getPage(i);
        const t = await sayfa.getTextContent();
        const s = t.items.map((o) => (o.str ?? '') + (o.hasEOL ? '\n' : '')).join('');
        sayfa.cleanup();
        sayfalar.push(s);
        uzunluk += s.length + 1;
        ilerle(i / pdf.numPages);
        if (uzunluk > METIN_ENFAZLA && i < pdf.numPages) { kesildi = true; break; }
      }
    } catch { throw new Uyari('Bu PDF okunamadı; bozuk olabilir.'); }
    finally { pdf.destroy(); }
    const harf = sayfalar.join('').replace(/\s/g, '').length;
    if (harf < Math.max(40, sayfalar.length * 20)) throw new Uyari('Bu PDF’te okunabilir metin yok (taranmış olabilir). Hiçbir şey gönderilmedi.');
    return { metin: sayfalar.join('\f'), sayfa: sayfalar.length, kesildi, toplamSayfa: pdf.numPages };
  }
  throw new Uyari('Yalnız PDF, DOCX, TXT ve MD dosyaları eklenebilir.');
}

// ---------------------------------------------------------------- Yükleme

function bosMetin(m) { return !m.replace(/\s/g, ''); }

async function yukle(dosya) {
  const o = { durum: 'okunuyor', ad: dosya.name.slice(0, 200), oran: 0.05, kontrol: new AbortController(), iptal: false, ilkNot: !notGorulduMu() };
  b = o;
  ciz();
  const canli = () => b === o && !o.iptal;
  try {
    const r = await metinCikar(dosya, (x) => { if (canli()) { o.oran = x * 0.4; ciz(); } });
    if (!canli()) return;
    let metin = r.metin.replace(/\r\n?/g, '\n').replace(/\u0000/g, '');
    if (bosMetin(metin)) throw new Uyari('Bu dosyada okunabilir metin yok. Hiçbir şey gönderilmedi.');
    if (metin.length > METIN_ENFAZLA || r.kesildi) {
      metin = metin.slice(0, METIN_ENFAZLA);
      const bos = metin.search(/\s\S*$/);
      if (bos > METIN_ENFAZLA - 400) metin = metin.slice(0, bos);
      const sayfa = r.sayfa ? Math.min(r.sayfa, metin.split('\f').length) : null;
      o.uyari = sayfa ? `Belge çok uzun; ilk ${sayfa} sayfası eklendi.` : 'Belge çok uzun; ilk ~100 sayfalık kısmı (300.000 karakter) eklendi.';
      if (sayfa) r.sayfa = sayfa;
    }
    o.sayfa = r.sayfa || null;
    const parcalar = parcala(metin);
    o.durum = 'gonderiliyor';
    for (let i = 0; i < parcalar.length; i++) {
      o.ilerleme = [i + 1, parcalar.length];
      o.oran = 0.4 + 0.55 * (i / parcalar.length);
      ciz();
      if (i === 0) o.id = (await belgeAc(o.ad, parcalar[0], o.kontrol.signal)).belge_id;
      else await belgeEkle(o.id, parcalar[i], o.kontrol.signal);
      if (!canli()) { if (o.id) belgeSil(o.id).catch(() => {}); return; }
    }
    o.durum = 'hazirlaniyor';
    o.oran = 0.97;
    ciz();
    const h = await belgeHazir(o.id, o.kontrol.signal);
    if (!canli()) { belgeSil(o.id).catch(() => {}); return; }
    o.karakter = Number.isFinite(h.karakter) ? h.karakter : metin.length;
    o.ozet = (Array.isArray(h.ozet) ? h.ozet : []).filter((s) => typeof s === 'string' && s.trim()).slice(0, 3).map((s) => s.slice(0, 220));
    o.durum = 'hazir';
    o.oran = 1;
    try { localStorage.setItem(NOT_ANAHTAR, '1'); } catch { /* sorun değil */ }
  } catch (h) {
    if (!canli()) { if (o.id) belgeSil(o.id).catch(() => {}); return; }
    o.durum = 'hata';
    o.mesaj = h instanceof Uyari ? h.message : h?.kod === 'belge_cok_buyuk' ? 'Belge çok büyük; en fazla ~100 sayfa.' : h?.kod === 'belge_yok' ? 'Belge sunucuda bulunamadı. Yeniden ekle.' : h instanceof ApiHatasi ? h.message : 'Belge eklenemedi. Biraz sonra yeniden dene.';
    if (o.id) belgeSil(o.id).catch(() => {});
    o.id = null;
  }
  ciz();
}

function notGorulduMu() { try { return localStorage.getItem(NOT_ANAHTAR) === '1'; } catch { return false; } }

function birak(hizli = false) {
  const o = b;
  b = null;
  if (o) { o.iptal = true; o.kontrol.abort(); if (o.id) belgeSil(o.id, hizli).catch(() => {}); }
  ciz();
}

// ---------------------------------------------------------------- Dışa açılan

/** Sunucu belge yeteneğini bildirdiyse (`/v1/saglik` → `belge: true`) ataç düğmesi görünür. */
export function belgeDestegi(var_) {
  destek = var_ === true;
  const d = $('belge_dugme');
  if (d) d.hidden = !destek;
}
/** Çip hazırsa sohbet isteğine eklenecek kimlik; yükleniyorken, süresi dolunca ya da yokken null. */
export const belgeKimligi = () => (b?.durum === 'hazir' ? b.id : null);
export const belgeMesgul = () => !!b && ['okunuyor', 'gonderiliyor', 'hazirlaniyor'].includes(b.durum);
export function belgeSuresiDoldu() { if (b && b.id) { b.durum = 'doldu'; b.id = null; ciz(); } }
export function belgeUyar() {
  const e = $('belge')?.querySelector('.belge-durum');
  if (!e) return;
  e.textContent = 'Belge hazırlanıyor; bitince sorabilirsin.';
  e.classList.remove('salla'); void e.offsetWidth; e.classList.add('salla');
}
export const belgeBirak = () => birak();

// ---------------------------------------------------------------- Çip

const durumMetni = (o) => ({
  okunuyor: 'Okunuyor…',
  gonderiliyor: `Gönderiliyor ${o.ilerleme?.[0] || 1}/${o.ilerleme?.[1] || 1}`,
  hazirlaniyor: 'Hazırlanıyor…',
  doldu: 'Belgenin süresi doldu, yeniden ekle',
  hata: o.mesaj,
}[o.durum] || '');

function ciz() {
  const kok = $('belge');
  if (!kok) return;
  if (!b) { kok.hidden = true; kok.replaceChildren(); return; }
  const yeniydi = kok.hidden;
  const o = b;
  const hazir = o.durum === 'hazir';
  const meta = hazir ? (o.sayfa ? `${o.sayfa} sayfa` : `${o.karakter.toLocaleString('tr-TR')} karakter`) : '';
  const durum = durumMetni(o);
  const ozet = hazir && o.ozet.length ? o.ozet.slice(0, o.ozet.join(' ').length > 320 ? 2 : 3).join(' ') : '';
  kok.dataset.durum = o.durum;
  kok.replaceChildren(...[
    el('div', { class: 'belge-cip' },
      simge('belge'),
      el('span', { class: 'belge-ad', title: o.ad }, adKisalt(o.ad)),
      meta ? el('span', { class: 'belge-meta' }, meta) : null,
      el('button', { type: 'button', class: 'simge-dugme kucuk belge-kapat', 'aria-label': 'Belgeyi kaldır', title: 'Belgeyi kaldır', onclick: () => birak(),
        onmousedown: (e) => e.preventDefault() }, simge('kapat')),
      ['okunuyor', 'gonderiliyor', 'hazirlaniyor'].includes(o.durum) ? el('i', { class: 'belge-ilerleme', style: `--oran:${o.oran || 0.05}` }) : null),
    !hazir && durum ? el('p', { class: 'belge-durum', role: 'status', 'data-hata': o.durum === 'hata' ? '' : null },
      durum, o.durum === 'doldu' ? el('button', { type: 'button', class: 'belge-yeniden', onclick: () => $('belge_dosya').click() }, 'Dosya seç') : null) : null,
    o.uyari ? el('p', { class: 'belge-durum', role: 'status' }, o.uyari) : null,
    ozet ? el('p', { class: 'belge-ozet' }, ozet) : null,
    o.durum !== 'hata' && o.ilkNot ? el('p', { class: 'belge-not' }, 'Dosyan cihazında metne çevrilir; metin 2 saat sonra sunucudan silinir. Belgeli sorular daha çok hak kullanır.') : null,
  ].filter(Boolean));
  kok.hidden = false;
  if (yeniydi) { kok.classList.remove('gir'); void kok.offsetWidth; kok.classList.add('gir'); }
}

export function belgeBaslat() {
  const dugme = $('belge_dugme');
  const girdi = $('belge_dosya');
  if (!dugme || !girdi) return;
  dugme.addEventListener('click', () => girdi.click());
  girdi.addEventListener('change', () => {
    const d = girdi.files?.[0];
    girdi.value = ''; // aynı dosya yeniden seçilebilsin
    if (!d) return;
    birak(); // tek belge: eskisi silinir
    yukle(d);
  });
  // Sayfa yenilenince / kapanınca belge bırakılır (cevabı beklenmez); önbelleğe giren sayfada (persisted) bırakılmaz
  addEventListener('pagehide', (e) => { if (!e.persisted) birak(true); });
}
