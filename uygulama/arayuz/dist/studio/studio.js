import { farkHesapla } from './fark.js';
import { meydanKur } from './meydan.js?v=20261207g';
import { agacKur, yerlestir, bagYolu, uygunUstler, onizlemeKur, altAgac, OLCU, EN_DERIN } from './agac.js';

const API = '/v1/studio';
const KAAN = 'https://kaan.tiyatrotist.com.tr';
// Kaan sitesindeki uyarı satırı (dist/index.html #uyari) aynen
const UYARI = 'Kaan küçük bir yapay zekâ modelidir; verdiği bilgiler yanlış olabilir. Önemli konularda başka kaynaklarla doğrulayın.';
const $ = (id) => document.getElementById(id);
const ana = $('st_ana');

function el(etiket, ozn = {}, ...cocuk) {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(ozn)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'text') e.textContent = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const c of cocuk.flat()) if (c != null) e.append(c);
  return e;
}
const bosalt = (n) => n.replaceChildren();
/* 16px ince çizgili satır içi SVG simgeler (DOM ile kurulur) */
const SIMGE = {
  nokta3: 'M3 8h.5M7.75 8h.5M12.5 8h.5', geri: 'M10 3 5 8l5 5', sag: 'm6 4 4 4-4 4', asagi: 'm4 6 4 4 4-4',
  dosya: 'M4 1.75h5l3 3v9.5H4zM9 1.75v3h3', klasor: 'M2 4h4l1.5 1.5H14v7H2z', yeni: 'M4 1.75h5l3 3v9.5H4zM8 7v4M6 9h4',
  yukle: 'M8 11V3M5 6l3-3 3 3M3 13h10', indir: 'M8 3v8M5 8l3 3 3-3M3 13h10', cikis: 'M6 3H3.5v10H6M10 5l3 3-3 3M13 8H6',
  gonder: 'M8 13V3M3.5 7.5 8 3l4.5 4.5', dur: 'M4.5 4.5h7v7h-7z', kapat: 'M4 4l8 8M12 4l-8 8', not: 'M3.5 2.5h9v11h-9zM6 6h4M6 9h4',
  menu: 'M2.5 4h11M2.5 8h11M2.5 12h11', arti: 'M8 3v10M3 8h10', sohbet: 'M2.5 13.5l.8-3.2 7.6-7.6a1.5 1.5 0 0 1 2.1 2.1l-7.6 7.6zM9.8 3.8l2.1 2.1',
  onay: 'm3 8.5 3.5 3.5 6.5-7.5', kilit: 'M4.5 7.5h7v6h-7zM6 7.5V5.5a2 2 0 0 1 4 0v2', ust: 'M8 13V3M5 6l3-3 3 3',
  gorev: 'M2.5 4.5l1.5 1.5 2.5-2.5M8.5 5h5M2.5 10.5l1.5 1.5 2.5-2.5M8.5 11h5', tuval: 'M2.5 3h11v10h-11zM8.5 3v10',
  akis: 'M5.5 1.75h5v3.5h-5zM1.75 10.75h5v3.5h-5zM9.25 10.75h5v3.5h-5zM8 5.25v2.75M4.25 10.75V8h7.5v2.75', eksi: 'M3 8h10',
  sigdir: 'M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10', oynat: 'M5.5 3.5v9l7.5-4.5z', duzenle: 'M2.5 13.5l.8-3.2 7.6-7.6a1.5 1.5 0 0 1 2.1 2.1l-7.6 7.6z',
  klasorAc: 'M2 4h4l1.5 1.5H14v7H2zM2 8h12', ok: 'M3 8h10M9 4l4 4-4 4',
  meydan: 'M2.5 2.5h11v11h-11zM8 2.5v5.5h5.5M2.5 8H8v5.5',
  goz: 'M1.5 8S4 3.5 8 3.5 14.5 8 14.5 8 12 12.5 8 12.5 1.5 8 1.5 8zM8 6.2a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6z',
};
function ic(ad) {
  const NS = 'http://www.w3.org/2000/svg';
  const v = document.createElementNS(NS, 'svg'); v.setAttribute('viewBox', '0 0 16 16'); v.setAttribute('class', 'st-ic'); v.setAttribute('aria-hidden', 'true');
  const y = document.createElementNS(NS, 'path'); y.setAttribute('d', SIMGE[ad]); v.append(y); return v;
}
const simgeDugme = (ad, etiket, ozn = {}) => el('button', { type: 'button', class: 'st-dugme st-yalin st-simge ' + (ozn.class || ''), 'aria-label': etiket, title: etiket, ...ozn, class: 'st-dugme st-yalin st-simge ' + (ozn.class || '') }, ic(ad));

/* ---------- API ---------- */
class ApiHata extends Error { constructor(durum, govde) { super(durum); this.durum = durum; this.govde = govde || {}; const h = this.govde.hata; if (!this.govde.neden && h) this.govde.neden = h.neden || h.kod; } }
async function api(yol, { metod = 'GET', govde, form } = {}) {
  const ayar = { method: metod, credentials: 'same-origin', headers: {} };
  if (govde !== undefined) { ayar.headers['Content-Type'] = 'application/json'; ayar.body = JSON.stringify(govde); }
  if (form) ayar.body = form;
  const y = await fetch(API + yol, ayar);
  let g = null;
  const tur = y.headers.get('content-type') || '';
  if (tur.includes('json')) { try { g = await y.json(); } catch { g = null; } }
  if (!y.ok) {
    if (y.status === 401 && yol !== '/gir') girisGerek();
    throw new ApiHata(y.status, g);
  }
  return g;
}
const projeYolu = (p, alt = '') => `/projeler/${encodeURIComponent(p)}${alt}`;
const sorgu = (yol) => '?yol=' + encodeURIComponent(yol);

const NEDENLER = {
  sinir: 'Dosya ya da proje sınırına ulaştın. Bir şeyleri silip yeniden dene.',
  buyuk: "Dosya Kaan'ın bir seferde okuyabileceğinden uzun. Değiştirmek istediğin kısmı seçip yeniden dene.",
  kesildi: "Kaan'ın cevabı yarıda kaldı. Daha küçük bir kısım seçip yeniden dene.",
  bos: 'Kaan bir değişiklik önermedi. İsteğini biraz daha açık yazmayı dene.',
  kota_doldu: 'Bugünkü hakkın doldu; gece yarısı yenilenir.',
  surum_cakisma: 'Bu dosya başka yerde değişti.',
  yol_var: 'Bu adla bir dosya zaten var.',
  premium: 'Bu özellik Premium ile açılır.',
  bos_proje: 'Projende henüz dosya yok. Bir dosya ekleyip yeniden sor.',
  gorev_sinir: 'En fazla 200 görev tutabilirsin. Bitenleri silip yeniden dene.',
  derinlik: 'Görevler en çok 3 düzey olabilir.', dongu: 'Bir görev kendi altına taşınamaz.', gecersiz_ust: 'Üst görev bulunamadı.', gecersiz_hedef: 'Hedef en çok 500 karakter olabilir.',
  mesgul: 'Bu projede başka bir adım çalışıyor. Bitmesini bekle.', izin_beklemiyor: 'Bu adım artık izin beklemiyor.', hedef_yok: 'Önce bir hedef yaz.', kesildi: "Kaan'ın cevabı yarıda kaldı. Adımı yeniden dene.",
  hak: 'Bugünkü hakkın doldu; gece yarısı yenilenir.', hak_doldu: 'Bugünkü hakkın doldu; gece yarısı yenilenir.', kota: 'Bugünkü hakkın doldu; gece yarısı yenilenir.',
};
function hataMetni(e) {
  if (!(e instanceof ApiHata)) return 'Bağlantı kurulamadı. İnternetini kontrol edip yeniden dene.';
  const g = e.govde || {};
  const neden = g.neden;
  if (neden && NEDENLER[neden]) return NEDENLER[neden];
  if (e.durum === 413) return 'Dosya çok büyük. Bir dosya en fazla 256 KB, toplam 10 MB olabilir.';
  if (e.durum === 415) return 'Yalnız metin ve kod dosyaları yüklenebilir.';
  if (e.durum === 409) return 'Bu dosya başka yerde değişti.';
  if (e.durum === 429) return NEDENLER.hak;
  if (e.durum === 401) return 'Oturumun bitti. Kaan üzerinden yeniden gir.';
  if (neden && NEDENLER[neden]) return NEDENLER[neden];
  if (g.hata && g.hata.mesaj) return g.hata.mesaj;
  return 'Bir şey ters gitti. Biraz sonra yeniden dene.';
}

/* ---------- küçük yardımcılar ---------- */
let toastZaman;
function toast(m, ms = 3200) {
  const t = $('st_toast'); t.textContent = m; t.classList.add('st-goster');
  clearTimeout(toastZaman); toastZaman = setTimeout(() => t.classList.remove('st-goster'), ms);
}
/* hareket: süre ve eğriler tokenlar.css'ten okunur; azaltılmışta yalnız solma */
const azaltilmis = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const belirtec = (ad) => getComputedStyle(document.documentElement).getPropertyValue(ad).trim();
const sureMs = (ad, yedek) => { const v = belirtec(ad); return v.endsWith('ms') ? parseFloat(v) : v.endsWith('s') ? parseFloat(v) * 1000 : yedek; };
/** Tetikleyici öğeden büyüme: pencerenin transform-origin'i tetikleyicinin merkezi olur. */
function koken(d, tetik) {
  if (!tetik || !tetik.getBoundingClientRect || !matchMedia('(min-width: 640px)').matches) return;
  const r = tetik.getBoundingClientRect(), b = d.getBoundingClientRect();
  if (r.width) d.style.transformOrigin = `${r.left + r.width / 2 - b.left}px ${r.top + r.height / 2 - b.top}px`;
}
function boyutYaz(b) { return b < 1024 ? b + ' B' : b < 1048576 ? (b / 1024).toFixed(1).replace('.0', '') + ' KB' : (b / 1048576).toFixed(1) + ' MB'; }
function tarihYaz(t, kisa) {
  if (t == null) return '';
  const d = new Date(typeof t === 'number' ? (t < 1e12 ? t * 1000 : t) : t);
  return isNaN(d) ? '' : d.toLocaleString('tr-TR', kisa ? { day: 'numeric', month: 'short', year: 'numeric' } : { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

/** Ortak pencere. govde: düğüm listesi; dugmeler: [{ad, birincil, tehlike, tikla}] ; tikla true döndürmezse kapanır. */
function pencere(baslik, govde, dugmeler = []) {
  const tetik = document.activeElement;
  return new Promise((coz) => {
    const d = el('dialog', { class: 'st-dialog', 'aria-label': baslik });
    let bitti = false;
    const kapat = (s) => {
      if (bitti) return; bitti = true; coz(s);
      const son = () => { if (d.open) d.close(); d.remove(); };
      if (azaltilmis()) return son();
      d.classList.add('st-cikis'); setTimeout(son, 170);
    };
    const alt = el('div', { class: 'st-alt' }, dugmeler.map((b) =>
      el('button', { type: 'button', class: 'st-dugme' + (b.birincil ? ' st-ana-dugme' : '') + (b.tehlike ? ' st-tehlike' : ''), text: b.ad,
        onclick: () => kapat(b.deger === undefined ? b.ad : b.deger) })));
    d.append(el('h2', { text: baslik }), ...govde, alt);
    d.addEventListener('cancel', (o) => { o.preventDefault(); kapat(null); });
    d.addEventListener('click', (o) => { if (o.target === d) kapat(null); });
    document.body.append(d); d.showModal(); koken(d, tetik);
    const ilk = d.querySelector('input'); if (ilk) { ilk.focus(); ilk.select(); }
    d.st_kapat = kapat;
  });
}
const onay = (baslik, metin, ad = 'Sil') => pencere(baslik, [el('p', { text: metin })], [{ ad: 'Vazgeç', deger: false }, { ad, deger: true, birincil: true, tehlike: true }]);
async function sor(baslik, deger = '', not = '') {
  const i = el('input', { type: 'text', value: deger, 'aria-label': baslik, autocomplete: 'off', spellcheck: 'false' });
  const f = await new Promise((coz) => { // Enter gönderir
    pencere(baslik, [not ? el('p', { text: not }) : null, i], [{ ad: 'Vazgeç', deger: null }, { ad: 'Tamam', deger: 'tamam', birincil: true }]).then(coz);
    i.addEventListener('keydown', (o) => { if (o.key === 'Enter') { o.preventDefault(); i.closest('dialog').querySelector('.st-ana-dugme').click(); } });
  });
  return f === 'tamam' ? i.value.trim() : null;
}
function menu(baslik, ogeler) {
  return pencere(baslik, [el('div', { class: 'st-menu-liste' }, ogeler.map((o) => el('button', { type: 'button', class: 'st-dugme' + (o.tehlike ? ' st-tehlike' : ''), text: o.ad,
    onclick: (ev) => { const d = ev.target.closest('dialog'); d.st_kapat(o.ad); } })))], [{ ad: 'Kapat', deger: null }]);
}

/* ---------- durum ---------- */
let kullanici = null;
let P = null;            // açık proje: {id, ad, dosyalar, mesajlar, gorevler, gorevYuklu, yol, surum, kayitli, kapali, secim, uretim, tuval, baglam}
let projeListe = [];
let bekleyen = null;     // açılıştan projeye geçerken: {mesaj?, dosya?}
let secim = { model: 'otomatik', efor: null };   // yazı kutusundaki model çipi: açılışta kendi seçimi, projede projenin kaydı
let katalog = null;      // GET /modeller
let projeYuklu = false, rayGiris = false;
let yukleSayaci = 0;
const ed = {};
const dar = () => matchMedia('(max-width: 1099.98px)').matches;   // ray çekmece, sohbet panel
const telefon = () => matchMedia('(max-width: 639.98px)').matches;
const idEs = (a, b) => String(a) === String(b);
const dirty = () => P && P.yol != null && ed.ta && ed.ta.value !== P.kayitli;
/** Açık sekmelerin herhangi birinde kaydedilmemiş değişiklik var mı. */
const kirli = () => !!(P && (dirty() || [...(P.buf || [])].some(([y, b]) => y !== P.yol && b.icerik !== b.kayitli)));
addEventListener('beforeunload', (o) => { if (kirli()) { o.preventDefault(); o.returnValue = ''; } });

/* ---------- oturum ---------- */
async function cikis() { try { await api('/cikis', { metod: 'POST' }); } catch { /* yoksay */ } girisGerek(); }
function girisGerek() {
  kullanici = null; P = null; ed.kabuk = null; document.body.classList.remove('st-calisma');
  bosalt(ana);
  ana.append(el('div', { class: 'st-orta' },
    el('h1', { class: 'st-baslik', text: 'Studio\'ya Kaan\'dan gir' }),
    el('p', { class: 'st-metin', text: 'Hesabın Kaan\'da. Oradaki Studio bağlantısıyla buraya gelirsin, yeniden giriş yapman gerekmez.' }),
    el('a', { class: 'st-dugme st-ana-dugme', href: KAAN, text: 'Kaan\'a git' })));
}
async function ac() {
  const k = new URLSearchParams(location.search).get('kod');
  try {
    if (k) {
      kullanici = await api('/gir', { metod: 'POST', govde: { kod: k } });
      history.replaceState(null, '', location.pathname + location.hash);
      try { kullanici = { ...kullanici, ...(await api('/ben')) }; } catch { /* kullanım bilgisi şart değil */ }
    } else kullanici = await api('/ben');
  } catch (e) {
    if (k) history.replaceState(null, '', location.pathname + location.hash);
    if (e instanceof ApiHata && e.durum !== 401 && !k) { bosalt(ana); ana.append(el('div', { class: 'st-orta' }, el('p', { class: 'st-hata', text: hataMetni(e) }))); return; }
    return girisGerek();
  }
  kabukKur(); sahneDinle();
  api('/modeller').then((k) => { katalog = k; }).catch(() => {});
  await projeleriYukle(); yonlendir();
}
addEventListener('hashchange', () => { if (kullanici && ed.kabuk) yonlendir(); });
function yonlendir() {
  const m = location.hash.match(/^#p\/(.+)$/), meydan = location.hash === '#meydan';
  document.body.classList.toggle('st-meydan-ac', meydan);   // telefonda yalnız Meydan açılır (Studio'nun küçük ekran uyarısı atlanır)
  if (ed.meydanOge) ed.meydanOge.setAttribute('aria-pressed', String(meydan));
  if (m) projeAc(decodeURIComponent(m[1])); else if (meydan) meydanAc(); else anaEkran();
}
async function projeleriYukle() {
  try { projeListe = await api('/projeler'); } catch { /* ray boş kalır */ }
  if (!projeYuklu) rayGiris = true;
  projeYuklu = true; rayYaz();
}

/* ---------- kabuk: ray | sohbet | tuval ---------- */
function rayOge(simge, ad, tikla) { return el('button', { type: 'button', class: 'st-ray-oge', onclick: tikla }, ic(simge), el('span', { class: 'st-ad', text: ad })); }
function kabukKur() {
  bosalt(ana); document.body.classList.add('st-calisma');
  // ray: yalnız Yeni sohbet + son projeler (§17)
  ed.girdi = el('input', { type: 'file', multiple: true, hidden: true, accept: DOSYA_TURLERI, onchange: yukle });
  ed.projeKutu = el('nav', { class: 'st-ray-liste', 'aria-label': 'Son projeler' });
  ed.ray = el('aside', { class: 'st-ray', 'aria-label': 'Gezinti' },
    el('div', { class: 'st-ray-ust' }, simgeDugme('menu', 'Paneli daralt', { onclick: () => rayAyarla(false) }), el('a', { class: 'st-marka', href: '#' }, 'Alfabe', el('span', { text: 'Studio' }))),
    el('button', { type: 'button', class: 'st-yeni-sohbet', onclick: yeniSohbet }, ic('sohbet'), 'Yeni sohbet'),
    ed.meydanOge = rayOge('meydan', 'Meydan', meydanGit),
    el('p', { class: 'st-ray-baslik', text: 'Son projeler' }), ed.projeKutu,
    el('div', { class: 'st-ray-son' }, rayOge('cikis', 'Çıkış', cikis)));
  ed.perde = el('div', { class: 'st-ray-perde', onclick: () => rayAyarla(false) });
  // sağ: sohbet
  ed.menuDugme = simgeDugme('menu', 'Paneli aç', { class: 'st-menu-dugme', onclick: () => rayAyarla(true) });
  ed.baslik = el('h1', { class: 'st-orta-baslik' });
  ed.icerik = el('div', { class: 'st-icerik' });
  ed.orta = el('section', { class: 'st-orta-alan', 'aria-label': 'Sohbet' }, el('header', { class: 'st-orta-ust' }, ed.menuDugme, ed.baslik), ed.icerik);
  ed.sohbetPerde = el('div', { class: 'st-sohbet-perde', onclick: () => sohbetAyarla(false) });
  // orta: sekmeli proje penceresi
  ed.sekmeler = el('div', { class: 'st-sekmeler', role: 'tablist', 'aria-label': 'Proje sekmeleri', onkeydown: sekmeTus });
  ed.sohbetDugme = el('button', { type: 'button', class: 'st-dugme st-tonal st-sohbet-ac', 'aria-expanded': 'false', onclick: () => sohbetAyarla(ed.kabuk.dataset.sohbet !== 'acik') }, ic('sohbet'), 'Sohbet');
  ed.projeMenu = simgeDugme('menu', 'Paneli aç', { class: 'st-menu-dugme st-proje-menu', onclick: () => rayAyarla(true) });
  ed.segment = el('nav', { class: 'st-segment', 'aria-label': 'Bölümler' },
    simgeDugme('menu', 'Paneli aç', { class: 'st-segment-menu', onclick: () => rayAyarla(true) }),
    ...[['akis', 'Akış'], ['gorev', 'Görevler'], ['dosya', 'Dosyalar'], ['sohbet', 'Sohbet']].map(([k, ad]) => el('button', { type: 'button', class: 'st-seg-sekme', 'data-k': k, text: ad,
      onclick: () => (k === 'sohbet' ? sohbetAyarla(true) : (sohbetAyarla(false), sekmeSec(k))) })));
  // akış paneli
  ed.akisCubuk = el('div', { class: 'st-onizleme-cubuk', hidden: true, role: 'region', 'aria-label': 'Kaan\'ın akış önerisi' });
  ed.akisSahne = el('div', { class: 'st-akis-sahne', role: 'tree', 'aria-label': 'İş akışı', onkeydown: akisTus });
  ed.akisIc = el('div', { class: 'st-akis-yuzey' }, ed.akisSahne);
  ed.akisKaydir = el('div', { class: 'st-akis-kaydir' }, ed.akisIc);
  ed.akisGovde = el('div', { class: 'st-akis-govde' }, ed.akisKaydir);
  ed.zoomYuz = el('span', { class: 'st-zoom-yuz', 'aria-live': 'polite' });
  ed.akisKap = el('div', { class: 'st-sekme-panel st-akis', role: 'tabpanel', 'aria-label': 'İş akışı' }, ed.akisCubuk, ed.akisGovde,
    el('div', { class: 'st-zoom', role: 'group', 'aria-label': 'Yakınlaştırma' }, simgeDugme('eksi', 'Uzaklaştır', { onclick: () => zoomYap(-0.1) }), ed.zoomYuz,
      simgeDugme('arti', 'Yakınlaştır', { onclick: () => zoomYap(0.1) }), simgeDugme('sigdir', 'Sığdır', { onclick: zoomSigdir })));
  ed.akisKaydir.addEventListener('wheel', (o) => { if (o.ctrlKey || o.metaKey) { o.preventDefault(); zoomYap(o.deltaY < 0 ? 0.1 : -0.1); } }, { passive: false });
  // görevler paneli (pano)
  ed.pano = el('div', { class: 'st-pano' }); ed.panoSayi = el('span', { class: 'st-not' });
  ed.panoKap = el('div', { class: 'st-sekme-panel st-pano-kap', role: 'tabpanel', 'aria-label': 'Görevler' }, el('div', { class: 'st-panel-ust' }, el('h2', { text: 'Görevler' }), ed.panoSayi), ed.pano);
  // dosyalar paneli
  ed.zip = el('a', { class: 'st-dugme st-tonal', download: '' }, ic('indir'), 'Zip indir');
  ed.siteDugme = el('button', { type: 'button', class: 'st-dugme st-ana-dugme', hidden: true, onclick: siteyiOnizle }, ic('goz'), 'Siteyi önizle');
  ed.dosyaGrid = el('div', { class: 'st-dkartlar' });
  ed.kirinti = el('nav', { class: 'st-kirinti', 'aria-label': 'Klasör yolu', hidden: true });
  ed.dosyaSayi = el('span', { class: 'st-not' });
  ed.dosyaKap = el('div', { class: 'st-sekme-panel st-dosyalar', role: 'tabpanel', 'aria-label': 'Dosyalar' },
    el('div', { class: 'st-panel-ust' }, el('h2', { text: 'Dosyalar' }), ed.dosyaSayi, el('span', { class: 'st-bosluk' }), ed.siteDugme,
      el('button', { type: 'button', class: 'st-dugme st-tonal', onclick: yeniKlasor }, ic('klasorAc'), 'Yeni klasör'),
      el('button', { type: 'button', class: 'st-dugme st-tonal', onclick: () => yeniDosya() }, ic('yeni'), 'Yeni dosya'),
      el('button', { type: 'button', class: 'st-dugme st-tonal', onclick: () => ed.girdi.click() }, ic('yukle'), 'Yükle'), ed.zip, ed.girdi), ed.kirinti, ed.dosyaGrid);
  // dosya sekmesi: düzenleyici + fark + sürümler
  ed.ad = el('h2', { text: 'Dosya' });
  ed.isaret = el('span', { class: 'st-kayit', hidden: true, role: 'img', 'aria-label': 'Kaydedilmemiş değişiklik' });
  ed.kaydet = el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Kaydet', disabled: true, onclick: () => kaydet() });
  ed.gOnizleme = el('button', { type: 'button', 'aria-pressed': 'true', text: 'Önizleme', onclick: () => gorunumSec('onizleme') });
  ed.gKod = el('button', { type: 'button', 'aria-pressed': 'false', text: 'Kod', onclick: () => gorunumSec('kod') });
  ed.gorunumKap = el('div', { class: 'st-secici st-gorunum', role: 'group', 'aria-label': 'Görünüm', hidden: true }, ed.gOnizleme, ed.gKod);
  ed.onizlemeAlan = el('div', { class: 'st-onizleme-alan', hidden: true });
  ed.dmenu = simgeDugme('nokta3', 'Dosya işlemleri', { hidden: true, onclick: () => dosyaMenu(P.yol) });
  ed.no = el('pre', { class: 'st-no', 'aria-hidden': 'true', text: '1' });
  ed.ta = el('textarea', { class: 'st-ta', wrap: 'off', spellcheck: 'false', autocapitalize: 'off', autocomplete: 'off', 'aria-label': 'Dosya içeriği', disabled: true });
  ed.cakisma = el('div', { class: 'st-uyari-cakisma', hidden: true });
  ed.farkAlan = el('div', { class: 'st-fark-alan', hidden: true });
  ed.duzen = el('div', { class: 'st-duzen', hidden: true }, ed.no, ed.ta);
  ed.yer = el('p', { class: 'st-yer', text: 'Bir dosya aç ya da Kaan\'dan bir kod bloğunu dosya olarak kaydetmesini iste.' });
  ed.duzenKap = el('div', { class: 'st-tuval-govde' }, ed.cakisma, ed.farkAlan, ed.yer, ed.duzen, ed.onizlemeAlan);
  ed.dosyaPen = el('div', { class: 'st-sekme-panel st-dosya-pen', role: 'tabpanel', 'aria-label': 'Dosya' },
    el('div', { class: 'st-tuval-ust' }, ed.ad, ed.isaret, ed.gorunumKap, ed.kaydet, ed.dmenu), ed.duzenKap);
  ed.ayrinti = el('aside', { class: 'st-ayrinti', hidden: true, 'aria-label': 'Görev ayrıntısı' });
  ed.ayrintiPerde = el('div', { class: 'st-ayrinti-perde', hidden: true, onclick: () => ayrintiKapat() });
  setTimeout(ayrintiSurukle, 0);
  ed.sekmeGovde = el('div', { class: 'st-sekme-govde' }, ed.akisKap, ed.panoKap, ed.dosyaKap, ed.dosyaPen, ed.ayrintiPerde, ed.ayrinti);
  ed.proje = el('section', { class: 'st-proje', 'aria-label': 'Proje' },
    el('header', { class: 'st-proje-ust' }, ed.projeMenu, ed.sekmeler, ed.sohbetDugme), ed.sekmeGovde);
  ed.ta.addEventListener('input', () => { satirlar(); isaretle(); secimYaz(); });
  ed.ta.addEventListener('scroll', () => { ed.no.scrollTop = ed.ta.scrollTop; });
  for (const o of ['select', 'keyup', 'mouseup', 'blur']) ed.ta.addEventListener(o, secimYaz);
  ed.ta.addEventListener('keydown', tusla);
  ed.kabuk = el('div', { class: 'st-kabuk', 'data-ray': dar() ? 'kapali' : 'acik', 'data-proje': 'yok', 'data-sohbet': 'kapali', 'data-sekme': 'akis' }, ed.ray, ed.perde, ed.segment, ed.proje, ed.orta, ed.sohbetPerde);
  ana.append(ed.kabuk);
  matchMedia('(max-width: 1099.98px)').addEventListener('change', (o) => { if (ed.kabuk) ed.kabuk.dataset.ray = o.matches ? 'kapali' : 'acik'; });
  addEventListener('keydown', (o) => {
    if (o.key !== 'Escape' || document.querySelector('dialog[open]')) return;
    if (ed.ayrinti && !ed.ayrinti.hidden) ayrintiKapat(); else if (dar() && ed.kabuk.dataset.sohbet === 'acik') sohbetAyarla(false);
  });
}
const DOSYA_TURLERI = '.zip,text/*,.md,.py,.js,.ts,.json,.html,.css,.sh,.txt,.yaml,.yml,.toml,.csv,.xml';
function rayAyarla(acik) { if (ed.kabuk) { ed.kabuk.dataset.yon = acik ? 'ac' : 'kapat'; ed.kabuk.dataset.ray = acik ? 'acik' : 'kapali'; } }
/** Dar ekranda sohbet: 640–1100 px sağdan açılan panel, telefonda tam ekran. ≥ 1100 px hep açık. */
function sohbetAyarla(acik) {
  if (!ed.kabuk) return;
  ed.kabuk.dataset.sohbet = acik ? 'acik' : 'kapali'; ed.sohbetDugme.setAttribute('aria-expanded', String(acik));
  if (acik && ed.k && !matchMedia('(pointer: coarse)').matches) setTimeout(() => ed.k.ta.focus({ preventScroll: true }), 320);
  segmentYaz();
}
async function yeniSohbet() {
  if (P && !(await ayrilmaOnay())) return;
  if (dar()) rayAyarla(false);
  if (location.hash && location.hash !== '#') location.hash = ''; else if (P) anaEkran();
}
async function meydanGit() {
  if (P && !(await ayrilmaOnay())) return;
  if (dar()) rayAyarla(false);
  location.hash = '#meydan';
}
function meydanAc() {
  yukleSayaci++;
  if (P && P.uretim) P.uretim.abort();
  if (P && P.kosu) kosuDurdur(true);
  P = null; tuvalSifirla(true); rayYaz();
  ed.baslik.textContent = 'Meydan';
  bosalt(ed.icerik);
  meydanKur(ed.icerik, { el, api, toast, ic, hataMetni, ApiHata, bosalt, onay, azaltilmis });
}
async function projeGit(p) {
  if (P && !idEs(P.id, p.id) && !(await ayrilmaOnay())) return;
  if (dar()) rayAyarla(false);
  if (P && idEs(P.id, p.id)) return;
  location.hash = '#p/' + encodeURIComponent(p.id);
}
function rayYaz() {
  if (!ed.projeKutu) return;
  bosalt(ed.projeKutu);
  if (!projeYuklu) { for (let i = 0; i < 4; i++) ed.projeKutu.append(el('div', { class: 'st-iskelet st-iskelet-satir', 'aria-hidden': 'true' })); return; }
  const giris = rayGiris; rayGiris = false;
  projeListe.slice(0, 20).forEach((p, i) => ed.projeKutu.append(el('div', { class: 'st-ray-proje' + (P && idEs(P.id, p.id) ? ' st-sec' : '') + (giris && i < 8 ? ' st-liste-giris' : ''), style: giris && i < 8 ? `--i:${i}` : null },
    el('button', { type: 'button', class: 'st-ray-oge', title: p.ad, 'aria-current': P && idEs(P.id, p.id) ? 'true' : null, onclick: () => projeGit(p) }, el('span', { class: 'st-ad', text: p.ad })),
    simgeDugme('nokta3', p.ad + ' için işlemler', { onclick: () => projeMenu(p) }))));
  if (!projeListe.length) ed.projeKutu.append(el('p', { class: 'st-not', text: 'Henüz projen yok. İlk mesajınla bir tane açılır.' }));
}
function premiumAcikla() {
  return pencere('Premium gerekiyor', [el('p', { text: 'Ücretsiz hesapta 1 proje tutabilirsin. Daha fazla proje için Kaan Premium gerekir.' })],
    [{ ad: 'Kapat', deger: null }, { ad: 'Kaan\'da gör', deger: 'git', birincil: true }]).then((s) => { if (s === 'git') location.href = KAAN; });
}
async function projeMenu(p) {
  const s = await menu(p.ad, [{ ad: 'Yeniden adlandır' }, { ad: 'İzinler' }, { ad: 'Sil', tehlike: true }]);
  try {
    if (s === 'İzinler') return await izinlerPenceresi(p);
    if (s === 'Yeniden adlandır') {
      const ad = await sor('Yeni ad', p.ad);
      if (ad) { await api(projeYolu(p.id), { metod: 'PATCH', govde: { ad } }); if (P && idEs(P.id, p.id)) { P.ad = ad; ed.baslik.textContent = ad; } await projeleriYukle(); }
    } else if (s === 'Sil' && await onay('Projeyi sil', `"${p.ad}" ve içindeki bütün dosyalar ile sohbet silinir. Bu geri alınamaz.`)) {
      await api(projeYolu(p.id), { metod: 'DELETE' });
      if (P && idEs(P.id, p.id)) location.hash = '';
      await projeleriYukle();
    }
  } catch (e) { toast(hataMetni(e)); }
}
/* telefonda ray: soldan kenardan kaydırarak açılır, sola kaydırarak ya da perdeye dokunarak kapanır; parmağı izler, bırakınca yaylı tamamlar */
{
  let s = null;
  addEventListener('touchstart', (o) => {
    s = null; if (!ed.kabuk || !dar() || document.querySelector('dialog[open]')) return;
    const t = o.touches[0], acik = ed.kabuk.dataset.ray === 'acik';
    if (acik || t.clientX < 24) s = { x: t.clientX, y: t.clientY, z: Date.now(), acik, on: false, p: 0 };
  }, { passive: true });
  addEventListener('touchmove', (o) => {
    if (!s) return;
    const t = o.touches[0], dx = t.clientX - s.x, dy = t.clientY - s.y;
    if (!s.on) {
      if (Math.abs(dy) > Math.abs(dx) && Math.abs(dy) > 8) { s = null; return; }
      if (Math.abs(dx) < 8) return;
      s.on = true; ed.ray.classList.add('st-suruk'); ed.perde.classList.add('st-suruk');
    }
    const w = ed.ray.offsetWidth; s.p = Math.min(w, Math.max(0, (s.acik ? w : 0) + dx));
    ed.ray.style.transform = `translateX(${s.p - w}px)`; ed.perde.style.opacity = String(s.p / w);
  }, { passive: true });
  const bitir = () => {
    if (!s || !s.on) { s = null; return; }
    const w = ed.ray.offsetWidth, hiz = (s.p - (s.acik ? w : 0)) / Math.max(1, Date.now() - s.z), ac = hiz > 0.4 ? true : hiz < -0.4 ? false : s.p > w / 2;
    ed.ray.classList.remove('st-suruk'); ed.perde.classList.remove('st-suruk');
    ed.ray.style.transform = ''; ed.perde.style.opacity = ''; rayAyarla(ac); s = null;
  };
  addEventListener('touchend', bitir); addEventListener('touchcancel', bitir);
  if (window.visualViewport) visualViewport.addEventListener('resize', () => document.body.classList.toggle('st-klavye', visualViewport.height < innerHeight * 0.75));
}

/* ---------- yazı kutusu ---------- */
function kutuKur(ilk) {
  const k = { dosyalar: [] };
  k.ta = el('textarea', { rows: '1', maxlength: '500', 'aria-label': 'Mesajın', placeholder: ilk ? 'Kaan\'a bir şey yaz ya da bir iş ver' : 'Kaan\'a sor' });
  k.baglamMetin = el('span', { class: 'st-ad' });
  k.baglam = el('div', { class: 'st-baglam', hidden: true }, ic('dosya'), k.baglamMetin,
    el('button', { type: 'button', class: 'st-baglam-kapat', 'aria-label': 'Dosya bağlamından çık', title: 'Dosya bağlamından çık', onclick: () => { P.baglam = false; baglamGuncelle(); k.ta.focus(); } }, ic('kapat')));
  k.ekler = el('div', { class: 'st-ekler', hidden: true });
  k.ilk = ilk;
  k.girdi = el('input', { type: 'file', multiple: true, hidden: true, accept: DOSYA_TURLERI, onchange: () => { if (ilk) { ekle(k, [...k.girdi.files]); k.girdi.value = ''; } else yukle({ target: k.girdi }); } });
  k.modelCip = el('button', { type: 'button', class: 'st-cip', 'aria-haspopup': 'dialog', onclick: () => modelPaneli(k.modelCip) });
  k.gonder = el('button', { type: 'button', class: 'st-gonder', 'aria-label': 'Gönder', title: 'Gönder', disabled: true, onclick: () => ilk ? ilkGonder(k) : sohbetGonder(k.ta.value) }, ic('gonder'));
  k.durdur = el('button', { type: 'button', class: 'st-gonder st-dur', 'aria-label': 'Durdur', title: 'Durdur', hidden: true, onclick: () => P && P.uretim && P.uretim.abort() }, ic('dur'));
  k.planDugme = ilk ? null : el('button', { type: 'button', class: 'st-cip st-akis-cip', onclick: () => planlaBaslat(k.ta.value.trim() || P.hedef, 'sohbet') }, ic('duzenle'), 'Planla');
  k.kosuDugme = ilk ? null : el('button', { type: 'button', class: 'st-cip st-akis-cip', onclick: () => (P.kosu ? kosuDurdur() : akisCalistir()) }, ic('oynat'), 'Akışı çalıştır');
  k.kok = el('div', { class: 'st-yazi' }, k.planDugme ? el('div', { class: 'st-yazi-ust' }, k.planDugme, k.kosuDugme) : null,
    el('div', { class: 'st-kutu' }, k.baglam, k.ekler, k.ta,
      el('div', { class: 'st-kutu-alt' }, simgeDugme('arti', 'Dosya yükle', { onclick: () => k.girdi.click() }), k.modelCip, el('span', { class: 'st-bosluk' }), k.gonder, k.durdur, k.girdi)),
    el('p', { class: 'st-uyari', text: UYARI }));
  modelYaz(k);
  k.ta.addEventListener('input', () => { k.ta.style.height = 'auto'; k.ta.style.height = Math.min(k.ta.scrollHeight, innerHeight * 0.4) + 'px'; gonderDurum(k); });
  k.ta.addEventListener('keydown', (o) => {
    if (o.key === 'Enter' && !o.shiftKey && !o.isComposing && !telefon()) { o.preventDefault(); if (!k.gonder.disabled && !k.gonder.hidden) k.gonder.click(); }
  });
  return k;
}
function modelYaz(k) {
  bosalt(k.modelCip); const ad = modelAdi(secim.model);
  k.modelCip.append(ad, ic('asagi')); k.modelCip.setAttribute('aria-label', `Model: ${ad}. Değiştirmek için aç`);
}
/** Açılış ekranında yazı kutusuna ek (bırakılan ya da seçilen dosya) ekler. */
function ekle(k, dosyalar) {
  for (const f of dosyalar) if (!k.dosyalar.some((x) => x.name === f.name && x.size === f.size)) k.dosyalar.push(f);
  ekYaz(k); gonderDurum(k);
}
function gonderDurum(k) { k.gonder.disabled = !(k.ta.value.trim() || k.dosyalar.length); }
function ekYaz(k) {
  bosalt(k.ekler); k.ekler.hidden = !k.dosyalar.length;
  k.dosyalar.forEach((f, i) => k.ekler.append(el('div', { class: 'st-baglam' }, ic('dosya'), el('span', { class: 'st-ad', text: f.name }),
    el('button', { type: 'button', class: 'st-baglam-kapat', 'aria-label': f.name + ' dosyasını çıkar', onclick: () => { k.dosyalar.splice(i, 1); ekYaz(k); gonderDurum(k); } }, ic('kapat')))));
}
function baglamAktif() { return !!(P && P.yol && P.baglam && P.tuval === 'duzen'); }
function baglamGuncelle() {
  const k = ed.k; if (!k || !P) return;
  const a = baglamAktif(); k.baglam.hidden = !a;
  if (a) {
    const n = P.secim ? ed.ta.value.slice(P.secim.bas, P.secim.son).split('\n').length : 0;
    k.baglamMetin.textContent = `Bağlam: ${P.yol}` + (n ? ` · ${n} satır seçili` : '');
  }
  k.ta.placeholder = a ? `${P.yol} için bir iş ver` : 'Kaan\'a sor';
}

/* ---------- açılış ---------- */
async function anaEkran() {
  yukleSayaci++;
  if (P && P.uretim) P.uretim.abort();
  if (P && P.kosu) kosuDurdur(true);
  secim = { model: 'otomatik', efor: null };
  P = null; tuvalSifirla(true); rayYaz();
  ed.baslik.textContent = '';
  const k = ed.k = kutuKur(true), cipler = el('div', { class: 'st-cipler', role: 'group', 'aria-label': 'Hazır başlangıçlar' });
  const ad = kullanici && kullanici.kullanici_adi;
  bosalt(ed.icerik);
  ed.icerik.append(el('div', { class: 'st-karsilama st-gir' },
    el('h1', { class: 'st-selam' }, el('span', { text: ad ? `Merhaba, ${ad}.` : 'Merhaba.' }), el('span', { class: 'st-selam-2', text: 'Ne üzerinde çalışalım?' })), k.kok, cipler));
  if (!dar()) k.ta.focus();
  const t = yukleSayaci;
  let sablonlar = [];
  try { sablonlar = await api('/sablonlar'); } catch { return; }
  if (t !== yukleSayaci) return;
  sablonlar.forEach((s) => cipler.append(el('button', { type: 'button', class: 'st-cip', text: s.ad, title: s.aciklama || null, onclick: () => sablonla(s) })));
}
async function olustur(govde) {
  try { return await api('/projeler', { metod: 'POST', govde }); }
  catch (e) { if (e.durum === 403 && e.govde.neden === 'premium') premiumAcikla(); else toast(hataMetni(e)); return null; }
}
async function sablonla(s) {
  const p = await olustur({ ad: s.ad, sablon: s.id, model: secim.model, efor: secim.efor }); if (!p) return;
  bekleyen = { dosya: s.dosyalar && s.dosyalar[0] };
  location.hash = '#p/' + encodeURIComponent(p.id);
}
async function ilkGonder(k) {
  const metin = k.ta.value.trim(); if (!metin && !k.dosyalar.length) return;
  k.gonder.disabled = true;
  const p = await olustur({ ...(metin ? { ilk_mesaj: metin } : { ad: k.dosyalar[0].name.slice(0, 80) }), model: secim.model, efor: secim.efor });
  if (!p) return gonderDurum(k);
  if (k.dosyalar.length) await dosyalariYukle(p.id, k.dosyalar);
  bekleyen = { mesaj: metin || null };
  location.hash = '#p/' + encodeURIComponent(p.id);
}

/* ---------- proje ekranı: sol ray | orta sekmeli pencere | sağ sohbet (§17) ---------- */
function tuvalSifirla(anaya) {
  if (!ed.kabuk) return;
  farkKapat(); ayrintiKapat();
  if (anaya) { ed.kabuk.dataset.proje = 'yok'; ed.kabuk.dataset.sohbet = 'kapali'; }
  ed.ta.value = ''; ed.ta.disabled = true; ed.n = 0; satirlar(); ed.duzen.hidden = true; ed.yer.hidden = false; ed.cakisma.hidden = true; onizSayac++; bosalt(ed.onizlemeAlan); ed.onizlemeAlan.hidden = true; ed.gorunumKap.hidden = true;
  ed.dmenu.hidden = true; ed.kaydet.disabled = true; ed.isaret.hidden = true; ed.ad.textContent = 'Dosya';
  for (const n of [ed.pano, ed.akisSahne, ed.dosyaGrid, ed.sekmeler, ed.kirinti]) bosalt(n);
}
const sekmeAnahtar = (id) => 'st_sekme_' + id;
function sekmeleriOku(p) {
  try { const v = JSON.parse(localStorage.getItem(sekmeAnahtar(p.id)) || 'null'); if (v && Array.isArray(v.acik)) p.acik = v.acik.filter((y) => typeof y === 'string' && y !== NOTLAR && p.dosyalar.some((d) => d.yol === y)).slice(0, 12); } catch { /* depolama yok ya da bozuk: boş başlar */ }
}
function sekmeleriKaydet() {
  if (!P) return;
  try { localStorage.setItem(sekmeAnahtar(P.id), JSON.stringify({ acik: P.acik })); } catch { /* depolama kapalı: yalnız bu oturumda kalır */ }
}
async function projeAc(id) {
  if (P && idEs(P.id, id)) return;
  if (P && P.uretim) P.uretim.abort();
  if (P && P.kosu) kosuDurdur(true);
  const t = ++yukleSayaci;
  const gecis = !!bekleyen && !!ed.k && !!ed.icerik.querySelector('.st-karsilama .st-selam');   // açılıştan geçiş: açılış ekranı yüklenene dek yerinde kalır
  P = null; tuvalSifirla(); rayYaz(); ed.k = null; ed.baslik.textContent = '';
  if (!gecis) { bosalt(ed.icerik); ed.icerik.append(el('div', { class: 'st-karsilama' }, el('div', { class: 'st-iskelet st-iskelet-buyuk', style: 'width:min(30rem,80%)' }))); }
  let dosyalar, mesajlar;
  try { [dosyalar, mesajlar] = await Promise.all([api(projeYolu(id, '/dosyalar')), api(projeYolu(id, '/sohbet'))]); }
  catch (e) {
    if (t !== yukleSayaci) return;
    bosalt(ed.icerik); ed.icerik.append(el('div', { class: 'st-orta' }, el('p', { class: 'st-hata', text: e.durum === 404 ? 'Proje bulunamadı.' : hataMetni(e) }), el('a', { class: 'st-dugme', href: '#', text: 'Başa dön' })));
    return;
  }
  if (t !== yukleSayaci) return;
  await projeleriYukle();
  const b = projeListe.find((x) => idEs(x.id, id));
  secim = { model: (b && b.model) || 'otomatik', efor: b && b.efor != null ? b.efor : null };
  P = { id, ad: b ? b.ad : id, model: secim.model, efor: secim.efor, hedef: (b && b.hedef) || '', dosyalar, mesajlar, gorevler: [], gorevYuklu: false, yol: null, surum: null, kayitli: '', secim: null, uretim: null,
    tuval: 'akis', sekme: 'akis', acik: [], buf: new Map(), baglam: false, zoom: 1, secili: null, onizleme: null, cizilen: new Set(), durumOnce: new Map(), odak: null,
    plan: null, planYolda: false, kosu: null, klasor: '', izinKart: new Map(), izinBakildi: false, gorunum: new Map() };
  sekmeleriOku(P);
  ed.baslik.textContent = P.ad; ed.zip.href = `${API}${projeYolu(P.id, '/zip')}`;
  const k = ed.k = kutuKur(false);
  ed.akis = el('div', { class: 'st-akis-ic' }, mesajlar.map(mesajKur)); eskiPlanlariKapat();
  ed.mesajlar = el('div', { class: 'st-mesajlar' }, ed.akis);
  const degis = () => {
    ed.kabuk.dataset.proje = 'var'; bosalt(ed.icerik); ed.icerik.append(ed.mesajlar, k.kok);
    if (!gecis) { ed.icerik.classList.add('st-gir'); setTimeout(() => ed.icerik.classList.remove('st-gir'), 700); }
  };
  if (gecis && document.startViewTransition && !azaltilmis()) { try { await document.startViewTransition(degis).updateCallbackDone; } catch { degis(); } }
  else { degis(); if (gecis) { ed.icerik.classList.add('st-gir'); setTimeout(() => ed.icerik.classList.remove('st-gir'), 700); } }
  rayYaz(); sekmeyeGec('akis'); P.gorevSoz = gorevleriYukle(); secimYaz();
  if (dar()) rayAyarla(false);
  kaydir(true);
  const bk = bekleyen; bekleyen = null;
  if (bk && bk.dosya) await dosyaAc(bk.dosya, true);
  if (bk && bk.mesaj) { if (dar()) sohbetAyarla(true); sohbetGonder(bk.mesaj); }
  else if (!dar() && !bk) k.ta.focus();
}
function kaydir(hemen) { if (ed.mesajlar) { ed.mesajlar.style.scrollBehavior = hemen ? 'auto' : ''; ed.mesajlar.scrollTop = ed.mesajlar.scrollHeight; } }

/* sekmeler: İş akışı (varsayılan), Görevler, Dosyalar, Notlar sabit; açılan her dosya kapatılabilir bir sekme */
const SABIT_SEKMELER = [['akis', 'İş akışı', 'akis'], ['gorev', 'Görevler', 'gorev'], ['dosya', 'Dosyalar', 'dosya']];
const sekmeKirli = (yol) => { if (!P) return false; if (yol === P.yol) return !!dirty(); const b = P.buf.get(yol); return !!b && b.icerik !== b.kayitli; };
function sekmeYaz() {
  if (!P) return;
  bosalt(ed.sekmeler);
  const sekme = (id, ad, simge, ozel = {}) => {
    const sec = P.sekme === id;
    const kap = el('div', { class: 'st-sekme-kap ' + (ozel.dosya ? 'st-sekme-dosya' : 'st-sekme-sabit') + (id === 'f:' + NOTLAR ? ' st-sekme-not' : '') + (sec ? ' st-sec' : '') });
    kap.append(el('button', { type: 'button', role: 'tab', class: 'st-sekme', 'aria-selected': String(sec), tabindex: sec ? '0' : '-1', title: ozel.yol || ad, 'data-id': id, onclick: () => sekmeSec(id) },
      ic(simge), el('span', { class: 'st-ad', text: ad }),
      ozel.yol ? el('span', { class: 'st-sekme-nokta', 'data-yol': ozel.yol, hidden: !sekmeKirli(ozel.yol), role: 'img', 'aria-label': 'Kaydedilmemiş değişiklik' }) : null));
    if (ozel.kapat) kap.append(simgeDugme('kapat', ad + ' sekmesini kapat', { class: 'st-sekme-kapat', onclick: () => sekmeKapat(ozel.yol) }));
    return kap;
  };
  for (const [id, ad, simge] of SABIT_SEKMELER) ed.sekmeler.append(sekme(id, ad, simge));
  ed.sekmeler.append(sekme('f:' + NOTLAR, 'Notlar', 'not', { yol: NOTLAR }));
  for (const y of P.acik) ed.sekmeler.append(sekme('f:' + y, y.split('/').pop(), 'dosya', { dosya: true, yol: y, kapat: true }));
  ed.kabuk.dataset.dosyasekme = (P.acik.length || P.sekme === 'f:' + NOTLAR) ? '1' : '0';
  const a = ed.sekmeler.querySelector('.st-sec'); if (a && a.scrollIntoView) a.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}
function sekmeNokta() { if (ed.sekmeler) for (const n of ed.sekmeler.querySelectorAll('.st-sekme-nokta')) n.hidden = !sekmeKirli(n.dataset.yol); }
function sekmeTus(o) {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(o.key)) return;
  const t = [...ed.sekmeler.querySelectorAll('[role=tab]')], i = t.indexOf(document.activeElement); if (i < 0) return;
  o.preventDefault(); t[o.key === 'Home' ? 0 : o.key === 'End' ? t.length - 1 : (i + (o.key === 'ArrowRight' ? 1 : -1) + t.length) % t.length].focus();
}
function segmentYaz() {
  if (!ed.segment) return;
  const sohbet = ed.kabuk.dataset.sohbet === 'acik' && telefon(), k = sohbet ? 'sohbet' : !P ? '' : P.sekme.startsWith('f:') ? 'dosya' : P.sekme;
  for (const b of ed.segment.querySelectorAll('.st-seg-sekme')) b.setAttribute('aria-pressed', String(b.dataset.k === k));
}
/** Sekmeyi seçer (dosya sekmesiyse dosyayı da yükler). */
async function sekmeSec(id) {
  if (!P) return;
  if (id.startsWith('f:')) { const y = id.slice(2); return y === NOTLAR ? notlarAc() : dosyaAc(y); }
  sekmeyeGec(id);
}
function sekmeyeGec(id) {
  ayrintiKapat();
  const dosya = id.startsWith('f:'), once = P.sekme;
  P.sekme = id; P.tuval = dosya ? 'duzen' : id; ed.kabuk.dataset.sekme = dosya ? 'dosya' : id;
  const goster = dosya ? ed.dosyaPen : { akis: ed.akisKap, gorev: ed.panoKap, dosya: ed.dosyaKap }[id];
  for (const n of [ed.akisKap, ed.panoKap, ed.dosyaKap, ed.dosyaPen]) n.hidden = n !== goster;
  if (once !== id || !goster.dataset.gorundu) { goster.classList.remove('st-sekme-gir'); void goster.offsetWidth; goster.classList.add('st-sekme-gir'); goster.dataset.gorundu = '1'; }
  if (id === 'akis') akisYaz(); else if (id === 'gorev') { panoYaz(); gorevleriYukle(); } else if (id === 'dosya') dosyalarYaz(); else tuvalBaslikYaz();
  sekmeYaz(); segmentYaz(); sekmeleriKaydet(); baglamGuncelle();
}
async function sekmeKapat(yol, sor_ = true) {
  if (sor_ && sekmeKirli(yol) && !(await onay('Kaydedilmemiş değişiklik', `"${yol}" dosyasında kaydetmediğin değişiklikler var. Atılsın mı?`, 'At'))) return;
  const i = P.acik.indexOf(yol); if (i >= 0) P.acik.splice(i, 1);
  P.buf.delete(yol);
  const aktif = P.sekme === 'f:' + yol;
  if (P.yol === yol) dosyaKapat();
  if (aktif) { const sonra = P.acik[Math.min(i, P.acik.length - 1)]; if (sonra) await dosyaAc(sonra); else sekmeyeGec('akis'); }   // hepsi kapanınca İş akışı
  else { sekmeYaz(); sekmeleriKaydet(); }
}
function tuvalAc(mod = 'duzen') { if (!P) return; if (mod === 'pano') sekmeyeGec('gorev'); else if (P.yol) sekmeyeGec('f:' + P.yol); }
function tuvalBaslikYaz() {
  if (P.yol) yolYaz(P.yol); else ed.ad.textContent = 'Dosya';
  ed.kaydet.hidden = !P.yol; ed.dmenu.hidden = !P.yol; ed.isaret.hidden = !dirty(); isaretle();
}
function dosyaKapat() {
  P.yol = null; P.kayitli = ''; P.baglam = false; ed.ta.value = ''; ed.ta.disabled = true; ed.duzen.hidden = true; ed.yer.hidden = false; ed.cakisma.hidden = true; farkKapat(); gorunumUygula();
  isaretle(); secimYaz(); if (P.tuval === 'duzen') tuvalBaslikYaz();
}
/** Geçerli dosyanın düzenleme durumunu sekme tamponuna saklar (sekme değişince değişiklik kaybolmaz). */
function tamponla() { if (P && P.yol) P.buf.set(P.yol, { icerik: ed.ta.value, surum: P.surum, kayitli: P.kayitli, kaydirma: ed.ta.scrollTop }); }
async function dosyaAc(yol, zorla) {
  if (!P) return;
  if (P.yol === yol && !zorla) { sekmeyeGec('f:' + yol); return; }
  const p = P; tamponla();
  let d = !zorla && P.buf.get(yol);
  if (!d) {
    try { const r = await api(projeYolu(P.id, '/dosya') + sorgu(yol)); d = { icerik: r.icerik, surum: r.surum, kayitli: r.icerik, kaydirma: 0 }; }
    catch (e) { return toast(hataMetni(e)); }
  }
  if (P !== p) return;
  farkKapat();
  P.yol = yol; P.surum = d.surum; P.kayitli = d.kayitli; P.baglam = true;
  ed.ta.value = d.icerik; ed.ta.disabled = false; ed.n = 0; satirlar();
  ed.yer.hidden = true; ed.cakisma.hidden = true; gorunumUygula();
  ed.ta.scrollTop = d.kaydirma || 0; ed.ta.setSelectionRange(0, 0);
  if (yol !== NOTLAR && !P.acik.includes(yol)) P.acik.push(yol);
  sekmeyeGec('f:' + yol); isaretle(); secimYaz();
}
function secimYaz() {
  if (!P) return;
  const { selectionStart: b, selectionEnd: s } = ed.ta;
  P.secim = s > b && P.yol != null ? { bas: b, son: s } : null;
  baglamGuncelle();
}

/* ---------- sohbet ---------- */
const UZANTI = { python: 'py', py: 'py', javascript: 'js', js: 'js', typescript: 'ts', ts: 'ts', html: 'html', css: 'css', json: 'json', bash: 'sh', sh: 'sh', shell: 'sh', markdown: 'md', md: 'md',
  c: 'c', cpp: 'cpp', java: 'java', go: 'go', rust: 'rs', sql: 'sql', yaml: 'yml', yml: 'yml', xml: 'xml', php: 'php', ruby: 'rb', kotlin: 'kt', swift: 'swift', csharp: 'cs', text: 'txt', txt: 'txt' };
/** ``` çitleriyle metni [{t:'m', s} | {t:'k', dil, s, tam}] parçalarına ayırır; kapanmamış blok (akış sürerken) kod sayılır. */
function blokla(metin) {
  const cikti = [], re = /```([^\n`]*)\n([\s\S]*?)(?:```|$)/g; let son = 0, m;
  while ((m = re.exec(metin))) {
    if (m.index > son) cikti.push({ t: 'm', s: metin.slice(son, m.index) });
    cikti.push({ t: 'k', dil: m[1].trim().toLowerCase().split(/\s+/)[0] || '', s: m[2].replace(/\n$/, ''), tam: m[0].endsWith('```') && m[0].length > m[1].length + 4 });
    son = re.lastIndex; if (son >= metin.length) break;
  }
  if (son < metin.length) cikti.push({ t: 'm', s: metin.slice(son) });
  return cikti;
}
function kodKutusu(b, akiyor) {
  const kutu = el('div', { class: 'st-kod' }, el('div', { class: 'st-kod-ust', text: b.dil || 'kod' }), el('pre', { tabindex: '0' }, el('code', { text: b.s })));
  if (b.tam && !akiyor) kutu.append(el('div', { class: 'st-kod-alt' }, el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Dosya olarak kaydet', onclick: () => kodKaydet(b) })));
  return kutu;
}
/** Akışta yeni gelen karakterler "mürekkep" gibi solarak belirir: önceki çizimde yazılan karakter sayısından sonrası span içine alınır. */
function murekkep(kap, once) {
  const w = document.createTreeWalker(kap, NodeFilter.SHOW_TEXT), dugumler = []; let n = 0;
  while (w.nextNode()) dugumler.push(w.currentNode);
  for (const t of dugumler) {
    const u = t.nodeValue.length;
    if (n + u > once) {
      const yeni = once > n ? t.splitText(once - n) : t;
      const sp = el('span', { class: 'st-mrk' }); yeni.replaceWith(sp); sp.append(yeni);
    }
    n += u;
  }
}
const metinUzun = (kap) => { let n = 0; const w = document.createTreeWalker(kap, NodeFilter.SHOW_TEXT); while (w.nextNode()) n += w.currentNode.nodeValue.length; return n; };
function kaanYaz(kap, metin, kaynaklar, akiyor, modelKimlik) {
  const once = akiyor && kap.st_n != null ? kap.st_n : null;
  bosalt(kap);
  const govde = el('div', { class: 'st-cevap-govde' });
  for (const b of blokla(metin)) {
    if (b.t === 'k') govde.append(kodKutusu(b, akiyor));
    else b.s.split(/\n{2,}/).filter((x) => x.trim()).forEach((par) => govde.append(el('p', { class: 'st-cevap' }, cevapDugumleri(par.trim(), kaynaklar))));
  }
  kap.append(govde);
  if (akiyor) {
    kap.st_n = metinUzun(kap);
    if (once != null && !azaltilmis() && kap.st_n > once) murekkep(kap, once);
    kap.append(el('span', { class: 'st-yaziyor', role: 'status', 'aria-label': 'Kaan yazıyor' }, el('i'), el('i'), el('i')));
  } else kap.st_n = null;
  if (kaynaklar.length) kap.append(el('div', { class: 'st-kaynaklar', role: 'group', 'aria-label': 'Kaynaklar' }, kaynaklar.map((k) => el('button', { type: 'button', class: 'st-kaynak', text: kaynakYazi(k), onclick: () => kaynakAc(k) }))));
  if (!akiyor && modelKimlik) kap.append(el('p', { class: 'st-model-etiket', text: `${modelAdi(modelKimlik)} yazdı` }));
}
function mesajKur(m) {
  if (m.tur === 'sorular') return el('div', { class: 'st-kaan-mesaj' }, soruOzeti((m.veri && m.veri.cevaplar) || [], !!(m.veri && m.veri.atladi)));
  if (m.tur === 'plan') return planKarti(m.veri || {}, false);
  if (m.tur === 'ozet' || m.tur === 'ilerleme') return el('div', { class: 'st-kaan-mesaj' }, akisKartiCiz(gecmisVeri(m), null));
  if (m.rol === 'kullanici') return el('div', { class: 'st-ben', text: m.metin });
  const kap = el('div', { class: 'st-kaan-mesaj' }); kaanYaz(kap, m.metin, m.kaynaklar || [], false, m.model); return kap;
}
/** Sohbette en son plan dışındaki her "sorular → plan" dizisi tek satıra iner: "Önceki plan · N görev" (açılabilir). Geçmiş silinmez. */
function eskiPlanlariKapat() {
  if (!ed.akis) return;
  const cocuk = [...ed.akis.children], planlar = cocuk.filter((n) => n.querySelector && n.querySelector('.st-plan-kart')), son = planlar[planlar.length - 1];
  let baslangic = 0;
  for (const pl of planlar) {
    const i = cocuk.indexOf(pl);
    if (pl !== son) {
      const dizi = cocuk.slice(baslangic, i + 1), ilk = dizi.findIndex((n) => n.querySelector && n.querySelector('.st-soru-ozet')), parca = dizi.slice(Math.max(0, ilk));
      const icerik = el('div', { class: 'st-eski-icerik', hidden: true }), kap = el('div', { class: 'st-eski-plan' });
      const dugme = el('button', { type: 'button', class: 'st-eski-dugme', 'aria-expanded': 'false', onclick: () => { const ac = icerik.hidden; icerik.hidden = !ac; dugme.setAttribute('aria-expanded', String(ac)); } },
        ic('akis'), el('span', { text: `Önceki plan · ${pl.dataset.say || 0} görev` }), el('span', { class: 'st-eski-ok', 'aria-hidden': 'true' }, ic('asagi')));
      parca[0].before(kap); icerik.append(...parca); icerik.querySelectorAll('.st-kod-alt').forEach((x) => x.remove()); kap.append(dugme, icerik);
    }
    baslangic = i + 1;
  }
}
function mesajEkle(n) { ed.akis.append(n); kaydir(); return n; }
/** Kullanıcı balonu yazı kutusundan yükselir (FLIP: kutunun yerinden kendi yerine, yaylı). Azaltılmışta yalnız solma. */
function yukselt(n, kutu) {
  if (!n.animate) return;
  kaydir(true);
  const s = n.getBoundingClientRect(), az = azaltilmis();
  const dx = Math.min(0, kutu.left + 24 - s.left), dy = kutu.top + 8 - s.top;
  n.animate(az ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: .3, transform: `translate(${dx}px, ${dy}px) scale(.9)` }, { opacity: 1, transform: 'none' }],
    { duration: az ? 150 : sureMs('--sure-yay', 640), easing: az ? 'linear' : belirtec('--yay') });
}
const durumSatiri = (m) => el('p', { class: 'st-durum', role: 'status' }, el('span', { class: 'st-nokta', 'aria-hidden': 'true' }), m);
function akisDurumu(p, acik) { if (P !== p || !ed.k) return; ed.k.gonder.hidden = acik; ed.k.durdur.hidden = !acik; }
function hataMesaji(hata) {
  if (typeof hata === 'number') return hataMetni(new ApiHata(hata));
  if (hata === 'ag') return hataMetni(null);
  return NEDENLER[hata] || 'Kaan şu an cevap veremedi. Biraz sonra yeniden dene.';
}
const hataNedeni = (e) => (e instanceof ApiHata ? (e.govde.neden || (e.durum === 403 ? 'premium' : e.durum)) : 'ag');
async function sohbetGonder(ham) {
  const metin = (ham || '').trim(); if (!metin || !P || P.uretim) return;
  if (baglamAktif()) return uretGonder(metin);
  if (P.gorevSoz) await P.gorevSoz;
  if (P && planIstegiMi(metin) && !P.onizleme && !P.planYolda && !P.kosu) return planlaBaslat(metin, 'sohbet', true);   // §18/§19: "yap/kur/yaz…" → önce sorular, sonra plan; kartta "Sadece sohbet et" var
  const p = P, k = ed.k;
  const kutuYeri = k.ta.getBoundingClientRect();
  k.ta.value = ''; k.ta.style.height = ''; gonderDurum(k);
  const ben = mesajEkle(el('div', { class: 'st-ben', text: metin })); yukselt(ben, kutuYeri);
  return sohbetYanit(metin, p);
}
/** Düz sohbet cevabı (kullanıcı balonu zaten eklenmiş): akışla yazar, bitince kaynakları ve modeli gösterir. */
async function sohbetYanit(metin, p) {
  const kap = mesajEkle(el('div', { class: 'st-kaan-mesaj st-yeni' }, durumSatiri('Kaan yazıyor…')));
  p.uretim = new AbortController(); akisDurumu(p, true);
  let akan = '', son = null, hata = null;
  try {
    for await (const { ad, d } of olaylar({ metin, model: secim.model, efor: secim.efor }, p.uretim.signal, projeYolu(p.id, '/sohbet'))) {
      if (ad === 'parca') { akan += d.metin || ''; kaanYaz(kap, akan, [], true); kaydir(); }
      else if (ad === 'bitti') son = d;
      else if (ad === 'hata') hata = d.neden || 'hata';
    }
  } catch (e) { if (e.name !== 'AbortError') hata = hataNedeni(e); }
  p.uretim = null; akisDurumu(p, false);
  if (hata) { bosalt(kap); kap.append(el('p', { class: 'st-hata', text: hata === 'bos' ? 'Kaan bir cevap üretemedi. Yeniden dene.' : hataMesaji(hata) })); }
  else if (!son) { if (akan) kaanYaz(kap, akan, [], false); kap.append(el('p', { class: 'st-not', text: 'Durduruldu.' })); }
  else kaanYaz(kap, son.cevap != null ? String(son.cevap) : akan, Array.isArray(son.kaynaklar) ? son.kaynaklar : [], false, son.model);
  kaydir();
  if (!son && !hata) return;
  projeleriYukle();
}
async function kodKaydet(b) {
  const uz = UZANTI[b.dil] || (/^[a-z0-9]{1,5}$/.test(b.dil) ? b.dil : 'txt'), taban = uz === 'py' ? 'ana' : uz === 'md' ? 'belge' : 'yeni';
  let ad = `${taban}.${uz}`, n = 2;
  while (P.dosyalar.some((d) => d.yol === ad)) ad = `${taban}-${n++}.${uz}`;
  const yol = await sor('Dosya olarak kaydet', ad, 'Klasör için yolu kullan: src/ana.py'); if (!yol) return;
  if (P.dosyalar.some((d) => d.yol === yol) && !(await onay('Dosyanın üzerine yaz', `"${yol}" zaten var. İçeriği değişir; eski hali sürümlerde kalır.`, 'Üzerine yaz'))) return;
  if (!(await degisimOnay(yol))) return;
  try { await api(projeYolu(P.id, '/dosya'), { metod: 'PUT', govde: { yol, icerik: b.s + '\n' } }); await listeTazele(); await dosyaAc(yol, true); toast('Dosya olarak kaydedildi'); }
  catch (e) { if (e.durum === 403 && e.govde.neden === 'premium') premiumAcikla(); else toast(hataMetni(e)); }
}
/* dosyalar sekmesi: kare kartlar */
function dosyalarYaz() {
  if (!P || !ed.dosyaGrid) return;
  bosalt(ed.dosyaGrid); bosalt(ed.kirinti);
  const liste = P.dosyalar.filter((d) => d.yol !== NOTLAR).sort((a, b) => a.yol.localeCompare(b.yol, 'tr'));
  if (P.klasor && !liste.some((d) => d.yol.startsWith(P.klasor + '/'))) P.klasor = '';   // klasör boşaldıysa (taşıma, silme) köke dön
  const k = P.klasor, onek = k ? k + '/' : '', klasorler = new Map(), dosyalar = [];
  for (const d of liste) {
    if (!d.yol.startsWith(onek)) continue;
    const alt = d.yol.slice(onek.length), i = alt.indexOf('/');
    if (i < 0) dosyalar.push(d); else klasorler.set(alt.slice(0, i), (klasorler.get(alt.slice(0, i)) || 0) + 1);
  }
  ed.dosyaSayi.textContent = liste.length ? `${liste.length} dosya` : ''; ed.siteDugme.hidden = !htmlYolu();
  // ekmek kırıntısı: Dosyalar › src › yardim (her parça bir bırakma hedefidir)
  ed.kirinti.hidden = !k;
  if (k) {
    const parcalar = k.split('/'), yap = (ad, yol, son) => {
      const b = el('button', { type: 'button', class: 'st-kirinti-ad', text: ad, 'aria-current': son ? 'page' : null, disabled: son || null, onclick: () => { P.klasor = yol; dosyalarYaz(); } });
      klasoreBirak(b, yol); return b;
    };
    ed.kirinti.append(yap('Dosyalar', '', false));
    parcalar.forEach((x, i) => { ed.kirinti.append(el('span', { class: 'st-yol-ayrac', 'aria-hidden': 'true', text: '›' }), yap(x, parcalar.slice(0, i + 1).join('/'), i === parcalar.length - 1)); });
  }
  let n = 0;
  const kart = (yol, ad, ust, boyut, simge, menusuz, ek = {}) => {
    const i = n++, e = el('div', { class: 'st-dkart' + (yol === P.yol ? ' st-sec' : '') + (ek.klasor ? ' st-klasor' : '') + (i < 8 ? ' st-liste-giris' : ''), style: i < 8 ? `--i:${i}` : null },
      el('button', { type: 'button', class: 'st-dkart-ac', title: yol, onclick: () => (ek.klasor ? klasorAc(yol) : yol === NOTLAR ? notlarAc() : dosyaAc(yol)) },
        el('span', { class: 'st-dkart-ikon' }, ic(simge)), el('span', { class: 'st-dkart-ad', text: ad }), el('span', { class: 'st-not', text: ust ? `${ust} · ${boyut}` : boyut })),
      menusuz ? null : simgeDugme('nokta3', yol + ' için işlemler', { class: 'st-dkart-menu', onclick: () => dosyaMenu(yol) }));
    if (ek.klasor) klasoreBirak(e, yol);
    else if (!menusuz) {   // dosya kartı sürüklenerek klasöre taşınır (dosya yükleme katmanı yalnız 'Files' türünü dinler)
      e.draggable = true;
      e.addEventListener('dragstart', (o) => { P.dosyaSur = yol; o.dataTransfer.effectAllowed = 'move'; o.dataTransfer.setData('text/x-studio-dosya', yol); setTimeout(() => e.classList.add('st-suruklenen'), 0); });
      e.addEventListener('dragend', () => { P.dosyaSur = null; e.classList.remove('st-suruklenen'); for (const x of ed.dosyaKap.querySelectorAll('.st-hedefli')) x.classList.remove('st-hedefli'); });
    }
    return e;
  };
  if (!k) { const notlar = P.dosyalar.find((d) => d.yol === NOTLAR); ed.dosyaGrid.append(kart(NOTLAR, 'Notlar', '', notlar ? boyutYaz(notlar.boyut) : 'boş', 'not', true)); }
  [...klasorler].sort((a, b) => a[0].localeCompare(b[0], 'tr')).forEach(([ad, say]) => ed.dosyaGrid.append(kart(onek + ad, ad, '', `${say} dosya`, 'klasor', true, { klasor: true })));
  for (const d of dosyalar) ed.dosyaGrid.append(kart(d.yol, d.yol.slice(onek.length), '', boyutYaz(d.boyut), 'dosya'));
  if (!liste.length) ed.dosyaGrid.append(el('p', { class: 'st-bos st-dkart-bos', text: 'Bu projede henüz dosya yok. Yükle, yeni dosya oluştur ya da bir dosyayı pencereye bırak.' }));
}
function klasorAc(yol) { P.klasor = yol; dosyalarYaz(); const g = ed.dosyaGrid; g.classList.remove('st-sekme-gir'); void g.offsetWidth; g.classList.add('st-sekme-gir'); }
/** Klasör kartını ya da kırıntıyı dosya kartı için bırakma hedefi yapar (klasör yolu '' = kök). */
function klasoreBirak(e, klasor) {
  const gecerli = () => P && P.dosyaSur != null && (P.dosyaSur.includes('/') ? P.dosyaSur.slice(0, P.dosyaSur.lastIndexOf('/')) : '') !== klasor;
  e.addEventListener('dragover', (o) => { if (!gecerli()) return; o.preventDefault(); o.dataTransfer.dropEffect = 'move'; e.classList.add('st-hedefli'); });
  e.addEventListener('dragleave', () => e.classList.remove('st-hedefli'));
  e.addEventListener('drop', async (o) => {
    if (!gecerli()) return;
    o.preventDefault(); e.classList.remove('st-hedefli');
    const yol = P.dosyaSur; P.dosyaSur = null;
    try { await dosyaTasi(yol, (klasor ? klasor + '/' : '') + yol.split('/').pop()); toast(`${yol.split('/').pop()} ${klasor || 'ana klasöre'} taşındı`); } catch (er) { toast(hataMetni(er)); }
  });
}
/** Sunucu boş klasör tutmaz: klasör, içine ilk dosya yazılınca oluşur. Bu yüzden ad sorulur, ardından dosya adı `klasor/` önekiyle istenir. */
async function yeniKlasor() {
  const ad = await sor('Yeni klasör', '', 'Klasör, içine ilk dosyayı koyunca oluşur. Sonraki adımda dosya adını yaz.'); if (!ad) return;
  const temiz = ad.replace(/^\/+|\/+$/g, ''); if (!temiz) return;
  await yeniDosya((P.klasor ? P.klasor + '/' : '') + temiz + '/');
}
const NOTLAR = 'NOTLAR.md';
async function notlarAc() {
  if (P.yol === NOTLAR || P.buf.has(NOTLAR)) return dosyaAc(NOTLAR);
  try { await api(projeYolu(P.id, '/dosya') + sorgu(NOTLAR)); }
  catch (e) {
    if (e.durum !== 404) return toast(hataMetni(e));
    try { await api(projeYolu(P.id, '/dosya'), { metod: 'PUT', govde: { yol: NOTLAR, icerik: '' } }); await listeTazele(); }
    catch (e2) { return toast(hataMetni(e2)); }
  }
  dosyaAc(NOTLAR);
}
async function listeTazele() { P.dosyalar = await api(projeYolu(P.id, '/dosyalar')); if (P.sekme === 'dosya') dosyalarYaz(); }
function yolYaz(yol) {
  const p = yol.split('/'); bosalt(ed.ad); ed.ad.title = yol;
  p.forEach((x, i) => { if (i) ed.ad.append(el('span', { class: 'st-yol-ayrac', text: '/' })); ed.ad.append(i < p.length - 1 ? el('span', { class: 'st-yol-ust', text: x }) : x); });
}
function satirlar() { const n = ed.ta.value.split('\n').length; if (n !== ed.n) { ed.n = n; ed.no.textContent = Array.from({ length: n }, (_, i) => i + 1).join('\n'); } ed.no.scrollTop = ed.ta.scrollTop; }
function isaretle() { const k = !!dirty(); ed.isaret.hidden = !k || P.tuval !== 'duzen'; ed.kaydet.disabled = !k; sekmeNokta(); }
function tusla(o) {
  if ((o.ctrlKey || o.metaKey) && o.key.toLowerCase() === 's') { o.preventDefault(); kaydet(); return; }
  if (o.key === 'Escape') { ed.tabSerbest = true; return; }
  if (o.key !== 'Tab') { ed.tabSerbest = false; return; }
  if (ed.tabSerbest) return; // Esc'den sonra Tab odağı bırakır
  o.preventDefault();
  const t = ed.ta, v = t.value, b = t.selectionStart, s = t.selectionEnd;
  const ekle = (m) => { if (!document.execCommand || !document.execCommand('insertText', false, m)) t.setRangeText(m, t.selectionStart, t.selectionEnd, 'end'); t.dispatchEvent(new Event('input')); };
  if (b === s && !o.shiftKey) return ekle('  ');
  const bas = v.lastIndexOf('\n', b - 1) + 1; let son = v.indexOf('\n', s); if (son < 0) son = v.length;
  const satir = v.slice(bas, son).split('\n').map((l) => o.shiftKey ? l.replace(/^ {1,2}/, '') : '  ' + l).join('\n');
  t.setSelectionRange(bas, son); ekle(satir); t.setSelectionRange(bas, bas + satir.length);
}
async function degisimOnay(yol) { return !sekmeKirli(yol) || await onay('Kaydedilmemiş değişiklik', 'Bu dosyada kaydetmediğin değişiklikler var. Atılsın mı?', 'At'); }
async function ayrilmaOnay() { return !kirli() || await onay('Kaydedilmemiş değişiklik', 'Açık sekmelerde kaydetmediğin değişiklikler var. Atılsın mı?', 'At'); }
async function kaydet(zorla) {
  if (!P.yol || (!dirty() && !zorla)) return;
  const icerik = ed.ta.value;
  try {
    const g = { yol: P.yol, icerik }; if (!zorla && P.surum != null) g.onceki_surum = P.surum;
    const r = await api(projeYolu(P.id, '/dosya'), { metod: 'PUT', govde: g });
    P.surum = r.surum; P.kayitli = icerik; ed.cakisma.hidden = true; isaretle(); toast('Kaydedildi'); listeTazele().catch(() => {});
    return true;
  } catch (e) {
    if (e.durum === 409) cakismaGoster();
    else if (e.durum === 403 && e.govde.neden === 'premium') premiumAcikla();
    else toast(hataMetni(e));
    return false;
  }
}
function cakismaGoster() {
  bosalt(ed.cakisma);
  ed.cakisma.append(el('span', { text: 'Bu dosya başka yerde değişti. Değişikliklerin kaydedilmedi.' }),
    el('button', { type: 'button', class: 'st-dugme', text: 'Sunucudakini aç', onclick: () => dosyaAc(P.yol, true) }),
    el('button', { type: 'button', class: 'st-dugme', text: 'Benimkiyle değiştir', onclick: () => kaydet(true) }));
  ed.cakisma.hidden = false;
}
async function yeniDosya(onek) {
  const yol = await sor('Yeni dosya', typeof onek === 'string' ? onek : P.klasor ? P.klasor + '/' : '', 'Klasör için yolu kullan: src/ana.py'); if (!yol || yol.endsWith('/')) return;
  if (!(await degisimOnay(yol))) return;
  try { await api(projeYolu(P.id, '/dosya'), { metod: 'PUT', govde: { yol, icerik: '' } }); await listeTazele(); await dosyaAc(yol, true); }
  catch (e) { if (e.durum === 403 && e.govde.neden === 'premium') premiumAcikla(); else toast(hataMetni(e)); }
}
/** Dosyayı yeni yola taşır (yeniden adlandırma ve klasöre sürükleme aynı yoldan); açık sekmeler izlenir. */
async function dosyaTasi(yol, yeni) {
  if (!yeni || yeni === yol) return;
  if (!(await degisimOnay(yol))) return;
  await api(projeYolu(P.id, '/tasi'), { metod: 'POST', govde: { eski: yol, yeni } }); await listeTazele();
  const aktif = P.sekme === 'f:' + yol, i = P.acik.indexOf(yol);
  P.buf.delete(yol); if (P.yol === yol) dosyaKapat();
  if (i >= 0) P.acik[i] = yeni;
  if (aktif) await dosyaAc(yeni, true); else { sekmeYaz(); sekmeleriKaydet(); }
}
async function dosyaMenu(yol) {
  const s = await menu(yol, [{ ad: 'Yeniden adlandır' }, { ad: 'Sürümler' }, { ad: 'Sil', tehlike: true }]);
  try {
    if (s === 'Yeniden adlandır') {
      await dosyaTasi(yol, await sor('Yeni yol', yol));
    } else if (s === 'Sürümler') await surumler(yol);
    else if (s === 'Sil' && await onay('Dosyayı sil', `"${yol}" silinir.`)) {
      await api(projeYolu(P.id, '/dosya') + sorgu(yol), { metod: 'DELETE' }); await listeTazele();
      if (P.yol === yol || P.acik.includes(yol)) await sekmeKapat(yol, false); else sekmeYaz();
    }
  } catch (e) { toast(hataMetni(e)); }
}
async function surumler(yol) {
  let liste;
  try { liste = await api(projeYolu(P.id, '/surumler') + sorgu(yol)); } catch (e) { return toast(hataMetni(e)); }
  const kutu = el('div');
  if (!liste.length) kutu.append(el('p', { text: 'Bu dosyanın kayıtlı sürümü yok.' }));
  liste.slice(0, 20).forEach((v) => kutu.append(el('div', { class: 'st-surum' },
    el('span', {}, 'Sürüm ' + v.surum, el('small', { text: `${tarihYaz(v.tarih)} · ${boyutYaz(v.boyut)}` })),
    el('button', { type: 'button', class: 'st-dugme', text: 'Geri al', onclick: async (ev) => {
      if (yol === P.yol && dirty() && !(await onay('Kaydedilmemiş değişiklik', 'Geri alırsan kaydetmediğin değişiklikler gider.', 'Geri al'))) return;
      try { await api(projeYolu(P.id, '/geri-al'), { metod: 'POST', govde: { yol, surum: v.surum } }); ev.target.closest('dialog').st_kapat(null); await listeTazele(); await dosyaAc(yol, true); toast('Geri alındı'); }
      catch (e) { toast(hataMetni(e)); } } }))));
  await pencere('Son sürümler', [kutu], [{ ad: 'Kapat', deger: null }]);
}
async function yukle(o) {
  const girdi = (o && o.target) || ed.girdi, f = [...girdi.files]; girdi.value = ''; if (!f.length || !P) return;
  await dosyalariYukle(P.id, f);
}
/* ---------- dosya yükleme (düğme, "+" ve sürükle-bırak aynı yoldan) ---------- */
const DOSYA_SINIRI = 256 * 1024, YUKLEME_SINIRI = 12 * 1024 * 1024;
const zipMi = (f) => /\.zip$/i.test(f.name) || f.type === 'application/zip';
/** Zip olmayan dosya için yerel ön denetim: neden | null. Sunucu yine denetler; burada yalnız adını bildirebilmek için bakılır. */
async function dosyaDenetle(f) {
  if (zipMi(f)) return null;
  if (f.size > DOSYA_SINIRI) return 'büyük dosya';
  try { const b = new Uint8Array(await f.slice(0, 8192).arrayBuffer()); if (b.includes(0)) return 'ikili dosya'; } catch { /* sunucu karar verir */ }
  return null;
}
const adListe = (l) => (l.length > 2 ? `${l.slice(0, 2).join(', ')} +${l.length - 2}` : l.join(', '));
async function dosyalariYukle(pid, dosyalar) {
  const uygun = [], red = { 'ikili dosya': [], 'büyük dosya': [] };
  for (const f of dosyalar) { const n = await dosyaDenetle(f); if (n) red[n].push(f.name); else uygun.push(f); }
  let eklenen = 0; const sunucuRed = [];
  if (uygun.reduce((a, f) => a + f.size, 0) > YUKLEME_SINIRI) { toast('Bırakılan dosyalar 12 MB\'tan büyük. Daha az dosyayla dene.', 5000); return; }
  if (uygun.length) {
    const form = new FormData(); uygun.forEach((x) => form.append('dosyalar', x, x.name));
    try {
      const r = await api(projeYolu(pid, '/ice-aktar'), { metod: 'POST', form }) || {};
      eklenen = r.eklenen || 0;
      if (r.atlanan_ikili) sunucuRed.push(`${r.atlanan_ikili} ikili dosya`);
      if (r.atlanan_buyuk) sunucuRed.push(`${r.atlanan_buyuk} büyük dosya`);
      if (r.atlanan_yol) sunucuRed.push(`${r.atlanan_yol} geçersiz yol`);
    } catch (e) { toast(e.durum === 413 && e.govde.neden === 'sinir' ? 'Depolama sınırına ulaştın, hiçbir dosya eklenmedi. Bir şeyleri silip yeniden dene.' : hataMetni(e), 5000); return; }
  }
  if (P && idEs(P.id, pid)) { try { await listeTazele(); } catch { /* sonra yenilenir */ } }
  const parca = [];
  if (red['ikili dosya'].length) parca.push(`${adListe(red['ikili dosya'])} ikili dosya olduğu için`);
  if (red['büyük dosya'].length) parca.push(`${adListe(red['büyük dosya'])} 256 KB'tan büyük olduğu için`);
  sunucuRed.forEach((x) => parca.push(`${x} (zip içinde)`));
  const ilk = eklenen ? `${eklenen} dosya eklendi` : 'Dosya eklenmedi';
  toast(parca.length ? `${ilk}. Reddedilen: ${parca.join('; ')}.` : `${ilk}.`, parca.length ? 6000 : 3200);
}
async function* olaylar(govde, sinyal, yol = '/uret') {
  const y = await fetch(API + yol, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body: JSON.stringify(govde), signal: sinyal });
  if (!y.ok) { let g = null; try { g = await y.json(); } catch { /* yoksay */ } if (y.status === 401) girisGerek(); throw new ApiHata(y.status, g); }
  const oku = y.body.getReader(), cozucu = new TextDecoder(); let tampon = '';
  for (;;) {
    const { done, value } = await oku.read();
    tampon += cozucu.decode(value || new Uint8Array(), { stream: !done });
    let i;
    while ((i = tampon.search(/\r?\n\r?\n/)) >= 0) {
      const blok = tampon.slice(0, i); tampon = tampon.slice(i).replace(/^\r?\n\r?\n/, '');
      let ad = 'message', veri = [];
      for (const s of blok.split(/\r?\n/)) { if (s.startsWith('event:')) ad = s.slice(6).trim(); else if (s.startsWith('data:')) veri.push(s.slice(5).replace(/^ /, '')); }
      if (!veri.length) continue;
      let d; try { d = JSON.parse(veri.join('\n')); } catch { continue; }
      yield { ad, d };
    }
    if (done) return;
  }
}

/* ---------- tuvaldaki dosyaya iş ver (uret): fark tuvalde, sohbette tek satır ---------- */
async function uretGonder(metin) {
  const p = P, k = ed.k, yol = P.yol;
  if (dirty() && !(await kaydet())) return;
  const g = { proje: p.id, yol, istek: metin, model: secim.model }; if (p.secim) g.secim = p.secim;
  const taban = ed.ta.value, kutuYeri2 = k.ta.getBoundingClientRect();
  k.ta.value = ''; k.ta.style.height = ''; gonderDurum(k);
  const ben2 = mesajEkle(el('div', { class: 'st-ben', text: metin })); yukselt(ben2, kutuYeri2);
  const kap = mesajEkle(el('div', { class: 'st-kaan-mesaj st-yeni' }, durumSatiri(`${yol} için değişiklik hazırlıyor…`)));
  p.uretim = new AbortController(); akisDurumu(p, true);
  let oneri = null, hata = null;
  try {
    for await (const { ad, d } of olaylar(g, p.uretim.signal)) {
      if (ad === 'bitti') oneri = d; else if (ad === 'hata') hata = d.neden || 'hata';
    }
  } catch (e) { if (e.name !== 'AbortError') hata = hataNedeni(e); }
  p.uretim = null; akisDurumu(p, false);
  bosalt(kap);
  if (hata) kap.append(el('p', { class: 'st-hata', text: hataMesaji(hata) }));
  else if (!oneri) kap.append(el('p', { class: 'st-not', text: 'Durduruldu. Hiçbir şey değişmedi.' }));
  else if (P === p) { if (P.yol !== yol) await dosyaAc(yol); if (P.yol === yol) farkGoster({ istek: metin, yol, taban, oneri: oneri.oneri || '', token: oneri.token }, kap); }
  kaydir();
}
function farkKapat() { if (!ed.farkAlan) return; ed.farkAlan.hidden = true; bosalt(ed.farkAlan); ed.duzenKap.classList.remove('st-farkli'); if (P && P.yol) gorunumUygula(); }
/** Satır farkı kutusu (değişikliğin 2 satır çevresi görünür, gerisi katlanır) ve +/− sayıları. */
function farkKutusu(taban, oneri, yol) {
  const fark = farkHesapla(taban, oneri);
  const kutu = el('div', { class: 'st-fark', role: 'region', 'aria-label': 'Önerilen değişiklik: ' + yol, tabindex: '0' });
  const goster = fark.map((r, i) => r.t !== ' ' || fark.slice(Math.max(0, i - 2), i + 3).some((x) => x.t !== ' '));
  for (let i = 0; i < fark.length; i++) {
    if (!goster[i]) { let j = i; while (j < fark.length && !goster[j]) j++; kutu.append(el('div', { class: 'st-k' }, el('i', { text: '' }), `${j - i} satır aynı`)); i = j - 1; continue; }
    const r = fark[i];
    kutu.append(el('div', { class: r.t === '+' ? 'st-e' : r.t === '-' ? 'st-s' : '', style: i < 8 ? `--i:${i}` : null }, el('i', { text: r.t === ' ' ? '' : r.t, 'aria-label': r.t === '+' ? 'eklendi' : r.t === '-' ? 'silindi' : null }), r.s || ' '));
  }
  return { kutu, degisti: fark.some((r) => r.t !== ' '), ek: fark.filter((r) => r.t === '+').length, sil: fark.filter((r) => r.t === '-').length };
}
function farkGoster(o, kap) {
  const { kutu, degisti, ek, sil } = farkKutusu(o.taban, o.oneri, o.yol);
  if (!degisti) return kap.append(el('p', { class: 'st-cevap', text: 'Kaan bir değişiklik önermedi.' }));
  const sonuc = el('p', { class: 'st-cevap' });
  const yaz = (son) => { sonuc.textContent = `${o.yol} için bir değişiklik önerdim: ${ek} satır eklendi, ${sil} satır silindi.${son ? ' ' + son : ' Farkı tuvalde inceleyebilirsin.'}`; };
  yaz();
  o.ozet = { yaz, dugme: el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Tuvalde göster', onclick: () => { sohbetAyarla(false); tuvalAc('duzen'); } }) };
  kap.append(el('div', { class: 'st-ozet' }, sonuc, o.ozet.dugme));
  bosalt(ed.farkAlan);
  ed.farkAlan.append(el('h3', { text: `Önerilen değişiklik: ${o.yol}` }), el('p', { class: 'st-not', text: `${ek} satır eklendi, ${sil} satır silindi. Sen kabul edene kadar dosya değişmez.` }), kutu,
    el('div', { class: 'st-karar' },
      el('button', { type: 'button', class: 'st-dugme', text: 'Vazgeç', onclick: () => { farkKapat(); o.ozet.yaz('Vazgeçtin.'); o.ozet.dugme.hidden = true; } }),
      el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Kabul et', onclick: () => kabul(o, kutu) })));
  ed.farkAlan.hidden = false; gorunumUygula(); tuvalAc('duzen');
}
async function kabul(o, kutu) {
  try {
    if (P.yol !== o.yol || ed.ta.value !== o.taban) { toast('Dosya değişti. İsteği yeniden gönder.'); farkKapat(); return; }
    const g = { yol: o.yol, icerik: o.oneri }; if (o.token) g.token = o.token;
    if (P.surum != null) g.onceki_surum = P.surum;
    const r = await api(projeYolu(P.id, '/dosya'), { metod: 'PUT', govde: g });
    kutu.classList.add('st-parilti'); toast('Değişiklik kabul edildi');
    await listeTazele();
    P.surum = r.surum; P.kayitli = o.oneri; ed.ta.value = o.oneri; ed.n = 0; satirlar(); isaretle(); secimYaz();
    o.ozet.yaz('Kabul ettin.'); o.ozet.dugme.hidden = true;
    setTimeout(farkKapat, 700);
  } catch (e) {
    if (e.durum === 409) { toast('Dosya başka yerde değişti. Değişiklik uygulanmadı.'); farkKapat(); cakismaGoster(); }
    else if (e.durum === 403 && e.govde.neden === 'premium') premiumAcikla();
    else toast(hataMetni(e));
  }
}

/* ---------- Görev panosu ---------- */
const DURUMLAR = [['yapilacak', 'Yapılacak'], ['yapiliyor', 'Yapılıyor'], ['bitti', 'Bitti']];
const siraliGorev = (d) => P.gorevler.filter((g) => g.durum === d).sort((a, b) => (a.sira - b.sira) || String(a.id).localeCompare(String(b.id), 'tr', { numeric: true }));
const gorevYolu = (g) => projeYolu(P.id, '/gorevler') + (g ? '/' + encodeURIComponent(g.id) : '');
async function gorevleriYukle() {
  const p = P;
  if (!p.gorevYuklu && p.sekme === 'gorev') { bosalt(ed.pano); ed.pano.append(el('div', { class: 'st-iskelet' })); }
  try { p.gorevler = await api(gorevYolu()); p.gorevYuklu = true; }
  catch (e) { if (P === p && !p.gorevYuklu) { if (p.sekme === 'gorev') { bosalt(ed.pano); ed.pano.append(el('p', { class: 'st-bos st-hata', text: hataMetni(e) })); } } else if (P === p) toast(hataMetni(e)); return; }
  if (P === p) { gorevYenile(); if (!p.izinBakildi) { p.izinBakildi = true; bekleyenIzinler(p); } }
}
function panoYaz(ekleDurum) {
  bosalt(ed.pano);
  ed.panoSayi.textContent = P.gorevler.length + ' görev';
  let ac = null;
  DURUMLAR.forEach(([d, ad]) => {
    const liste = siraliGorev(d);
    const ul = el('ul', { class: 'st-gorev-liste' }, liste.map(gorevSatiri));
    const kap = el('div', { class: 'st-gorev-ekle-kap' });
    const dugme = el('button', { type: 'button', class: 'st-gorev-ekle', text: '+ Görev ekle', onclick: () => ekleAc(d, ad, kap, dugme) });
    if (d === ekleDurum) ac = dugme;
    const sutun = el('section', { class: 'st-sutun', 'data-durum': d, 'aria-label': ad },
      el('div', { class: 'st-sutun-ust' }, el('h3', { text: ad }), el('span', { class: 'st-sayi', text: String(liste.length), 'aria-label': liste.length + ' görev' })), ul, el('div', { class: 'st-gorev-alt' }, kap, dugme));
    surukleKur(sutun, ul, d);
    ed.pano.append(sutun);
  });
  if (ac) ac.click();
}
function gorevSatiri(g) {
  const n = (g.dosyalar || []).length;
  const li = el('li', { class: 'st-gorev', draggable: 'true', 'data-id': g.id },
    el('button', { type: 'button', class: 'st-gorev-ac', onclick: () => gorevAyrinti(g),
      onkeydown: (o) => { // Alt+ok: sütun değiştir
        if (!o.altKey || (o.key !== 'ArrowLeft' && o.key !== 'ArrowRight')) return;
        const i = DURUMLAR.findIndex((x) => x[0] === g.durum) + (o.key === 'ArrowLeft' ? -1 : 1);
        if (DURUMLAR[i]) { o.preventDefault(); gorevTasi(g, DURUMLAR[i][0]).then(() => { const b = ed.pano.querySelector(`[data-id="${CSS.escape(String(g.id))}"] .st-gorev-ac`); if (b) b.focus(); }); }
      } },
      el('span', { class: 'st-gorev-baslik', text: g.baslik }),
      g.ust_id && P.gorevler.some((x) => x.id === g.ust_id) ? el('span', { class: 'st-gorev-meta', title: 'Üst görev: ' + P.gorevler.find((x) => x.id === g.ust_id).baslik, 'aria-label': 'Alt görev' }, ic('akis')) : null,
      n ? el('span', { class: 'st-gorev-meta', title: n + ' bağlı dosya', 'aria-label': n + ' bağlı dosya' }, ic('dosya'), String(n)) : null),
    simgeDugme('nokta3', g.baslik + ' için işlemler', { onclick: () => gorevMenu(g) }));
  li.addEventListener('dragstart', (o) => { P.surukle = g.id; o.dataTransfer.effectAllowed = 'move'; o.dataTransfer.setData('text/plain', String(g.id)); setTimeout(() => li.classList.add('st-suruklenen'), 0); });
  li.addEventListener('dragend', () => { P.surukle = null; li.classList.remove('st-suruklenen'); ed.pano.querySelectorAll('.st-isaret').forEach((x) => x.remove()); });
  return li;
}
function surukleKur(sutun, ul, d) {
  const satirlar = () => [...ul.querySelectorAll('.st-gorev:not(.st-suruklenen)')];
  const konum = (o) => { const r = satirlar(); const i = r.findIndex((x) => { const b = x.getBoundingClientRect(); return o.clientY < b.top + b.height / 2; }); return { r, i: i < 0 ? r.length : i }; };
  sutun.addEventListener('dragover', (o) => {
    if (P.surukle == null) return;
    o.preventDefault(); o.dataTransfer.dropEffect = 'move';
    const { r, i } = konum(o);
    ed.pano.querySelectorAll('.st-isaret').forEach((x) => { if (x.parentNode !== ul) x.remove(); });
    let m = ul.querySelector('.st-isaret'); if (!m) m = el('li', { class: 'st-isaret', 'aria-hidden': 'true' });
    ul.insertBefore(m, r[i] || null);
  });
  sutun.addEventListener('dragleave', (o) => { if (!sutun.contains(o.relatedTarget)) ul.querySelectorAll('.st-isaret').forEach((x) => x.remove()); });
  sutun.addEventListener('drop', (o) => {
    if (P.surukle == null) return;
    o.preventDefault();
    const { i } = konum(o), id = P.surukle; P.surukle = null;
    ul.querySelectorAll('.st-isaret').forEach((x) => x.remove());
    const g = P.gorevler.find((x) => idEs(x.id, id)); if (g) gorevTasi(g, d, i);
  });
}
/** g'yi durum sütununa, komşusuz sayılarak i. sıraya koyar (i yoksa sona). sira: komşuların ortalaması. */
async function gorevTasi(g, durum, i) {
  const komsu = siraliGorev(durum).filter((x) => x !== g);
  if (i == null || i > komsu.length) i = komsu.length;
  const on = komsu[i - 1], arka = komsu[i];
  const sira = on && arka ? (on.sira + arka.sira) / 2 : on ? on.sira + 1 : arka ? arka.sira - 1 : 1;
  if (g.durum === durum && g.sira === sira) return;
  const eski = { durum: g.durum, sira: g.sira };
  g.durum = durum; g.sira = sira; gorevYenile();
  try { const r = await api(gorevYolu(g), { metod: 'PATCH', govde: { durum, sira } }); if (r && r.id != null) Object.assign(g, r); }
  catch (e) { Object.assign(g, eski); gorevYenile(); toast(hataMetni(e)); }
  gorevYenile();
}
function ekleAc(d, ad, kap, dugme) {
  const i = el('input', { type: 'text', maxlength: '200', 'aria-label': ad + ' sütununa görev ekle', placeholder: 'Görev başlığı, Enter ile ekle', autocomplete: 'off' });
  dugme.hidden = true; kap.append(i); i.focus();
  let kapali = false; const kapat = () => { if (kapali) return; kapali = true; i.remove(); dugme.hidden = false; };
  let yolda = false;
  i.addEventListener('keydown', async (o) => {
    if (o.key === 'Escape') { o.preventDefault(); kapat(); }
    else if (o.key === 'Enter') {
      o.preventDefault(); const baslik = i.value.trim(); if (!baslik || yolda) return;
      yolda = true;
      try { const g = await api(gorevYolu(), { metod: 'POST', govde: { baslik, durum: d } }); P.gorevler.push(g); gorevYenile(d); }
      catch (e) { toast(hataMetni(e)); yolda = false; }
    }
  });
  i.addEventListener('blur', () => { if (!i.value.trim()) kapat(); });
}
async function gorevMenu(g) {
  const s = await menu(g.baslik, [...DURUMLAR.filter((x) => x[0] !== g.durum).map((x) => ({ ad: 'Taşı: ' + x[1], d: x[0] })), { ad: 'Ayrıntı' }, { ad: 'Sil', tehlike: true }]);
  if (!s) return;
  const t = DURUMLAR.find((x) => 'Taşı: ' + x[1] === s);
  if (t) gorevTasi(g, t[0]); else if (s === 'Ayrıntı') gorevAyrinti(g); else if (s === 'Sil') gorevSil(g);
}
/* görev ayrıntısı: orta pencerenin içinde sağdan açılır (telefonda alttan sayfa, tutamaçlı, ✕ yok). Panodaki kart ve diyagram düğümü aynı görevi açar. */
const gorevAyrinti = (g) => ayrintiAc(g.id);
const durumAdi = (d) => (DURUMLAR.find((x) => x[0] === d) || [0, d])[1];
let ayrintiSayac = 0, ayrintiTetik = null;
function ayrintiAc(id, tetik) {
  const g = P.gorevler.find((x) => idEs(x.id, id)); if (!g) return;
  ayrintiSayac++; ayrintiTetik = tetik || document.activeElement;
  P.secili = g.id; ayrintiCiz(g);
  const idi = ed.ayrinti.hidden;
  ed.ayrinti.classList.remove('st-cikis'); ed.ayrinti.style.transform = ''; ed.ayrinti.hidden = false; ed.ayrintiPerde.hidden = !telefon(); ed.kabuk.dataset.ayrinti = 'acik';
  if (idi) { ed.ayrinti.classList.remove('st-giris'); void ed.ayrinti.offsetWidth; ed.ayrinti.classList.add('st-giris'); }
  seciliIsaretle();
  if (!telefon()) setTimeout(() => { const b = ed.ayrinti.querySelector('h2'); if (b && !ed.ayrinti.hidden) b.focus({ preventScroll: true }); }, 0);
}
function ayrintiBitir() { ed.ayrinti.hidden = true; ed.ayrintiPerde.hidden = true; ed.ayrinti.classList.remove('st-cikis', 'st-suruk'); ed.ayrinti.style.transform = ''; ed.ayrinti.style.transition = ''; delete ed.kabuk.dataset.ayrinti; }
function ayrintiKapat(hemen) {
  if (!ed.ayrinti) return;
  const tetik = ayrintiTetik; ayrintiTetik = null;
  if (P) P.secili = null; seciliIsaretle();
  if (ed.ayrinti.hidden) return;
  const t = ++ayrintiSayac;
  if (hemen || azaltilmis()) ayrintiBitir();
  else { ed.ayrinti.classList.add('st-cikis'); setTimeout(() => { if (t === ayrintiSayac) ayrintiBitir(); }, telefon() ? 240 : 170); }
  if (tetik && tetik.isConnected && tetik.focus && !hemen) tetik.focus({ preventScroll: true });
}
function seciliIsaretle() {
  if (!ed.akisSahne || !P) return;
  for (const n of ed.akisSahne.querySelectorAll('.st-dugum[data-id]')) { const s = P.secili != null && n.dataset.id === String(P.secili); n.classList.toggle('st-sec', s); n.setAttribute('aria-selected', String(s)); }
}
function ayrintiCiz(g) {
  const harita = agacKur(P.gorevler).harita, d = harita.get(g.id);
  bosalt(ed.ayrinti);
  const baslik = el('input', { type: 'text', maxlength: '200', value: g.baslik, autocomplete: 'off', 'aria-label': 'Başlık' });
  const acik = el('textarea', { maxlength: '5000', rows: '4', placeholder: 'Açıklama (isteğe bağlı)', 'aria-label': 'Açıklama' }); acik.value = g.aciklama || '';
  baslik.addEventListener('change', () => { const b = baslik.value.trim(); if (!b) { baslik.value = g.baslik; return; } if (b !== g.baslik) alanKaydet(g, { baslik: b }); });
  acik.addEventListener('change', () => { if (acik.value !== (g.aciklama || '')) alanKaydet(g, { aciklama: acik.value }); });
  const durum = el('div', { class: 'st-secici', role: 'group', 'aria-label': 'Durum' }, DURUMLAR.map(([k, ad]) =>
    el('button', { type: 'button', 'aria-pressed': String(g.durum === k), onclick: () => { if (g.durum !== k) alanKaydet(g, { durum: k, sira: g.sira }); } }, ad)));   // sıra korunur: düğüm yerinden oynamaz
  const ust = el('select', { 'aria-label': 'Üst görev', onchange: () => gorevTasiUst(g, ust.value || null) },
    el('option', { value: '', text: 'Hedef (en üst)' }), ...uygunUstler(harita, d).map((x) => el('option', { value: x.id, text: ' '.repeat((x.derinlik - 1) * 2) + x.g.baslik })));
  ust.value = g.ust_id || '';
  const dosyalar = el('div', { class: 'st-bagli-cipler' });
  (g.dosyalar || []).forEach((y) => dosyalar.append(el('span', { class: 'st-dcip' },
    el('button', { type: 'button', class: 'st-dcip-ac', title: y + ' sekmesini aç', onclick: () => { if (dar()) sohbetAyarla(false); dosyaAc(y); } }, ic('dosya'), el('span', { class: 'st-ad', text: y })),
    simgeDugme('kapat', y + ' bağını kaldır', { onclick: () => alanKaydet(g, { dosyalar: g.dosyalar.filter((x) => x !== y) }) }))));
  if (!(g.dosyalar || []).length) dosyalar.append(el('p', { class: 'st-not', text: 'Bağlı dosya yok.' }));
  const bagla = async () => {
    const aday = P.dosyalar.map((x) => x.yol).filter((y) => !(g.dosyalar || []).includes(y)).sort((a, b) => a.localeCompare(b, 'tr'));
    if (!aday.length) return toast('Bağlanacak başka dosya yok.');
    if ((g.dosyalar || []).length >= 20) return toast('Bir göreve en çok 20 dosya bağlanır.');
    const y = await menu('Dosya bağla', aday.map((x) => ({ ad: x })));
    if (y) alanKaydet(g, { dosyalar: [...(g.dosyalar || []), y] });
  };
  ed.ayrinti.append(
    el('div', { class: 'st-ayrinti-tut', 'aria-hidden': 'true' }, el('span')),
    el('div', { class: 'st-ayrinti-ust' }, el('h2', { text: 'Görev', tabindex: '-1' }), simgeDugme('kapat', 'Ayrıntıyı kapat', { class: 'st-ayrinti-kapat', onclick: () => ayrintiKapat() })),
    el('div', { class: 'st-ayrinti-govde' },
      el('label', { class: 'st-etiket' }, 'Başlık', baslik),
      el('label', { class: 'st-etiket' }, 'Açıklama', acik),
      el('div', { class: 'st-etiket' }, 'Durum', durum),
      adimBolumu(g),
      el('label', { class: 'st-etiket' }, 'Üst görev', ust),
      el('div', { class: 'st-etiket' }, 'Bağlı dosyalar', dosyalar, el('button', { type: 'button', class: 'st-dugme st-ekle-dosya', text: '+ Dosya bağla', onclick: bagla }))),
    el('div', { class: 'st-ayrinti-alt' }, el('button', { type: 'button', class: 'st-dugme st-tehlike', text: 'Sil', onclick: () => gorevSil(g) }),
      d && d.derinlik < EN_DERIN ? el('button', { type: 'button', class: 'st-dugme st-ana-dugme', onclick: () => altGorevEkle(g.id) }, ic('arti'), 'Alt görev ekle') : null));
}
/** Ayrıntı açıkken ve yazı alanında yazılmıyorsa formu güncel veriden yeniden çizer; görev yoksa kapatır. */
function ayrintiYenile() {
  if (!ed.ayrinti || ed.ayrinti.hidden || P.secili == null) return;
  const g = P.gorevler.find((x) => idEs(x.id, P.secili)); if (!g) return ayrintiKapat(true);
  const a = document.activeElement; if (a && ed.ayrinti.contains(a) && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return;
  const kay = ed.ayrinti.querySelector('.st-ayrinti-govde'); const ust = kay ? kay.scrollTop : 0; ayrintiCiz(g); const k2 = ed.ayrinti.querySelector('.st-ayrinti-govde'); if (k2) k2.scrollTop = ust;
}
function gorevYenile(ekleDurum) {
  if (!P) return;
  akisDugmeleriYaz();
  if (P.sekme === 'gorev') panoYaz(ekleDurum); else ed.panoSayi.textContent = P.gorevler.length + ' görev';
  if (P.sekme === 'akis') akisYaz();
  ayrintiYenile();
}
const ustHata = (e) => (e instanceof ApiHata && e.govde && ['derinlik', 'dongu', 'gecersiz_ust'].includes(e.govde.neden) ? NEDENLER[e.govde.neden] : hataMetni(e));
/** Görev alanını kaydeder: önce ekranda değişir, sunucu reddederse geri döner. */
async function alanKaydet(g, kismi) {
  const eski = {}; for (const k of Object.keys(kismi)) eski[k] = g[k];
  Object.assign(g, kismi); gorevYenile();
  try { const r = await api(gorevYolu(g), { metod: 'PATCH', govde: kismi }); if (r && r.id != null && P) Object.assign(g, r); }
  catch (e) { Object.assign(g, eski); toast(hataMetni(e)); }
  gorevYenile();
}
async function gorevTasiUst(g, ustId) {
  if ((g.ust_id || null) === (ustId || null)) return;
  const eski = g.ust_id || null; g.ust_id = ustId; gorevYenile();
  try { const r = await api(gorevYolu(g), { metod: 'PATCH', govde: { ust_id: ustId } }); if (r && r.id != null && P) Object.assign(g, r); }
  catch (e) { g.ust_id = eski; toast(ustHata(e)); }
  gorevYenile();
}
async function altGorevEkle(ustId) {
  const ust = ustId === '#hedef' ? null : P.gorevler.find((x) => idEs(x.id, ustId));
  const baslik = await sor('Alt görev ekle', '', ust ? `"${ust.baslik}" görevinin altına` : 'Hedefin altına'); if (!baslik) return;
  try { const g = await api(gorevYolu(), { metod: 'POST', govde: { baslik, ...(ust ? { ust_id: ust.id } : {}) } }); P.gorevler.push(g); gorevYenile(); }
  catch (e) { toast(ustHata(e)); }
}
async function gorevSil(g) {
  const alt = (agacKur(P.gorevler).harita.get(g.id) || { cocuk: [] }).cocuk.length;
  if (!(await onay('Görevi sil', `"${g.baslik}" silinir.` + (alt ? ' Alt görevleri de silinir.' : '')))) return false;
  try {
    await api(gorevYolu(g), { metod: 'DELETE' });
    const d = agacKur(P.gorevler).harita.get(g.id), gidecek = new Set(d ? altAgac(d).map((x) => x.id) : [g.id]);
    P.gorevler = P.gorevler.filter((x) => !gidecek.has(x.id));
    if (P.secili != null && gidecek.has(P.secili)) ayrintiKapat();
    gorevYenile(); return true;
  } catch (e) { toast(hataMetni(e)); return false; }
}
/* telefon: alttan sayfa parmağı izler; tutamaçtan ya da içerik en üstteyken aşağı çekince kapanır, bırakınca yolu o anki konumdan tamamlar */
function ayrintiSurukle() {
  let s = null; const a = ed.ayrinti;
  a.addEventListener('touchstart', (o) => { if (!telefon()) return; const t = o.touches[0]; s = { x: t.clientX, y: t.clientY, z: Date.now(), on: false, dy: 0, tut: !!o.target.closest('.st-ayrinti-tut, .st-ayrinti-ust') }; }, { passive: true });
  a.addEventListener('touchmove', (o) => {
    if (!s) return; const t = o.touches[0], dy = t.clientY - s.y, dx = t.clientX - s.x;
    if (!s.on) {
      if (Math.abs(dy) < 8 && Math.abs(dx) < 8) return;
      const kay = a.querySelector('.st-ayrinti-govde');
      if (dy <= 0 || Math.abs(dx) > dy || (kay && kay.scrollTop > 0 && !s.tut)) { s = null; return; }
      s.on = true; a.classList.add('st-suruk');
    }
    o.preventDefault(); s.dy = Math.max(0, dy); a.style.transform = `translateY(${s.dy}px)`; ed.ayrintiPerde.style.opacity = String(Math.max(0, 1 - s.dy / a.offsetHeight));
  }, { passive: false });
  const birak = () => {
    if (!s || !s.on) { s = null; return; }
    const hiz = s.dy / Math.max(1, Date.now() - s.z), kapan = s.dy > a.offsetHeight * 0.3 || hiz > 0.5; s = null;
    a.classList.remove('st-suruk');
    if (kapan) {
      const t = ++ayrintiSayac; if (P) P.secili = null; seciliIsaretle();
      a.style.transition = 'transform 300ms var(--m3-yavaslayan)'; a.style.transform = `translateY(${a.offsetHeight}px)`; ed.ayrintiPerde.style.transition = 'opacity 300ms linear'; ed.ayrintiPerde.style.opacity = '0';
      setTimeout(() => { if (t === ayrintiSayac) { ayrintiBitir(); ed.ayrintiPerde.style.opacity = ''; ed.ayrintiPerde.style.transition = ''; } }, 300);
    } else { a.style.transition = 'transform var(--sure-yay) var(--yay)'; a.style.transform = ''; ed.ayrintiPerde.style.opacity = ''; setTimeout(() => { a.style.transition = ''; }, 650); }
  };
  a.addEventListener('touchend', birak); a.addEventListener('touchcancel', birak);
}

/* ---------- İş akışı diyagramı (§17): Hedef düğümü + görev ağacı, kendi SVG/DOM kodumuz ---------- */
const NS = 'http://www.w3.org/2000/svg';
const svgEl = (ad, o = {}) => { const e = document.createElementNS(NS, ad); for (const [k, v] of Object.entries(o)) e.setAttribute(k, v); return e; };
function durumIkonu(d, degisti) {
  const v = svgEl('svg', { viewBox: '0 0 20 20', class: 'st-di st-di-' + d + (degisti ? ' st-ikon-degisti' : ''), 'aria-hidden': 'true' });
  if (d === 'bitti') v.append(svgEl('circle', { cx: 10, cy: 10, r: 8, class: 'st-di-dolu' }), svgEl('path', { d: 'm6.2 10.3 2.7 2.7 4.9-5.6', class: 'st-di-tik' }));
  else { v.append(svgEl('circle', { cx: 10, cy: 10, r: 7.5, class: 'st-di-halka' })); if (d === 'yapiliyor') v.append(svgEl('path', { d: 'M10 2.5a7.5 7.5 0 0 1 0 15z', class: 'st-di-yarim' })); }
  return v;
}
const onizlemeSayi = (l) => l.reduce((t, x) => t + 1 + onizlemeSayi(x.alt || []), 0);
function akisYaz() {
  if (!P || !ed.akisSahne) return;
  const { kokler, harita } = agacKur(P.gorevler), on = P.onizleme ? onizlemeKur(P.onizleme, 1, 'o' + (P.onizlemeNo || 0) + '_') : [];
  P.harita = harita;
  let L = P.yerles = yerlestir(kokler, on);
  const bosAlan = ed.akisKaydir.clientWidth - (P.plan && !ed.akisGovde.querySelector('.st-plan-agac') ? 240 : 0);
  if (bosAlan > 0 && L.gen * 0.8 > bosAlan && kokler.every((k) => !k.cocuk.length) && on.every((k) => !k.cocuk.length) && kokler.length + on.length >= 3) L = P.yerles = yerlestir(kokler, on, true);
  if ((!P.sigdirildi || (P.ilkKaydir && P.onizleme)) && P.gorevYuklu && ed.akisKaydir.clientWidth > 0) { P.sigdirildi = true; if (!telefon() && L.gen > ed.akisKaydir.clientWidth - (P.plan && !ed.akisGovde.querySelector('.st-plan-agac') ? 240 : 0)) { const bos = ed.akisKaydir.clientWidth - (P.plan && !ed.akisGovde.querySelector('.st-plan-agac') ? 240 : 0); P.zoom = Math.max(0.6, Math.floor(((bos - 8) / L.gen) * 10) / 10); } P.ilkKaydir = true; }   // ilk çizimde geniş ağaç sığdırılır (telefonda okunaklı kalır, Hedef ortalanır)
  const z = P.zoom;
  const aktif = document.activeElement, odakId = aktif && ed.akisSahne.contains(aktif) && aktif.dataset ? aktif.dataset.id : null;
  bosalt(ed.akisSahne);
  ed.akisIc.style.width = L.gen * z + 'px'; ed.akisIc.style.height = L.yuk * z + 'px';
  Object.assign(ed.akisSahne.style, { width: L.gen + 'px', height: L.yuk + 'px', transform: `scale(${z})` });
  ed.zoomYuz.textContent = Math.round(z * 100) + '%';
  const svg = svgEl('svg', { class: 'st-bag-svg' + (P.baglarCizildi ? '' : ' st-bag-gir'), width: L.gen, height: L.yuk, viewBox: `0 0 ${L.gen} ${L.yuk}`, 'aria-hidden': 'true' });
  const isaret = svgEl('marker', { id: 'st-ok', viewBox: '0 0 10 10', refX: 8, refY: 5, markerWidth: 8, markerHeight: 8, orient: 'auto' }); isaret.append(svgEl('path', { d: 'M1 1.5 8.5 5 1 8.5z', class: 'st-bag-ok' }));
  svg.append(svgEl('defs'), ...L.baglar.map((b) => svgEl('path', { d: bagYolu(b), class: 'st-bag' + (b.onizleme ? ' st-bag-onizleme' : ''), 'marker-end': 'url(#st-ok)' })));
  svg.firstChild.append(isaret); ed.akisSahne.append(svg);
  P.yerle = new Map(L.dugumler.map((n) => [n.d.id, n]));
  if (!P.yerle.has(P.odak)) P.odak = '#hedef';
  let yeni = 0;
  for (const n of L.dugumler) {
    const kap = dugumKur(n);
    if (!P.cizilen.has(n.d.id)) { P.cizilen.add(n.d.id); kap.classList.add('st-giris'); kap.style.setProperty('--i', String(yeni < 8 ? yeni : 0)); yeni++; }
    ed.akisSahne.append(kap);
  }
  P.baglarCizildi = true;
  P.durumOnce = new Map(P.gorevler.map((g) => [g.id, g.durum]));
  if (P.gorevYuklu && !L.dugumler.some((n) => !n.d.hedef)) ed.akisSahne.append(el('p', { class: 'st-akis-bos', style: `left:${L.dugumler[0].x}px;top:${L.dugumler[0].y + L.dugumler[0].h + 20}px;width:${L.dugumler[0].w}px`,
    text: P.hedef ? 'Henüz görev yok. "Planla" ile Kaan sorular sorup plan kursun ya da + ile kendin ekle.' : 'Önce hedefini yaz; sonra "Planla" ile Kaan onu planlayıp görevlere bölebilir.' }));
  onizlemeCubuguYaz(); planAgaciYaz();
  if (P.hedefDuzenle) hedefEditoruKur();
  if (odakId) odakla(odakId, true);
  seciliIsaretle();
  if (P.ilkKaydir) { P.ilkKaydir = false; const h = L.dugumler[0]; ed.akisKaydir.scrollLeft = Math.max(0, (h.x + h.w / 2) * z - ed.akisKaydir.clientWidth / 2); }
}
function dugumKur(n) {
  const d = n.d, hedef = !!d.hedef, g = d.g;
  const kap = el('div', { class: 'st-dugum-kap' + (d.onizleme ? ' st-onizleme' : '') + (hedef ? ' st-hedef-kap' : ''), role: 'none', style: `left:${n.x}px;top:${n.y}px;width:${n.w}px;height:${n.h}px` });
  const odak = P.odak === d.id ? '0' : '-1', kardesler = n.ust ? n.ust.d.cocuk : [];
  const ortak = { tabindex: odak, 'data-id': d.id, onfocus: () => { P.odak = d.id; for (const x of ed.akisSahne.querySelectorAll('.st-dugum[tabindex="0"]')) if (x.dataset.id !== d.id) x.tabIndex = -1; ed.akisSahne.querySelector(`[data-id="${CSS.escape(d.id)}"]`).tabIndex = 0; } };
  if (hedef) {
    const hedefMetin = P.hedef || (P.plan && P.plan.hedef) || '', bos = !hedefMetin;   // plan önizlenirken Kaan'ın kurduğu hedef görünür
    kap.append(el('div', { ...ortak, class: 'st-dugum st-hedef-dugum' + (bos ? ' st-bos-hedef' : ''), role: 'treeitem', 'aria-level': '1', 'aria-expanded': d.cocuk.length ? 'true' : null, 'aria-selected': 'false',
      'aria-label': bos ? 'Hedef: henüz yazılmadı. Yazmak için Enter' : `Hedef: ${hedefMetin}. Düzenlemek için Enter`, onclick: () => hedefDuzenle() },
      el('span', { class: 'st-hedef-etiket', text: 'Hedef' }),
      bos ? el('span', { class: 'st-hedef-cagri', text: 'Hedefini yaz' }) : el('span', { class: 'st-hedef-metin', text: hedefMetin }),
      P.kosu ? el('span', { class: 'st-kosu-durum', role: 'status' }, el('span', { class: 'st-nokta', 'aria-hidden': 'true' }), `Çalışıyor · ${ilerleme(P).biten}/${ilerleme(P).toplam}`) : null,
      bos ? el('span', { class: 'st-not', text: 'Ne yapmak istediğini yaz, Kaan görevlere bölsün.' }) : null));
    const gorevVar = P.gorevler.length > 0, mesgul = !!P.planYolda;
    kap.append(el('div', { class: 'st-hedef-eylem' },
      !gorevVar && !(P.onizleme && P.plan) ? el('button', { type: 'button', class: 'st-dugme st-tonal st-planla', disabled: mesgul || P.onizleme || null, onclick: (o) => { o.stopPropagation(); planlaBaslat(P.hedef, 'hedef'); } }, ic('duzenle'), P.planYolda ? 'Planlanıyor…' : 'Planla') : null,
      gorevVar && (P.kosu || P.gorevler.some(gorevCalisabilir)) ? el('button', { type: 'button', class: 'st-dugme st-ana-dugme st-kosu-dugme', disabled: (!P.kosu && mesgul) || null, 'data-kosu': P.kosu ? '1' : null,
        onclick: (o) => { o.stopPropagation(); if (P.kosu) kosuDurdur(); else akisCalistir(); } }, ic(P.kosu ? 'dur' : 'oynat'), P.kosu ? 'Durdur' : 'Akışı çalıştır') : null,
      el('button', { type: 'button', class: 'st-dugme st-yalin', 'aria-label': 'Hedefin altına görev ekle', onclick: (o) => { o.stopPropagation(); altGorevEkle('#hedef'); } }, ic('arti'), 'Görev')));
    return kap;
  }
  const durum = g.durum, nf = (g.dosyalar || []).length, once = P.durumOnce.get(d.id), etiket = turEtiketi(g), calisma = d.onizleme ? null : g.calisma;
  const oge = el('div', { ...ortak, class: 'st-dugum', role: 'treeitem', 'aria-level': String(d.derinlik + 1), 'aria-posinset': String(kardesler.indexOf(d) + 1), 'aria-setsize': String(kardesler.length),
    'aria-expanded': d.cocuk.length ? 'true' : null, 'aria-selected': 'false', 'data-durum': durum, 'data-calisma': calisma && calisma !== 'bekliyor' ? calisma : null,
    'aria-label': d.onizleme ? `Önizleme: ${g.baslik}${etiket ? '. ' + etiket.metin : ''}` : `${g.baslik}. ${calismaAdi(g)}.${etiket ? ' ' + etiket.metin + '.' : ''}${nf ? ` ${nf} bağlı dosya.` : ''}` },
    durumIkonu(durum, !d.onizleme && once != null && once !== durum),
    el('span', { class: 'st-dugum-ic' }, el('span', { class: 'st-dugum-baslik', text: g.baslik }), etiket ? etiket.dugum : null),
    nf ? el('span', { class: 'st-dugum-meta', title: nf + ' bağlı dosya' }, ic('dosya'), String(nf)) : null,
    calisma === 'calisiyor' ? el('span', { class: 'st-dugum-ilerleme', 'aria-hidden': 'true' }) : null);
  if (!d.onizleme) {
    oge.addEventListener('click', () => ayrintiAc(d.id, oge));
    if (matchMedia('(pointer: fine)').matches) {
      oge.draggable = true;
      oge.addEventListener('dragstart', (o) => {
        P.sur = d.id; P.gecerli = new Set(['#hedef', ...uygunUstler(P.harita, P.harita.get(d.id)).map((x) => x.id)]); o.dataTransfer.effectAllowed = 'move'; o.dataTransfer.setData('text/plain', d.id);
        setTimeout(() => ed.akisSahne.classList.add('st-suruklu'), 0); kap.classList.add('st-suruklenen');
      });
      oge.addEventListener('dragend', () => { P.sur = null; ed.akisSahne.classList.remove('st-suruklu'); for (const x of ed.akisSahne.querySelectorAll('.st-suruklenen,.st-hedefli')) x.classList.remove('st-suruklenen', 'st-hedefli'); });
    }
  }
  hedefOlarak(oge, d.id);
  kap.append(oge);
  if (!d.onizleme && g.calisma === 'izin_bekliyor') kap.append(el('button', { type: 'button', class: 'st-dugum-rozet', onclick: (o) => { o.stopPropagation(); izinKartinaGit(g.id); } }, ic('kilit'), 'İzin bekliyor'));
  else if (!d.onizleme && g.calisma === 'hata') kap.append(el('button', { type: 'button', class: 'st-dugum-rozet st-rozet-hata', onclick: (o) => { o.stopPropagation(); ayrintiAc(d.id, oge); } }, 'Hata · yeniden dene'));
  if (!d.onizleme && d.derinlik < EN_DERIN) kap.append(el('button', { type: 'button', class: 'st-dugum-arti', 'aria-label': `${g.baslik} altına görev ekle`, title: 'Alt görev ekle', onclick: (o) => { o.stopPropagation(); altGorevEkle(d.id); } }, el('span', {}, ic('arti'))));
  return kap;
}
/** Düğümü sürükleme hedefi yapar (bırakınca üst görev değişir). */
function hedefOlarak(oge, id) {
  oge.addEventListener('dragover', (o) => { if (P.sur == null || !P.gecerli.has(id) || id === P.sur) return; o.preventDefault(); o.dataTransfer.dropEffect = 'move'; oge.classList.add('st-hedefli'); });
  oge.addEventListener('dragleave', () => oge.classList.remove('st-hedefli'));
  oge.addEventListener('drop', (o) => {
    if (P.sur == null || !P.gecerli.has(id)) return;
    o.preventDefault(); oge.classList.remove('st-hedefli');
    const g = P.gorevler.find((x) => idEs(x.id, P.sur)); P.sur = null; if (g) gorevTasiUst(g, id === '#hedef' ? null : id);
  });
}
function odakla(id, sessiz) {
  const e = ed.akisSahne && ed.akisSahne.querySelector(`[data-id="${CSS.escape(id)}"]`); if (!e) return;
  e.focus({ preventScroll: true }); if (!sessiz && e.scrollIntoView) e.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}
/** Klavye: oklar ağaçta gezer (↑ üst, ↓ ilk alt, ←/→ kardeş), Enter ayrıntıyı açar (Hedef'te düzenler), Home Hedef'e döner. */
function akisTus(o) {
  const oge = o.target.closest && o.target.closest('[role=treeitem]'); if (!oge || o.target.closest('textarea,input,button')) return;
  const n = P.yerle && P.yerle.get(oge.dataset.id); if (!n) return;
  const git = (d) => { const h = d && P.yerle.get(d.id); if (h) { o.preventDefault(); odakla(h.d.id); } };
  const kardesler = n.ust ? n.ust.d.cocuk : [], i = kardesler.indexOf(n.d);
  if (o.key === 'ArrowUp') git(n.ust && n.ust.d); else if (o.key === 'ArrowDown') git(n.d.cocuk[0]);
  else if (o.key === 'ArrowLeft') git(kardesler[i - 1]); else if (o.key === 'ArrowRight') git(kardesler[i + 1]);
  else if (o.key === 'Home') git(P.yerle.get('#hedef').d);
  else if ((o.key === 'Enter' || o.key === ' ') && !n.d.onizleme) { o.preventDefault(); if (n.d.hedef) hedefDuzenle(); else ayrintiAc(n.d.id, oge); }
}
function zoomYap(f) { if (!P) return; P.zoom = Math.min(1.6, Math.max(0.4, Math.round((P.zoom + f) * 10) / 10)); akisYaz(); }
function zoomSigdir() { if (!P || !P.yerles) return; P.zoom = Math.min(1, Math.max(0.4, Math.floor(((ed.akisKaydir.clientWidth - 8) / P.yerles.gen) * 10) / 10)); akisYaz(); ed.akisKaydir.scrollLeft = 0; }

/* hedef: yerinde düzenlenir */
function hedefDuzenle() { if (!P) return; P.hedefDuzenle = true; P.hedefTaslak = P.hedef; akisYaz(); }
function hedefEditoruKur() {
  const kap = ed.akisSahne.querySelector('.st-hedef-kap'); if (!kap) return;
  const ta = el('textarea', { class: 'st-hedef-giris', maxlength: '500', rows: '3', 'aria-label': 'Hedef', placeholder: 'Ne yapmak istiyorsun? Örnek: Kişisel web sitesi kur' }); ta.value = P.hedefTaslak ?? P.hedef;
  const bitir = async (kaydet_) => {
    if (!P || !P.hedefDuzenle) return; const v = ta.value.trim(); P.hedefDuzenle = false; P.hedefTaslak = null;
    if (kaydet_ && v !== P.hedef) await hedefKaydet(v); else akisYaz();
    odakla('#hedef', true);
  };
  ta.addEventListener('input', () => { P.hedefTaslak = ta.value; });
  ta.addEventListener('keydown', (o) => { if (o.key === 'Escape') { o.preventDefault(); o.stopPropagation(); bitir(false); } else if (o.key === 'Enter' && (o.ctrlKey || o.metaKey)) { o.preventDefault(); bitir(true); } });
  const ed_ = el('div', { class: 'st-hedef-duzen' }, ta, el('div', { class: 'st-hedef-eylem st-hedef-duzen-eylem' },
    el('button', { type: 'button', class: 'st-dugme st-yalin', text: 'Vazgeç', onclick: () => bitir(false) }), el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Kaydet', onclick: () => bitir(true) })));
  kap.append(ed_); setTimeout(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); }, 0);
}
async function hedefKaydet(v) {
  const eski = P.hedef; P.hedef = v; akisYaz();
  try {
    const r = await api(projeYolu(P.id), { metod: 'PATCH', govde: { hedef: v } });
    P.hedef = r.hedef != null ? r.hedef : v;
    const b = projeListe.find((x) => idEs(x.id, P.id)); if (b) b.hedef = P.hedef;
  } catch (e) { P.hedef = eski; toast(hataMetni(e)); }
  akisYaz();
}

/* Akış kurma tek yoldan: Planla (sorular → plan → onay → çalıştır). Plan önizlemesi kullanıcı onaylayınca eklenir. */
function akisDugmeleriYaz() {
  const mesgul = !!(P && (P.planYolda || P.kosu));
  if (ed.k && ed.k.planDugme) {
    ed.k.planDugme.disabled = mesgul; ed.k.planDugme.lastChild.textContent = P && P.planYolda ? 'Planlanıyor…' : 'Planla';
    const kosuyor = !!(P && P.kosu); ed.k.kosuDugme.disabled = !kosuyor && (mesgul || !P.gorevler.some(gorevCalisabilir)); ed.k.kosuDugme.lastChild.textContent = kosuyor ? 'Durdur' : 'Akışı çalıştır';
    ed.k.kosuDugme.replaceChild(ic(kosuyor ? 'dur' : 'oynat'), ed.k.kosuDugme.firstChild);
  }
}
function onizlemeCubuguYaz() {
  const c = ed.akisCubuk; if (!P.onizleme) { c.hidden = true; bosalt(c); return; }
  const yeni = c.hidden; bosalt(c);
  const plan = !!P.plan;
  c.append(el('p', { class: 'st-onizleme-metin', text: plan ? `Kaan ${onizlemeSayi(P.onizleme)} adımlık bir plan kurdu. Kesik çizgili düğümler henüz eklenmedi; dosyalar adım çalışınca oluşur.` : `Kaan ${onizlemeSayi(P.onizleme)} görevlik bir akış önerdi. Kesik çizgili düğümler henüz eklenmedi.` }),
    el('div', { class: 'st-onizleme-dugmeler' }, el('button', { type: 'button', class: 'st-dugme', text: 'Vazgeç', disabled: P.ekleniyor || null, onclick: onizlemeVazgec }),
      el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: P.ekleniyor ? 'Ekleniyor…' : plan ? 'Planı onayla' : 'Ekle', disabled: P.ekleniyor || null, onclick: onizlemeEkle })));
  c.hidden = false; if (yeni) { c.classList.remove('st-giris'); void c.offsetWidth; c.classList.add('st-giris'); }
}
function onizlemeVazgec() { P.onizleme = null; P.plan = null; akisYaz(); akisDugmeleriYaz(); }
async function onizlemeEkle() {
  const p = P; if (!p.onizleme || p.ekleniyor) return;
  p.ekleniyor = true; akisYaz();
  try {
    const plan = p.plan, r = plan ? await api(projeYolu(p.id, '/plan-uygula'), { metod: 'POST', govde: { plan: { hedef: plan.hedef, tur: plan.tur, gorevler: plan.gorevler } } })
      : await api(gorevYolu() + '/toplu', { metod: 'POST', govde: { gorevler: p.onizleme } });
    if (P !== p) return;
    p.gorevler.push(...(r.gorevler || [])); p.onizleme = null; p.plan = null; p.ilkKaydir = true; p.sigdirildi = false; p.zoom = 1;
    if (plan) {
      p.hedef = r.hedef || p.hedef; const b = projeListe.find((x) => idEs(x.id, p.id)); if (b) b.hedef = p.hedef;
      toast(`Plan onaylandı: ${(r.gorevler || []).length} adım`);
      const veri = planVerisi(p.hedef, plan.gorevler);
      mesajEkle(planKarti(veri, true)); eskiPlanlariKapat();
      kaydetSira(p, 'kaan', 'plan', planMetni(veri), veri);
    } else toast(`${(r.gorevler || []).length} görev eklendi`);
  } catch (e) { toast(hataMetni(e)); }
  p.ekleniyor = false; if (P === p) gorevYenile();
}

/* ---------- kaynaklar: tıklayınca dosya tuvalde o satırda açılır ---------- */
/** Cevap metni: bilinen kaynaklardaki [n] işaretleri tıklanabilir düğme olur (DOM, innerHTML yok). */
function cevapDugumleri(metin, kaynaklar) {
  const harita = new Map(kaynaklar.map((k) => [Number(k.no), k])), cikti = []; let son = 0;
  for (const m of metin.matchAll(/\[(\d{1,3})\]/g)) {
    const k = harita.get(Number(m[1])); if (!k) continue;
    cikti.push(metin.slice(son, m.index), el('button', { type: 'button', class: 'st-kaynak-no', text: m[0], 'aria-label': `Kaynak ${m[1]}: ${k.yol}`, onclick: () => kaynakAc(k) }));
    son = m.index + m[0].length;
  }
  cikti.push(metin.slice(son)); return cikti;
}
const kaynakYazi = (k) => `[${k.no}] ${k.yol} · ${k.bas_satir === k.son_satir ? k.bas_satir : k.bas_satir + '–' + k.son_satir}`;
async function kaynakAc(k) {
  if (dar()) sohbetAyarla(false);
  await dosyaAc(k.yol);
  if (P.yol === k.yol) satirVurgula(Number(k.bas_satir) || 1, Number(k.son_satir) || 0);
}
function satirVurgula(bas, son) {
  const toplam = ed.ta.value.split('\n').length, lh = parseFloat(getComputedStyle(ed.ta).lineHeight) || 20;
  bas = Math.min(Math.max(1, bas), toplam); son = Math.min(Math.max(bas, son), toplam);
  ed.ta.scrollTop = Math.max(0, (bas - 1) * lh - ed.ta.clientHeight / 3); ed.no.scrollTop = ed.ta.scrollTop;
  if (ed.vurgu) ed.vurgu.remove();
  const v = ed.vurgu = el('div', { class: 'st-vurgu-satir', 'aria-hidden': 'true', style: `top:${12 + (bas - 1) * lh - ed.ta.scrollTop}px;height:${(son - bas + 1) * lh}px` });
  ed.duzen.append(v);
  const kaldir = () => { v.remove(); ed.ta.removeEventListener('scroll', kaldir); };
  setTimeout(() => ed.ta.addEventListener('scroll', kaldir), 150); setTimeout(kaldir, 2200);
}

/* ---------- model seçici (§16) ---------- */
const KATALOG0 = { modeller: [
  { kimlik: 'otomatik', ad: 'Otomatik', aciklama: 'Kodda KaanQ, metinde Kaan yazar', guclu: 'her iş' },
  { kimlik: 'kaan', ad: 'Kaan 0.4', aciklama: 'Sıfırdan eğitilen Türkçe modelimiz', guclu: 'yazı ve sohbet', carpan: 3 },
  { kimlik: 'kaan-0.3.3', ad: 'Kaan 0.3.3', aciklama: 'Önceki sürüm, daha hızlı', guclu: 'hızlı, kısa işler', carpan: 1 },
  { kimlik: 'kaanq-1', ad: 'KaanQ', aciklama: 'Daha akıcı sohbet; kullanımı daha hızlı harcar', guclu: 'kod ve akıcı sohbet', carpan: 10 },
  { kimlik: 'ceren', ad: 'Ceren', aciklama: 'Görsel üreten model', yakinda: true }],
  efor: { varsayilan: 2, en_fazla: 2, secenekler: [{ deger: 1, ad: 'Hızlı', aciklama: 'Soru sormaz, kısa plan kurar' }, { deger: 2, ad: 'Dengeli', aciklama: 'En çok 2 soru sorar' },
    { deger: 3, ad: 'Derin', aciklama: 'Sorular, plan ve her adımda öz-kontrol' }, { deger: 4, ad: 'En derin', aciklama: "Öz-kontrol ve KaanQ'nun biçim denetimi" }] } };
const modelAdi = (id) => { const m = ((katalog || KATALOG0).modeller.find((x) => x.kimlik === id)); return m ? m.ad : String(id); };
const sayiYaz = (n) => (n >= 1000 ? (n / 1000).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + ' bin' : String(n));
const carpanYaz = (c) => (c <= 1 ? 'kullanımı en az harcar' : `kullanımı ${c} kat harcar`);
async function secimKaydet(kismi) {
  const eski = secim; secim = { ...secim, ...kismi };
  if (ed.k) modelYaz(ed.k);
  if (!P) return true;   // açılışta: ilk mesajla açılan projeye gider
  try {
    const r = await api(projeYolu(P.id), { metod: 'PATCH', govde: kismi });
    P.model = r.model; P.efor = r.efor;
    const b = projeListe.find((x) => idEs(x.id, P.id)); if (b) { b.model = r.model; b.efor = r.efor; }
    return true;
  } catch (e) { secim = eski; if (ed.k) modelYaz(ed.k); toast(hataMetni(e)); return false; }
}
/** Telefonda alttan yaylı sayfa (tutamaçlı, ✕ yok, aşağı çekince kapanır); masaüstünde tetikleyicinin hemen üstünde (yer yoksa altında) açılan popover. */
function modelPaneli(tetik) {
  const kat = katalog || KATALOG0, kucuk = matchMedia('(max-width: 639.98px)').matches;
  const en = kat.efor.en_fazla, etkinEfor = () => (secim.efor != null ? Math.min(secim.efor, en) : kat.efor.varsayilan);
  const d = el('dialog', { class: 'st-dialog st-mp', 'aria-label': 'Model seç' });
  const kartlar = kat.modeller.map((m) => el('button', { type: 'button', class: 'st-mkart', role: 'radio', 'aria-checked': String(m.kimlik === secim.model), disabled: m.yakinda || null, 'data-kimlik': m.kimlik,
    onclick: async () => { if (m.kimlik === secim.model) return kapat(); if (await secimKaydet({ model: m.kimlik })) { isaret(); setTimeout(kapat, 220); } } },
    el('span', { class: 'st-mkart-ust' }, el('span', { class: 'st-mkart-ad', text: m.ad }),
      m.yakinda ? el('span', { class: 'st-mkart-yakinda', text: 'Yakında' }) : el('span', { class: 'st-mkart-isaret', 'aria-hidden': 'true' }, ic('onay'))),
    el('span', { class: 'st-mkart-acik', text: m.aciklama }),
    m.yakinda ? null : el('span', { class: 'st-mkart-meta' },
      m.guclu ? el('span', { class: 'st-mkart-cip', text: m.guclu }) : null,
      m.baglam_token ? el('span', { text: `Bağlam ${sayiYaz(m.baglam_token)}` }) : null,
      m.carpan ? el('span', { text: carpanYaz(m.carpan) }) : null)));
  const isaret = () => kartlar.forEach((k) => k.setAttribute('aria-checked', String(k.dataset.kimlik === secim.model)));
  const dilimler = kat.efor.secenekler.map((s) => el('button', { type: 'button', class: 'st-efor' + (s.deger > en ? ' st-kilit' : ''), role: 'radio', 'aria-checked': 'false', 'aria-disabled': s.deger > en ? 'true' : null,
    onclick: async () => { if (s.deger > en) return toast(`"${s.ad}" eforu planında yok. Planın en çok "${kat.efor.secenekler[en - 1].ad}" eforuna izin verir.`); if (await secimKaydet({ efor: s.deger })) dilimYaz(); } },
    el('span', { class: 'st-efor-isaret', 'aria-hidden': 'true' }), el('span', { class: 'st-efor-metin' }, el('span', { class: 'st-efor-ad', text: s.ad }), el('span', { class: 'st-efor-acik', text: s.aciklama || '' })), s.deger > en ? ic('kilit') : null));
  const dilimYaz = () => { const e = etkinEfor(); dilimler.forEach((b, i) => b.setAttribute('aria-checked', String(kat.efor.secenekler[i].deger === e))); };
  const seg = el('div', { class: 'st-efor-liste st-hazir', role: 'radiogroup', 'aria-label': 'Efor' }, dilimler);
  const tut = el('div', { class: 'st-mp-tut', 'aria-hidden': 'true' }, el('span'));
  const kayan = el('div', { class: 'st-mp-ic' },
    el('div', { class: 'st-mp-liste', role: 'radiogroup', 'aria-label': 'Model' }, kartlar),
    el('div', { class: 'st-mp-efor' }, el('h3', { text: 'Efor' }), seg,
      el('p', { class: 'st-not', text: en < 4 ? `Planın en çok "${kat.efor.secenekler[en - 1].ad}" eforuna izin verir. Yüksek efor daha çok kullanım harcar.` : 'Yüksek efor daha çok kullanım harcar.' })));
  d.append(tut, el('h2', { text: 'Model' }), kayan);
  let bitti = false;
  const kapat = () => {
    if (bitti) return; bitti = true; tetik.setAttribute('aria-expanded', 'false');
    const son = () => { if (d.open) d.close(); d.remove(); tetik.focus({ preventScroll: true }); };
    if (azaltilmis()) return son();
    d.classList.add('st-cikis'); setTimeout(son, kucuk ? 230 : 160);
  };
  d.addEventListener('cancel', (o) => { o.preventDefault(); kapat(); });
  d.addEventListener('click', (o) => { if (o.target === d) kapat(); });
  document.body.append(d);
  let yerles = null;
  if (!kucuk) {   // popover: çipin hemen üstünde; üstte yer yoksa hemen altında; ikisi de sığmazsa daha geniş olanda, içerik kayar
    const r = tetik.getBoundingClientRect(), g = Math.min(24 * 16, innerWidth - 16), sol = Math.max(8, Math.min(r.left, innerWidth - g - 8));
    d.style.left = sol + 'px'; d.style.width = g + 'px'; d.style.maxHeight = 'none';
    yerles = () => {
      const h = d.offsetHeight, ust = r.top - 8 - 12, alt = innerHeight - r.bottom - 8 - 12;
      const yukari = h <= ust || (h > alt && ust >= alt);
      const mh = Math.max(200, Math.floor(yukari ? ust : alt)); d.style.maxHeight = mh + 'px';
      const hh = Math.min(h, mh), top = yukari ? r.top - 8 - hh : r.bottom + 8;
      d.style.top = top + 'px';
      d.style.transformOrigin = `${r.left + r.width / 2 - sol}px ${yukari ? hh : 0}px`;
    };
  }
  d.showModal(); tetik.setAttribute('aria-expanded', 'true'); if (yerles) yerles();
  dilimYaz();
  (kartlar.find((k) => k.getAttribute('aria-checked') === 'true') || kartlar[0]).focus({ preventScroll: true });
  if (kucuk) {   // aşağı çek: parmağı izler, bırakınca o anki konumdan ve hızıyla yolu tamamlar ya da yaylı geri döner
    let s = null;
    d.addEventListener('touchstart', (o) => { const t = o.touches[0]; s = { x: t.clientX, y: t.clientY, z: Date.now(), on: false, dy: 0, tut: !!o.target.closest('.st-mp-tut, h2') }; }, { passive: true });
    d.addEventListener('touchmove', (o) => {
      if (!s) return; const t = o.touches[0], dy = t.clientY - s.y, dx = t.clientX - s.x;
      if (!s.on) {
        if (Math.abs(dy) < 8 && Math.abs(dx) < 8) return;
        if (dy <= 0 || Math.abs(dx) > dy || (kayan.scrollTop > 0 && !s.tut)) { s = null; return; }
        s.on = true; d.classList.add('st-suruk');
      }
      o.preventDefault(); s.dy = Math.max(0, dy); d.style.transform = `translateY(${s.dy}px)`; d.style.setProperty('--p', String(Math.max(0, 1 - s.dy / d.offsetHeight)));
    }, { passive: false });
    const birak = () => {
      if (!s || !s.on) { s = null; return; }
      const hiz = s.dy / Math.max(1, Date.now() - s.z), kapan = s.dy > d.offsetHeight * 0.3 || hiz > 0.5; s = null;
      d.classList.remove('st-suruk');
      if (kapan) {
        bitti = true; tetik.setAttribute('aria-expanded', 'false');
        d.style.transition = 'transform 300ms var(--m3-yavaslayan)'; d.style.transform = `translateY(${d.offsetHeight}px)`; d.style.setProperty('--p', '0');
        setTimeout(() => { if (d.open) d.close(); d.remove(); tetik.focus({ preventScroll: true }); }, 300);
      } else { d.style.transition = 'transform var(--sure-yay) var(--yay)'; d.style.transform = ''; d.style.setProperty('--p', '1'); setTimeout(() => { d.style.transition = ''; }, 650); }
    };
    d.addEventListener('touchend', birak); d.addEventListener('touchcancel', birak);
  }
}

/* ---------- sürükle-bırak: pencerenin her yerine dosya ya da zip ---------- */
function sahneDinle() {
  const katman = el('div', { class: 'st-birak', 'aria-hidden': 'true' }, el('div', { class: 'st-birak-kutu' }, ic('ust'),
    el('p', { class: 'st-birak-ad', text: 'Dosyaları buraya bırak' }), el('p', { class: 'st-not', text: 'Metin ve kod dosyaları ya da zip' })));
  document.body.append(katman);
  const dosyaMi = (o) => o.dataTransfer && [...(o.dataTransfer.types || [])].includes('Files');   // görev panosu sürüklemesi (text/plain) etkilenmez
  let sayac = 0;
  const goster = (a) => { katman.classList.toggle('st-acik', a); if (!a) sayac = 0; };
  addEventListener('dragenter', (o) => { if (!dosyaMi(o)) return; o.preventDefault(); sayac++; goster(true); });
  addEventListener('dragover', (o) => { if (!dosyaMi(o)) return; o.preventDefault(); o.dataTransfer.dropEffect = 'copy'; });
  addEventListener('dragleave', (o) => { if (!dosyaMi(o)) return; if (--sayac <= 0 || (o.relatedTarget == null && o.clientX <= 0 && o.clientY <= 0)) goster(false); });
  addEventListener('dragend', () => goster(false));
  addEventListener('drop', async (o) => {
    if (!dosyaMi(o)) return;
    o.preventDefault(); goster(false);
    const f = [...o.dataTransfer.files]; if (!f.length) return;
    if (document.querySelector('dialog[open]')) return toast('Önce açık pencereyi kapat.');
    if (P) await dosyalariYukle(P.id, f);
    else if (ed.k && ed.k.ilk) { ekle(ed.k, f); toast(`${f.length} dosya eklendi. İlk mesajınla projeye girer.`); }
    else toast('Proje açılırken dosya bırakılamaz. Biraz sonra yeniden dene.');
  });
}

ac();


/* =====================================================================================================================================
   Faz B (§18): sorular → plan → akış → adım adım iş → izin
   ===================================================================================================================================== */
const AKIS_FIILI = /(^|[^a-zçğıöşü])(yap|yapalım|yapsana|oluştur|oluşturalım|kur|kuralım|yaz|yazalım|hazırla|hazırlayalım|geliştir|tasarla)(?![a-zçğıöşü])/;
const planIstegiMi = (m) => AKIS_FIILI.test(m.toLocaleLowerCase('tr'));
const kapMi = (g) => g.tur === 'yok' && P.gorevler.some((x) => x.ust_id === g.id);   // alt görevi olan üst başlık: kendisi çalışmaz
const gorevCalisabilir = (g) => !(g.calisma === 'tamam' || g.calisma === 'reddedildi' || g.durum === 'bitti') && !kapMi(g);
function ilerleme(p) { const l = p.gorevler.filter((g) => !(g.tur === 'yok' && p.gorevler.some((x) => x.ust_id === g.id))); return { toplam: l.length, biten: l.filter((g) => g.calisma === 'tamam' || g.calisma === 'reddedildi' || g.durum === 'bitti').length }; }
const CALISMA_AD = { calisiyor: 'Çalışıyor', izin_bekliyor: 'İzin bekliyor', tamam: 'Tamamlandı', hata: 'Hata', reddedildi: 'Reddedildi' };
const calismaAdi = (g) => CALISMA_AD[g.calisma] || durumAdi(g.durum);
const TUR_AD = { yeni: 'Yeni dosya', duzenle: 'Dosyayı düzenle', metin: 'Metin' };
const TUR_SIMGE = { yeni: 'yeni', duzenle: 'duzenle', metin: 'not' };
/** Düğümdeki küçük satır: tür simgesi, dosya adı ve model etiketi. */
function turEtiketi(g) {
  if (!g.tur || g.tur === 'yok') return null;
  const dosya = g.hedef_dosya ? g.hedef_dosya.split('/').pop() : '', model = g.model ? modelAdi(g.model) : '';
  return { metin: [TUR_AD[g.tur], dosya, model].filter(Boolean).join(', '),
    dugum: el('span', { class: 'st-dugum-etiket', title: [TUR_AD[g.tur], g.hedef_dosya].filter(Boolean).join(': ') }, ic(TUR_SIMGE[g.tur]), el('span', { class: 'st-ad', text: dosya || TUR_AD[g.tur] }), model ? el('span', { class: 'st-model-pil', text: model }) : null) };
}
const gorevKimlik = (g) => encodeURIComponent(g.id);
const planGovde = (istek, ek = {}) => ({ istek, model: secim.model, ...(secim.efor != null ? { efor: secim.efor } : {}), ...ek });

/* ---- sohbet kaydı: planlama konuşması proje sohbetine yazılır (sayfa yenilenince geri gelir) ---- */
const SOHBET_SINIR = 4000;
/** Özel sohbet iletisini sırayla kaydeder; kayıt başarısız olsa da akış sürer. Dönen söz: kaydedilen ileti ya da null. */
function kaydetSira(p, rol, tur, metin, veri) {
  p.kayitZinciri = (p.kayitZinciri || Promise.resolve()).then(() => api(projeYolu(p.id, '/sohbet/kayit'), { metod: 'POST', govde: { rol, tur, metin: String(metin).slice(0, SOHBET_SINIR), veri: veri || {} } })).catch(() => null);
  return p.kayitZinciri;
}
const SOHBET = 'sohbet';

/* ---- sorular ---- */
async function planlaBaslat(istek, kaynak, otomatik) {
  const p = P; if (!p || p.planYolda || p.kosu) return;
  const metin = (istek || '').trim().slice(0, 500);
  if (!metin) { if (dar()) sohbetAyarla(false); sekmeyeGec('akis'); hedefDuzenle(); toast('Önce ne yapmak istediğini yaz.'); return; }
  if (p.onizleme) { toast('Önce bekleyen planı onayla ya da vazgeç.'); return; }
  if (dar()) sohbetAyarla(true);
  const k = ed.k, kutuYeri = k.ta.getBoundingClientRect();
  if (k.ta.value.trim() === metin) { k.ta.value = ''; k.ta.style.height = ''; gonderDurum(k); }
  yukselt(mesajEkle(el('div', { class: 'st-ben', text: metin })), kutuYeri);
  p.planYolda = true; akisDugmeleriYaz(); if (p.sekme === 'akis') akisYaz();
  const kap = mesajEkle(el('div', { class: 'st-kaan-mesaj st-yeni' }, durumSatiri('Kaan sorularını hazırlıyor…')));
  const bitir = (m) => { bosalt(kap); kap.append(el('p', { class: 'st-hata', text: m })); p.planYolda = false; akisDugmeleriYaz(); if (P === p && p.sekme === 'akis') akisYaz(); kaydir(); };
  let s;
  try { s = await api(projeYolu(p.id, '/planla/sorular'), { metod: 'POST', govde: planGovde(metin) }); } catch (e) { return bitir(hataMetni(e)); }
  if (P !== p) return;
  let cevaplar = [], kap2 = kap;
  if (s.sorular.length) {
    bosalt(kap); cevaplar = await soruKarti(kap, s.sorular, !!otomatik); if (P !== p) return;
    if (cevaplar === SOHBET) {   // "Sadece sohbet et": plan kurulmaz, istek düz sohbet olarak yanıtlanır
      kap.remove(); p.planYolda = false; akisDugmeleriYaz(); if (p.sekme === 'akis') akisYaz();
      return sohbetYanit(metin, p);
    }
    kap2 = mesajEkle(el('div', { class: 'st-kaan-mesaj st-yeni' }));
  }
  kaydetSira(p, 'kullanici', 'metin', metin);
  if (s.sorular.length) kaydetSira(p, 'kaan', 'sorular', cevaplar.length ? 'Cevaplar: ' + cevaplar.map((c) => `${c.soru} ${c.cevap}`).join(' · ') : 'Soruları atladım; Kaan karar versin.', { cevaplar, atladi: !cevaplar.length });
  bosalt(kap2); kap2.append(durumSatiri('Kaan planı kuruyor…'));
  let r;
  try { r = await api(projeYolu(p.id, '/planla'), { metod: 'POST', govde: planGovde(metin, { cevaplar }) }); } catch (e) { return bitir(hataMetni(e)); }
  p.planYolda = false; if (P !== p) return;
  p.plan = { hedef: r.hedef, tur: r.tur, gorevler: r.gorevler, dosya_agaci: r.dosya_agaci, yedek: r.yedek };
  p.onizleme = r.gorevler; p.onizlemeNo = (p.onizlemeNo || 0) + 1; p.ilkKaydir = true;
  bosalt(kap2);
  kap2.append(el('p', { class: 'st-cevap', text: `${onizlemeSayi(r.gorevler)} adımlık bir plan kurdum${r.yedek ? ' (hazır şablondan; istersen düzenleyip yeniden planlatabilirsin)' : ''}. İş akışı sekmesinde önizleyip onaylayabilirsin.` }),
    el('div', { class: 'st-kod-alt' }, el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Planı gör', onclick: () => { if (dar()) sohbetAyarla(false); sekmeyeGec('akis'); } })));
  kaydir(); akisDugmeleriYaz(); if (dar()) sohbetAyarla(false);
  sekmeyeGec('akis');
}
/** Cevaplanan soru kartının kalıcı özeti (sohbette ve geçmişte aynı görünür). */
function soruOzeti(cevaplar, atladi) {
  return el('div', { class: 'st-soru-ozet', role: 'group', 'aria-label': 'Verdiğin cevaplar' }, el('p', { class: 'st-not', text: atladi ? 'Soruları atladın; Kaan karar verecek.' : 'Cevapların' }),
    ...cevaplar.map((c) => el('p', { class: 'st-soru-ozet-satir' }, el('span', { class: 'st-not', text: c.soru }), el('span', { text: c.cevap }))));
}
/** Claude uygulamasındaki gibi soru kartı: seçenekler çip, çoklu seçimde işaret, "Diğer" yazı alanı açar. Cevaplanınca özet olarak kalır.
 *  sohbetSecenegi: sohbetten otomatik gelen istekte "Sadece sohbet et" de çıkar (SOHBET döner). */
function soruKarti(kap, sorular, sohbetSecenegi) {
  return new Promise((coz) => {
    const durum = sorular.map(() => ({ sec: [], diger: false, yazi: '' })), no = Date.now();
    const gonder = el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Gönder', disabled: true });
    const atla = el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Atla, Kaan karar versin' });
    const sohbet = sohbetSecenegi ? el('button', { type: 'button', class: 'st-dugme st-yalin st-soru-sohbet', text: 'Sadece sohbet et' }) : null;
    const kart = el('div', { class: 'st-soru-kart', role: 'group', 'aria-label': 'Kaan\'ın soruları', tabindex: '-1' });
    const hazir = () => durum.some((d) => d.sec.length || (d.diger && d.yazi.trim()));
    const bloklar = sorular.map((q, i) => {
      const d = durum[i], coklu = !!q.coklu, cipler = [];
      const girdi = el('input', { type: 'text', class: 'st-soru-diger', maxlength: '200', placeholder: 'Kendi cevabını yaz', 'aria-label': `${q.soru} Diğer`, autocomplete: 'off', hidden: true,
        oninput: () => { d.yazi = girdi.value; gonder.disabled = !hazir(); } });
      const yaz = () => { cipler.forEach((c) => c.setAttribute('aria-checked', String(c.dataset.k === 'd' ? d.diger : d.sec.includes(c.dataset.v)))); girdi.hidden = !d.diger; gonder.disabled = !hazir(); };
      const tikla = (v) => {
        if (v === null) { d.diger = !d.diger; if (!coklu && d.diger) d.sec = []; }
        else if (coklu) d.sec = d.sec.includes(v) ? d.sec.filter((x) => x !== v) : [...d.sec, v];
        else { d.sec = [v]; d.diger = false; }
        yaz(); if (d.diger) girdi.focus();
      };
      for (const v of [...q.secenekler, null]) cipler.push(el('button', { type: 'button', class: 'st-soru-cip' + (coklu ? ' st-coklu' : ''), role: coklu ? 'checkbox' : 'radio', 'aria-checked': 'false', 'data-k': v === null ? 'd' : 's', 'data-v': v || '', onclick: () => tikla(v) },
        coklu ? el('span', { class: 'st-soru-isaret', 'aria-hidden': 'true' }, ic('onay')) : null, v === null ? 'Diğer' : v));
      return el('div', { class: 'st-soru', role: coklu ? 'group' : 'radiogroup', 'aria-labelledby': `st_soru_${no}_${i}` },
        el('p', { class: 'st-soru-baslik', id: `st_soru_${no}_${i}` }, `${i + 1}. ${q.soru}`, coklu ? el('span', { class: 'st-not', text: ' Birden fazla seçebilirsin.' }) : null),
        el('div', { class: 'st-soru-cipler' }, cipler), girdi);
    });
    const bitir = (cevaplar, atladi) => { bosalt(kap); kap.append(soruOzeti(cevaplar, atladi)); kaydir(); coz(cevaplar); };
    gonder.addEventListener('click', () => bitir(sorular.map((q, i) => ({ soru: q.soru, cevap: [...durum[i].sec, ...(durum[i].diger && durum[i].yazi.trim() ? [durum[i].yazi.trim()] : [])].join(', ').slice(0, 300) })).filter((c) => c.cevap), false));
    atla.addEventListener('click', () => bitir([], true));
    if (sohbet) sohbet.addEventListener('click', () => coz(SOHBET));
    kart.append(el('div', { class: 'st-soru-ust' }, ic('duzenle'), el('h3', { text: 'Kaan birkaç şey soruyor' })), el('p', { class: 'st-not', text: 'Cevapların planı şekillendirir. İstemediğini boş bırakabilirsin.' }), ...bloklar,
      el('div', { class: 'st-soru-alt' }, sohbet, el('span', { class: 'st-bosluk' }), atla, gonder));
    kap.append(kart); kaydir(); setTimeout(() => kart.focus({ preventScroll: true }), 0);
  });
}

/* ---- onaylanan plan: sohbette kısa kart (hedef + numaralı adımlar) ---- */
const planVerisi = (hedef, gorevler) => ({ hedef, gorevler: gorevler.map((g) => ({ baslik: g.baslik, yol: g.hedef_dosya || null, alt: (g.alt || []).map((a) => ({ baslik: a.baslik, yol: a.hedef_dosya || null })) })) });
const planMetni = (v) => `${v.hedef}\n` + v.gorevler.map((g, i) => `${i + 1}. ${g.baslik}${g.yol ? ` (${g.yol})` : ''}` + (g.alt || []).map((a, j) => `\n  ${i + 1}.${j + 1} ${a.baslik}${a.yol ? ` (${a.yol})` : ''}`).join('')).join('\n');
function planKarti(v, canli) {
  const liste = (l, alt) => el('ol', { class: 'st-plan-liste' + (alt ? ' st-plan-alt' : '') }, l.map((g) => el('li', {}, el('span', { class: 'st-plan-baslik', text: g.baslik }), g.yol ? el('span', { class: 'st-plan-yol', text: g.yol }) : null, g.alt && g.alt.length ? liste(g.alt, true) : null)));
  return el('div', { class: 'st-kaan-mesaj' + (canli ? ' st-yeni' : ''), 'data-say': String((v.gorevler || []).reduce((t, g) => t + 1 + (g.alt || []).length, 0)) }, el('div', { class: 'st-plan-kart', role: 'group', 'aria-label': 'Onaylanan plan' },
    el('p', { class: 'st-plan-ust' }, ic('akis'), 'Plan onaylandı'), v.hedef ? el('p', { class: 'st-plan-hedef', text: v.hedef }) : null, liste(v.gorevler || [], false),
    canli ? el('div', { class: 'st-kod-alt' }, el('button', { type: 'button', class: 'st-dugme st-ana-dugme', onclick: () => akisCalistir() }, ic('oynat'), 'Akışı çalıştır')) : null));
}

/* ---- plan önizlemesi: yanında klasörlü dosya ağacı ---- */
function planAgaciYaz() {
  const eski = ed.akisGovde && ed.akisGovde.querySelector('.st-plan-agac'); if (eski) eski.remove();
  if (!P || !P.plan) return;
  const yeni = new Set(P.plan.dosya_agaci), var_ = new Set(P.dosyalar.map((d) => d.yol).filter((y) => y !== NOTLAR));
  const kok = new Map();
  for (const y of new Set([...yeni, ...var_])) { let d = kok; const parca = y.split('/'); parca.forEach((x, i) => { if (i === parca.length - 1) d.set(x, y); else { if (!(d.get(x) instanceof Map)) d.set(x, new Map()); d = d.get(x); } }); }
  const ciz = (m) => el('ul', { class: 'st-agac-liste', role: 'group' }, [...m].sort((a, b) => (b[1] instanceof Map) - (a[1] instanceof Map) || a[0].localeCompare(b[0], 'tr')).map(([ad, v]) => v instanceof Map
    ? el('li', { role: 'treeitem', 'aria-expanded': 'true' }, el('span', { class: 'st-agac-oge st-agac-klasor' }, ic('klasor'), el('span', { class: 'st-ad', text: ad + '/' })), ciz(v))
    : el('li', { role: 'treeitem' }, el('span', { class: 'st-agac-oge' + (yeni.has(v) && !var_.has(v) ? ' st-agac-yeni' : '') }, ic('dosya'), el('span', { class: 'st-ad', text: ad }), yeni.has(v) ? el('span', { class: 'st-agac-et', text: var_.has(v) ? 'düzenlenecek' : 'yeni' }) : null))));
  ed.akisGovde.append(el('aside', { class: 'st-plan-agac', 'aria-label': 'Dosya ağacı önizlemesi' }, el('h3', { text: 'Dosya ağacı' }), el('p', { class: 'st-not', text: 'Kesik çizgili dosyaları Kaan adım çalışınca oluşturur.' }),
    el('div', { class: 'st-agac', role: 'tree' }, ciz(kok))));
}

/* ---- görev ayrıntısında adım bilgisi ---- */
function adimBolumu(g) {
  if (!g.tur || g.tur === 'yok') return null;
  const satir = (e, v) => el('div', { class: 'st-adim-satir' }, el('span', { class: 'st-not', text: e }), v);
  const kutu = el('div', { class: 'st-adim' }, satir('Adım', el('span', { text: `${TUR_AD[g.tur]} · ${calismaAdi(g)}` })));
  if (g.hedef_dosya) kutu.append(satir('Hedef dosya', P.dosyalar.some((d) => d.yol === g.hedef_dosya)
    ? el('button', { type: 'button', class: 'st-dcip-ac st-adim-dosya', title: g.hedef_dosya + ' sekmesini aç', onclick: () => { if (dar()) sohbetAyarla(false); dosyaAc(g.hedef_dosya); } }, ic('dosya'), el('span', { class: 'st-ad', text: g.hedef_dosya }))
    : el('span', { class: 'st-adim-yol', text: g.hedef_dosya + ' (henüz yok)' })));
  if (g.model) kutu.append(satir('Model', el('span', { text: modelAdi(g.model) })));
  const ta = el('textarea', { maxlength: '1000', rows: '3', 'aria-label': 'Talimat', placeholder: 'Kaan\'a bu adımda ne yapacağını yaz' }); ta.value = g.talimat || '';
  ta.addEventListener('change', () => { if (ta.value !== (g.talimat || '')) alanKaydet(g, { talimat: ta.value }); });
  kutu.append(el('label', { class: 'st-etiket' }, 'Talimat', ta));
  if (g.sonuc) kutu.append(satir('Sonuç', el('span', { class: 'st-adim-sonuc', text: g.sonuc })));
  const dugmeler = [];
  if (!P.kosu && gorevCalisabilir(g)) dugmeler.push(el('button', { type: 'button', class: 'st-dugme st-tonal', onclick: () => { ayrintiKapat(); akisCalistir({ tek: g.id }); } }, ic('oynat'), 'Bu adımı çalıştır'));
  if (g.calisma === 'hata') dugmeler.push(el('button', { type: 'button', class: 'st-dugme', text: 'Atla', onclick: () => alanKaydet(g, { calisma: 'reddedildi' }) }));
  if (g.calisma === 'izin_bekliyor') dugmeler.push(el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'İzin kartına git', onclick: () => izinKartinaGit(g.id) }));
  if (dugmeler.length) kutu.append(el('div', { class: 'st-adim-dugmeler' }, dugmeler));
  return kutu;
}

/* Sayı + iyelik eki: 4 → 4'ü, 3 → 3'ü, 10 → 10'u (yalnız bildirim cümleleri için). */
const IYELIK = ['ı', 'i', 'si', 'ü', 'ü', 'i', 'sı', 'si', 'i', 'u'], IYELIK_ONLAR = ['', 'u', 'si', 'u', 'ı', 'si', 'ı', 'i', 'i', 'ı'];
const sayiEki = (n) => `${n}'${n >= 100 && n % 100 === 0 ? 'ü' : n % 10 ? IYELIK[n % 10] : IYELIK_ONLAR[Math.floor(n / 10) % 10] || 'ı'}`;
const sonucYazisi = (yol, eylem) => `${yol} ${eylem === 'yeni' ? 'oluşturuldu' : 'güncellendi'}`;
const htmlYolu = () => { const l = P ? P.dosyalar.map((d) => d.yol) : []; return l.includes('index.html') ? 'index.html' : l.find((y) => /\.html?$/i.test(y)) || null; };
/** "4 adımın 4'ü tamam · 3 dosya oluştu, 1 dosya değişti" */
function ozetYazisi(v) {
  const dosya = [v.olusan && v.olusan.length ? `${v.olusan.length} dosya oluştu` : '', v.degisen && v.degisen.length ? `${v.degisen.length} dosya değişti` : ''].filter(Boolean).join(', ');
  return [`${v.toplam} adımın ${sayiEki(v.biten)} tamam`, v.red ? `${v.red} adım reddedildi` : '', dosya].filter(Boolean).join(' · ');
}
const KART_BASLIK = { calisiyor: 'Akış çalışıyor', bitti: 'Akış bitti', hata: 'Akış bir adımda durdu', durdu: 'Akış durduruldu' };
const ADIM_SIM = { tamam: 'onay', hata: 'kapat', izin: 'kilit', reddedildi: 'eksi', durdu: 'eksi' };
/** Kalıcı kayıttan (sohbet geçmişi) kart verisi: yarıda kalan ilerleme "durdu" sayılır. */
function gecmisVeri(m) {
  const v = { adimlar: [], olusan: [], degisen: [], toplam: 0, biten: 0, red: 0, ...(m.veri || {}) };
  if (m.tur === 'ilerleme' || v.durum === 'calisiyor') { v.durum = 'durdu'; v.adimlar = v.adimlar.map((a) => (a.durum === 'calisiyor' || a.durum === 'izin' ? { ...a, durum: 'durdu', kisa: 'Yarıda kaldı' } : a)); }
  return v;
}
/** Akış kartı: canlı ilerleme ve bitmiş özet aynı bileşendir. k (çalışan koşu) varsa Durdur / Yeniden dene gibi eylemler de çıkar; yoksa geçmiş görünümü. */
function akisKartiCiz(v, k) {
  const kart = el('div', { class: 'st-ak-kart', role: 'group', 'aria-label': 'Akış özeti', 'data-durum': v.durum });
  const ust = el('div', { class: 'st-ak-ust' }, el('span', { class: 'st-ak-ikon', 'aria-hidden': 'true' }, v.durum === 'calisiyor' ? el('span', { class: 'st-ak-nabiz' }) : ic(v.durum === 'bitti' ? 'onay' : v.durum === 'hata' ? 'kapat' : 'eksi')),
    el('p', { class: 'st-ak-baslik', role: 'status', text: KART_BASLIK[v.durum] || 'Akış' }));
  if (k && v.durum === 'calisiyor') ust.append(el('button', { type: 'button', class: 'st-dugme st-tonal', onclick: () => kosuDurdur() }, ic('dur'), 'Durdur'));
  kart.append(ust);
  if (v.durum !== 'calisiyor') kart.append(el('p', { class: 'st-ak-ozet', text: ozetYazisi(v) }));
  const liste = el('ol', { class: 'st-ak-liste' });
  v.adimlar.forEach((a, i) => {
    const ek = el('span', { class: 'st-not st-ak-ek' });
    const satir = el('li', { class: 'st-ak-adim' + (k && k.cizilen != null && i >= k.cizilen ? ' st-ak-yeni' : ''), 'data-durum': a.durum },
      el('span', { class: 'st-kosu-nokta', 'aria-hidden': 'true' }, ADIM_SIM[a.durum] ? ic(ADIM_SIM[a.durum]) : null),
      el('div', { class: 'st-ak-metin' }, el('span', { class: 'st-ak-ad', text: a.baslik }),
        a.durum === 'calisiyor' ? ek : (a.kisa ? el('span', { class: 'st-ak-sonuc', text: a.kisa }) : null)));
    if (a.yol && a.durum === 'tamam') satir.lastChild.append(el('div', { class: 'st-ak-dosyalar' }, el('button', { type: 'button', class: 'st-kaynak st-ak-dosya', title: a.yol + ' dosyasını aç', onclick: () => { if (dar()) sohbetAyarla(false); dosyaAc(a.yol); } }, ic('dosya'), a.yol)));
    if (a.metin) {   // dosya olmayan adımın cevabı: varsayılan kapalı; kod blokları tek renkli kutuda gösterilir (ham ``` yok)
      const ic_ = el('div', { class: 'st-ak-cevap', hidden: true }), dugme = el('button', { type: 'button', class: 'st-dugme st-yalin st-ak-ac', 'aria-expanded': 'false', text: 'Cevabı göster' });
      dugme.addEventListener('click', () => { const ac = ic_.hidden; if (ac && !ic_.firstChild) kaanYaz(ic_, a.metin, [], false, null); ic_.hidden = !ac; dugme.setAttribute('aria-expanded', String(ac)); dugme.textContent = ac ? 'Cevabı gizle' : 'Cevabı göster'; });
      satir.lastChild.append(dugme, ic_);
    }
    liste.append(satir);
    if (a.durum === 'calisiyor') kart.st_ek = ek;
  });
  if (v.adimlar.length) kart.append(liste);
  const eylem = [], html = htmlYolu();
  if (v.durum === 'bitti' && html) eylem.push(el('button', { type: 'button', class: 'st-dugme st-ana-dugme', onclick: () => siteyiOnizle() }, ic('goz'), 'Önizle'));
  if (v.durum === 'hata' && k && k.hataGorev) {
    eylem.push(el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Yeniden dene', onclick: () => akisCalistir() }));
    eylem.push(el('button', { type: 'button', class: 'st-dugme', text: 'Bu adımı atla', onclick: async () => { try { await api(projeYolu(P.id, `/gorevler/${gorevKimlik(k.hataGorev)}`), { metod: 'PATCH', govde: { calisma: 'reddedildi' } }); akisCalistir(); } catch (e) { toast(hataMetni(e)); } } }));
  } else if (k && (v.durum === 'durdu' || v.durum === 'hata')) eylem.push(el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Sürdür', onclick: () => akisCalistir() }));
  if (eylem.length) kart.append(el('div', { class: 'st-ak-eylem' }, eylem));
  return kart;
}

/* ---- akışı çalıştır: adım sunucuda kalıcı; istemci sırayla yürütür (akis/sonraki → calistir). İlerleme sohbette TEK canlı ileti olarak güncellenir. ---- */
async function gorevleriTazele(p) {
  try { p.gorevler = await api(projeYolu(p.id, '/gorevler')); } catch { /* sonraki tazelemede düzelir */ }
  if (P === p) gorevYenile();
}
function kosuDurdur(sessiz) {
  const k = P && P.kosu; if (!k) return;
  k.dur = true; if (k.ctrl) k.ctrl.abort(); if (k.izinBekle) k.izinBekle(null);
  if (sessiz) P.kosu = null;
}
/** Kartı yeniden çizer ve (isteğe bağlı) sohbet kaydını günceller; yalnız adım durumu değişince çağrılır. */
function kosuYaz(p, k, kaydet = true) {
  const v = k.v, il = ilerleme(p); v.toplam = il.toplam; v.biten = il.biten;
  const yeni = akisKartiCiz(v, k); k.cizilen = v.adimlar.length;
  k.blok.replaceChildren(yeni); k.kart = yeni;
  kaydir();
  if (kaydet) kosuKaydet(p, k, v.durum === 'calisiyor' ? { metin: KART_BASLIK.calisiyor } : { tur: 'ozet', metin: ozetYazisi(v) });
}
const kayitVerisi = (v) => ({ ...v, adimlar: v.adimlar.map(({ metin, ...a }) => a) });   // uzun cevap metni kalıcı kayda girmez
function kosuKaydet(p, k, kismi) {
  k.kayit = k.kayit.then(async (m) => { if (m) { try { await api(projeYolu(p.id, `/sohbet/${m.id}`), { metod: 'PATCH', govde: { ...kismi, veri: kayitVerisi(k.v) } }); } catch { /* geçmiş eksik kalır, akış sürer */ } } return m; });
}
async function akisCalistir(opts = {}) {
  const p = P; if (!p || p.kosu || p.planYolda) return;
  if (p.onizleme) { toast('Önce planı onayla ya da vazgeç.'); return; }
  await gorevleriTazele(p);
  if (!opts.tek && !p.gorevler.some(gorevCalisabilir)) { toast('Çalıştırılacak adım kalmadı.'); return; }
  const v = { durum: 'calisiyor', adimlar: [], olusan: [], degisen: [], toplam: 0, biten: 0, red: 0 };
  const k = p.kosu = { dur: false, ctrl: null, izinBekle: null, v, son: null, hataGorev: null, cizilen: 0, kart: null };
  if (dar()) sohbetAyarla(true);
  k.blok = mesajEkle(el('div', { class: 'st-kaan-mesaj st-yeni st-kosu' }));
  k.kayit = kaydetSira(p, 'kaan', 'ilerleme', KART_BASLIK.calisiyor, kayitVerisi(v));
  akisDugmeleriYaz(); gorevYenile(); kosuYaz(p, k, false);
  let no = 0, bitti = false;
  try {
    while (!k.dur && P === p) {
      let g;
      if (opts.tek) { g = p.gorevler.find((x) => idEs(x.id, opts.tek)); if (!g || no) break; }
      else {
        const s = await api(projeYolu(p.id, '/akis/sonraki'), { metod: 'POST', govde: {} });
        await gorevleriTazele(p);
        if (!s.gorev) { bitti = true; break; }
        g = p.gorevler.find((x) => idEs(x.id, s.gorev.id)) || s.gorev;
      }
      no++;
      const sonuc = await adimCalistir(p, k, g);
      if (sonuc === 'tamam') { /* sayaç ilerleme()'den */ } else if (sonuc === 'reddedildi') v.red++; else { k.son = sonuc; k.hataGorev = g; break; }
    }
  } catch (e) { toast(hataMetni(e)); k.son = 'hata'; }
  if (P !== p) { v.durum = 'durdu'; v.adimlar.forEach((a) => { if (a.durum === 'calisiyor' || a.durum === 'izin') { a.durum = 'durdu'; a.kisa = 'Yarıda kaldı'; } }); kosuKaydet(p, k, { tur: 'ozet', metin: ozetYazisi(v) }); return; }
  p.kosu = null; akisDugmeleriYaz(); await gorevleriTazele(p); try { await listeTazele(); } catch { /* sonra yenilenir */ }
  kosuOzeti(p, k, bitti || (opts.tek && !k.son) ? 'bitti' : k.son === 'hata' ? 'hata' : 'durdu');
}
async function adimCalistir(p, k, g) {
  const v = k.v, a = { id: g.id, baslik: g.baslik, durum: 'calisiyor', yol: null, eylem: null, kisa: '' };
  v.adimlar.push(a); kosuYaz(p, k);
  g.calisma = 'calisiyor'; g.durum = 'yapiliyor'; gorevYenile();
  const bit = (durum, kisa, ek = {}) => { Object.assign(a, { durum, kisa }, ek); kosuYaz(p, k); };
  k.ctrl = new AbortController();
  let izin = null, bitti = null, hata = null, uzun = 0;
  try {
    for await (const { ad, d } of olaylar({}, k.ctrl.signal, projeYolu(p.id, `/gorevler/${gorevKimlik(g)}/calistir`))) {
      if (ad === 'parca') { uzun += (d.metin || '').length; if (k.kart && k.kart.st_ek) k.kart.st_ek.textContent = `Yazıyor · ${uzun} karakter`; }
      else if (ad === 'izin') izin = d; else if (ad === 'bitti') bitti = d; else if (ad === 'hata') hata = d.neden || 'hata';
    }
  } catch (e) { hata = e.name === 'AbortError' ? 'durdu' : hataNedeni(e); }
  k.ctrl = null;
  const dosyaEkle = (yol, eylem) => { const l = eylem === 'yeni' ? v.olusan : v.degisen; if (!v.olusan.includes(yol) && !l.includes(yol)) l.push(yol); };
  if (hata === 'durdu') { bit('durdu', 'Durduruldu'); await gorevleriTazele(p); return 'durdu'; }
  if (hata) { bit('hata', hataMesaji(hata)); await gorevleriTazele(p); return 'hata'; }
  if (izin) {
    bit('izin', `${izin.yol} için izin bekliyor`, { yol: izin.yol, eylem: izin.eylem }); await gorevleriTazele(p);
    const r = await izinKarti(p, p.gorevler.find((x) => idEs(x.id, g.id)) || g, izin, k);
    if (!r) { bit('durdu', 'İzin bekliyor; akışı yeniden çalıştırınca sorulur'); return 'durdu'; }
    if (r.hata) { bit('hata', r.hata); return 'hata'; }
    if (r.reddedildi) { bit('reddedildi', `${izin.yol} değişmedi`, { yol: null }); return 'reddedildi'; }
    dosyaEkle(r.yol, r.eylem); bit('tamam', sonucYazisi(r.yol, r.eylem), { yol: r.yol, eylem: r.eylem }); return 'tamam';
  }
  if (bitti) {
    if (bitti.yol) dosyaEkle(bitti.yol, bitti.eylem);
    bit('tamam', bitti.yol ? sonucYazisi(bitti.yol, bitti.eylem) : (bitti.sonuc || 'Tamamlandı'), { yol: bitti.yol || null, eylem: bitti.eylem || null, metin: !bitti.yol && bitti.cevap ? String(bitti.cevap) : null });
    await gorevleriTazele(p);
    if (bitti.yol) { try { await listeTazele(); } catch { /* sonra yenilenir */ } yenidenYukle(bitti.yol); }
    return 'tamam';
  }
  bit('hata', 'Kaan cevap vermedi'); return 'hata';
}
/** Açık sekmedeki dosya sunucuda değiştiyse (kaydedilmemiş değişiklik yoksa) yeniden yükler. */
async function yenidenYukle(yol) {
  if (!P || P.yol !== yol || dirty()) { if (P) P.buf.delete(yol); return; }
  try { await dosyaAc(yol, true); } catch { /* sonra */ }
}
function kosuOzeti(p, k, durum) {
  k.v.durum = durum; kosuYaz(p, k);
  if (durum === 'bitti') { toast('Akış bitti'); try { navigator.vibrate && navigator.vibrate(10); } catch { /* titreşim yok */ } }
}

/* ---- izin kartı: sohbette (ve düğümde rozet) ---- */
function izinKartinaGit(gid) {
  const kart = P && P.izinKart.get(gid);
  if (!kart || !kart.isConnected) return toast('İzin kartı sohbette bulunamadı. Akışı yeniden çalıştır.');
  if (dar()) sohbetAyarla(true);
  kart.scrollIntoView({ block: 'center' }); kart.focus({ preventScroll: true });
}
function izinKarti(p, g, o, k) {
  return new Promise((coz) => {
    const yeni = o.eylem === 'yeni', ek = (o.fark_ozeti || {}).eklenen || 0, sil = (o.fark_ozeti || {}).silinen || 0;
    const dugme = (ad, sinif, kd) => el('button', { type: 'button', class: 'st-dugme ' + sinif, text: ad, onclick: () => karar(kd) });
    const bir = dugme('Bir kez onayla', 'st-ana-dugme', 'bir_kez'), dosya = dugme('Bu dosya için hep onayla', 'st-tonal', 'dosya'), proje = dugme('Bu projede hep onayla', 'st-tonal', 'proje'), red = dugme('Reddet', 'st-tehlike', 'reddet');
    const fark = el('button', { type: 'button', class: 'st-dugme st-yalin', text: 'Farkı gör', onclick: () => izinFarki(p, g, o) });
    const kart = el('div', { class: 'st-izin-kart', role: 'group', 'aria-label': `İzin isteği: ${o.yol}`, tabindex: '-1' },
      el('p', { class: 'st-izin-metin' }, 'Kaan ', el('code', { text: o.yol }), yeni ? ' dosyasını oluşturmak istiyor' : ' dosyasını düzenlemek istiyor'),
      el('p', { class: 'st-izin-fark' }, el('span', { class: 'st-fe', 'aria-label': `${ek} satır eklenecek`, text: `+${ek}` }), ' ', el('span', { class: 'st-fs', 'aria-label': `${sil} satır silinecek`, text: `−${sil}` }), ' satır'),
      el('div', { class: 'st-izin-dugmeler' }, bir, dosya, proje, red, fark),
      el('p', { class: 'st-not', text: 'Enter: bir kez onayla · Esc: reddet' }));
    let bitti = false;
    const kilitle = (a) => kart.querySelectorAll('button').forEach((b) => { b.disabled = a; });
    const ozetle = (metin, sinif) => { bosalt(kart); kart.classList.add('st-izin-bitti', sinif); kart.append(el('p', { class: 'st-izin-metin', text: metin })); kart.removeAttribute('tabindex'); kart.setAttribute('role', 'status'); };
    const bit = (v) => { bitti = true; p.izinKart.delete(g.id); if (k) k.izinBekle = null; coz(v); if (P === p) gorevYenile(); };
    async function karar(kd) {
      if (bitti) return; kilitle(true);
      try {
        const r = await api(projeYolu(p.id, `/gorevler/${gorevKimlik(g)}/izin`), { metod: 'POST', govde: { karar: kd } });
        Object.assign(g, r.gorev);
        if (kd === 'reddet') { ozetle(`Reddettin: ${o.yol} değişmedi.`, 'st-izin-red'); return bit({ reddedildi: true }); }
        ozetle(`${kd === 'dosya' ? 'Bu dosya için hep onayladın' : kd === 'proje' ? 'Bu projede hep onayladın' : 'Onayladın'}: ${r.gorev.sonuc}`, 'st-izin-onay');
        if (P === p) { try { await listeTazele(); } catch { /* sonra */ } yenidenYukle(r.yol); }
        bit({ yol: r.yol, eylem: r.eylem, sonuc: r.gorev.sonuc });
      } catch (e) {
        if (e.durum === 409) { ozetle('Dosya bu arada değişti; öneri uygulanmadı. Adımı yeniden çalıştırabilirsin.', 'st-izin-red'); await gorevleriTazele(p); return bit({ hata: 'Dosya bu arada değişti' }); }
        kilitle(false); toast(hataMetni(e));
      }
    }
    kart.addEventListener('keydown', (e) => {
      if (bitti) return;
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); karar('reddet'); }
      else if (e.key === 'Enter' && e.target === kart) { e.preventDefault(); karar('bir_kez'); }
    });
    p.izinKart.set(g.id, kart); if (k) k.izinBekle = () => coz(null);
    mesajEkle(el('div', { class: 'st-kaan-mesaj st-yeni' }, kart)); gorevYenile();
    setTimeout(() => { if (!bitti && kart.isConnected) kart.focus({ preventScroll: true }); }, 60);
  });
}
/** "Farkı gör": var olan dosyada dosya sekmesinde fark görünümü; yeni dosyada (açılacak sekme yok) pencerede. */
async function izinFarki(p, g, o) {
  let r; try { r = await api(projeYolu(p.id, `/gorevler/${gorevKimlik(g)}/oneri`)); } catch (e) { return toast(hataMetni(e)); }
  const f = farkKutusu(r.taban, r.oneri, r.yol), not = `+${f.ek} −${f.sil} satır. Karar sohbetteki izin kartında; sen onaylayana kadar dosya değişmez.`;
  if (r.eylem === 'duzenle' && P === p && p.dosyalar.some((d) => d.yol === r.yol)) {
    await dosyaAc(r.yol, true); if (P !== p || P.yol !== r.yol) return;
    bosalt(ed.farkAlan);
    ed.farkAlan.append(el('h3', { text: `Önerilen değişiklik: ${r.yol}` }), el('p', { class: 'st-not', text: not }), f.kutu, el('div', { class: 'st-karar' }, el('button', { type: 'button', class: 'st-dugme', text: 'Kapat', onclick: farkKapat })));
    ed.farkAlan.hidden = false; gorunumUygula(); tuvalAc('duzen'); if (dar()) sohbetAyarla(false);
  } else await pencere(`Yeni dosya: ${r.yol}`, [el('p', { class: 'st-not', text: not }), f.kutu], [{ ad: 'Kapat', deger: null }]);
}
/** Sayfa yenilenince ya da proje yeniden açılınca sunucuda bekleyen izinler kartıyla geri gelir. */
async function bekleyenIzinler(p) {
  for (const g of p.gorevler.filter((x) => x.calisma === 'izin_bekliyor' && x.oneri_var)) {
    try { const r = await api(projeYolu(p.id, `/gorevler/${gorevKimlik(g)}/oneri`)); if (P !== p) return; izinKarti(p, g, { gorev: g.id, yol: r.yol, eylem: r.eylem, fark_ozeti: r.fark_ozeti }, null); } catch { /* öneri yok: görev yeniden çalıştırılır */ }
  }
}
/** Proje ayarları ▸ İzinler: verilen "hep onayla" kayıtları ve kaldırma. */
async function izinlerPenceresi(p) {
  let liste; try { liste = await api(projeYolu(p.id, '/izinler')); } catch (e) { return toast(hataMetni(e)); }
  const kutu = el('div', { class: 'st-izin-liste' });
  const ciz = () => {
    bosalt(kutu);
    if (!liste.length) kutu.append(el('p', { class: 'st-not', text: 'Henüz verdiğin bir izin yok. Kaan bir dosyayı değiştirmek istediğinde sana sorar; "hep onayla" dersen burada görünür.' }));
    for (const i of liste) kutu.append(el('div', { class: 'st-izin-satir' },
      el('span', { class: 'st-izin-ad' }, el('span', { class: 'st-izin-kapsam', text: i.kapsam === 'proje' ? 'Tüm proje' : 'Tek dosya' }), el('span', { class: 'st-not', text: i.kapsam === 'proje' ? 'Kaan bu projedeki her dosyayı sormadan yazabilir' : i.yol })),
      el('button', { type: 'button', class: 'st-dugme st-tehlike', text: 'Kaldır', 'aria-label': `${i.kapsam === 'proje' ? 'Proje izni' : i.yol} iznini kaldır`,
        onclick: async () => { try { await api(projeYolu(p.id, '/izinler/' + encodeURIComponent(i.id)), { metod: 'DELETE' }); liste = liste.filter((x) => x.id !== i.id); ciz(); } catch (e) { toast(hataMetni(e)); } } })));
  };
  ciz();
  await pencere('İzinler', [el('p', { class: 'st-not', text: 'Kaan\'ın sormadan yazabildiği yerler. Kaldırırsan bir sonraki değişiklikte yeniden sorar.' }), kutu], [{ ad: 'Kapat', deger: null }]);
}

/* =====================================================================================================================================
   Önizleme (§19): HTML → kum havuzlu iframe (srcdoc; bağlı css/js proje dosyalarından satır içine alınır), Markdown → güvenli DOM, SVG → img
   ===================================================================================================================================== */
const onizlemeTuru = (yol) => { const u = (yol.split('.').pop() || '').toLowerCase(); return /\.html?$/i.test(yol) ? 'html' : u === 'md' ? 'md' : u === 'svg' ? 'svg' : null; };
const varsayilanGorunum = (yol) => (yol === NOTLAR ? 'kod' : 'onizleme');
/** Önizleme/Kod anahtarı ve alanlar: tuvaldeki tek doğruluk noktası (fark görünümü açıksa ikisi de gizli). */
function gorunumUygula() {
  if (!ed.onizlemeAlan) return;
  const yol = P && P.yol, tur = yol ? onizlemeTuru(yol) : null, fark = !ed.farkAlan.hidden;
  const mod = tur ? (P.gorunum.get(yol) || varsayilanGorunum(yol)) : 'kod';
  ed.gorunumKap.hidden = !tur || fark;
  ed.gOnizleme.setAttribute('aria-pressed', String(mod === 'onizleme')); ed.gKod.setAttribute('aria-pressed', String(mod === 'kod'));
  ed.duzen.hidden = !yol || fark || mod !== 'kod';
  const goster = !!yol && !fark && mod === 'onizleme';
  ed.onizlemeAlan.hidden = !goster;
  if (goster) onizlemeCiz(yol, tur); else { onizSayac++; bosalt(ed.onizlemeAlan); }
}
function gorunumSec(mod) { if (!P || !P.yol) return; P.gorunum.set(P.yol, mod); gorunumUygula(); }
let onizSayac = 0;
/** Proje dosyasının (varsa sekmedeki kaydedilmemiş) içeriği; yoksa null. */
async function dosyaIcerigi(yol) {
  if (P.yol === yol) return ed.ta.value;
  const b = P.buf.get(yol); if (b) return b.icerik;
  try { return (await api(projeYolu(P.id, '/dosya') + sorgu(yol))).icerik; } catch { return null; }
}
async function onizlemeCiz(yol, tur) {
  const t = ++onizSayac, alan = ed.onizlemeAlan;
  if (tur === 'html') {   // kapının /onizle ucu: sandbox + CSP başlığı sunucudan; allow-same-origin YOK. Kaydedilmiş sürümü gösterir.
    const cerceve = el('iframe', { class: 'st-onizleme-cerceve', sandbox: 'allow-scripts', title: `Önizleme: ${yol}`, referrerpolicy: 'no-referrer',
      src: `${API}/onizle/${encodeURIComponent(P.id)}/${yol.split('/').map(encodeURIComponent).join('/')}?t=${Date.now()}` });
    bosalt(alan); alan.append(cerceve);
    return;
  }
  const icerik = await dosyaIcerigi(yol);
  if (t !== onizSayac || !P || P.yol !== yol) return;
  bosalt(alan);
  if (icerik == null) { alan.append(el('p', { class: 'st-bos', text: 'Dosya okunamadı.' })); return; }
  if (tur === 'md') alan.append(el('article', { class: 'st-md' }, mdKur(icerik)));
  else alan.append(el('div', { class: 'st-onizleme-resim' }, el('img', { src: 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(icerik), alt: yol })));
}
function siteyiOnizle() {
  const y = htmlYolu(); if (!y) return toast('Önizlenecek bir HTML dosyası yok.');
  if (dar()) sohbetAyarla(false);
  P.gorunum.set(y, 'onizleme'); dosyaAc(y, true);
}
/** Markdown → DOM (innerHTML yok): başlık, liste, alıntı, kod, ayraç, paragraf; satır içi kalın/italik/kod ve yalnız https bağlantıları. Tablo vb. düz metin kalır. */
function mdSatirIci(metin) {
  const cikti = [], re = /(\*\*[^*]+\*\*|`[^`]+`|(?<![*\w])\*[^*\s][^*]*\*(?!\w)|\[[^\]]+\]\([^)\s]+\))/g; let son = 0, m;
  while ((m = re.exec(metin))) {
    if (m.index > son) cikti.push(metin.slice(son, m.index));
    const t = m[0];
    if (t.startsWith('**')) cikti.push(el('strong', { text: t.slice(2, -2) }));
    else if (t.startsWith('`')) cikti.push(el('code', { text: t.slice(1, -1) }));
    else if (t.startsWith('[')) {
      const k = t.indexOf(']('), ad = t.slice(1, k), url = t.slice(k + 2, -1);
      cikti.push(/^https:\/\/[^\s]+$/i.test(url) ? el('a', { href: url, target: '_blank', rel: 'noopener noreferrer nofollow', text: ad }) : ad);
    } else cikti.push(el('em', { text: t.slice(1, -1) }));
    son = re.lastIndex;
  }
  if (son < metin.length) cikti.push(metin.slice(son));
  return cikti;
}
function mdKur(metin) {
  const kap = el('div', {}), satirlar = metin.replace(/\r/g, '').split('\n'); let i = 0;
  const bos = (l) => !l.trim(), blokBasi = (l) => /^(#{1,6}\s|```|\s*([-*+]|\d+[.)])\s|>\s?|(-{3,}|\*{3,}|_{3,})\s*$)/.test(l);
  while (i < satirlar.length) {
    const l = satirlar[i]; let m;
    if (bos(l)) { i++; continue; }
    if ((m = l.match(/^```(.*)$/))) {
      const kod = []; i++;
      while (i < satirlar.length && !/^```/.test(satirlar[i])) kod.push(satirlar[i++]);
      i++; kap.append(el('pre', { class: 'st-md-kod', tabindex: '0' }, el('code', { text: kod.join('\n') }))); continue;
    }
    if ((m = l.match(/^(#{1,6})\s+(.*)$/))) { kap.append(el('h' + Math.min(6, m[1].length + 1), {}, mdSatirIci(m[2].trim()))); i++; continue; }
    if (/^(-{3,}|\*{3,}|_{3,})\s*$/.test(l)) { kap.append(el('hr')); i++; continue; }
    if (/^>\s?/.test(l)) { const q = []; while (i < satirlar.length && /^>\s?/.test(satirlar[i])) q.push(satirlar[i++].replace(/^>\s?/, '')); kap.append(el('blockquote', {}, el('p', {}, mdSatirIci(q.join(' ')))));  continue; }
    if ((m = l.match(/^\s*([-*+]|\d+[.)])\s+/))) {
      const sirali = /\d/.test(m[1]), ogeler = [];
      while (i < satirlar.length && (m = satirlar[i].match(/^\s*([-*+]|\d+[.)])\s+(.*)$/))) { ogeler.push(el('li', {}, mdSatirIci(m[2]))); i++; }
      kap.append(el(sirali ? 'ol' : 'ul', {}, ogeler)); continue;
    }
    const p = []; while (i < satirlar.length && !bos(satirlar[i]) && (!p.length || !blokBasi(satirlar[i]))) p.push(satirlar[i++].trim());
    kap.append(el('p', {}, mdSatirIci(p.join(' '))));
  }
  return [...kap.childNodes];
}
