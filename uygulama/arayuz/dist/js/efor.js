// Model seçici + efor paneli (yazı alanının solundaki düğme). Masaüstünde düğmenin üstünde açılır kutu, telefonda alttan sayfa.
// Veri: GET /v1/abonelik/modeller (products/MODEL_SECICI.md). Uç cevap vermezse yalnız Kaan kartı ve en fazla 2. durak gösterilir.
// Seçim depo.secim() içinde durur; istek alanları istekAlanlari() ile gelir (sohbet.js): model + efor, en_fazla_token YOK.
import * as api from './api.js?v=20261207174954';
import * as depo from './depo.js?v=20261207174954';
import { geriyleKapat } from './geri.js?v=20261207174954';
import { el, simge, azHareket } from './gorunum.js?v=20261207174954';
import { oturumAbone } from './oturum.js?v=20261207174954';
import { planlariGoster } from './premium.js?v=20261207174954';
import { kullanimKap, kullanimVer, kullanimTazele } from './kullanim.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const DURAKLAR = [{ deger: 1, ad: 'Hızlı' }, { deger: 2, ad: 'Dengeli' }, { deger: 3, ad: 'Derin' }, { deger: 4, ad: 'En derin' }];
const YEDEK = {
  plan: null,
  modeller: [{ kimlik: 'kaan', ad: 'Kaan', aciklama: '', acik: true, gunluk: null, kalan: null }],
  efor: { varsayilan: 2, en_fazla: 2, duraklar: DURAKLAR, plan_sinirlari: [] },
};
let veri = YEDEK;

// ---------------------------------------------------------------- Veri
function gecerli(d) {
  const e = d?.efor;
  return d && Array.isArray(d.modeller) && d.modeller.some((m) => m?.kimlik === 'kaan') && e && Array.isArray(e.duraklar) && e.duraklar.length >= 2
    && e.duraklar.every((x) => Number.isInteger(x?.deger) && typeof x.ad === 'string') && Number.isInteger(e.en_fazla);
}
async function yukle() {
  try {
    const d = await api.modeller();
    veri = gecerli(d) ? { ...d, efor: { ...d.efor, plan_sinirlari: Array.isArray(d.efor.plan_sinirlari) ? d.efor.plan_sinirlari : [] } } : YEDEK;
    if (veri !== YEDEK) kullanimVer(d.kullanim);
  } catch { veri = YEDEK; }
  tazele();
}

const modelBul = (k) => veri.modeller.find((m) => m.kimlik === k);
/** Seçili model: kayıtlı ve şu an açıksa o; değilse (kilitli / uçta yok) Kaan. Kayıt silinmez: hak yenilenince KaanQ geri gelir. */
function modelKimlik() {
  const m = modelBul(depo.secim().model);
  return m && m.acik !== false ? m.kimlik : 'kaan';
}
const eforEnFazla = () => Math.max(veri.efor.duraklar[0].deger, Math.min(veri.efor.en_fazla, veri.efor.duraklar.at(-1).deger));
function eforDeger() {
  const s = depo.secim().efor ?? veri.efor.varsayilan;
  return Math.max(veri.efor.duraklar[0].deger, Math.min(s, eforEnFazla()));
}
const durakAd = (d) => veri.efor.duraklar.find((x) => x.deger === d)?.ad || '';
const planKisa = (s) => String(s || '').replace(/^Kaan\s+/, '');
const artiMi = () => veri.plan === 'arti';

/** Sohbet isteğine eklenecek alanlar. efor varken en_fazla_token gönderilmez (kapı/API cevap uzunluğunu efordan alır). */
// Kaan varsayılandır: model alanı yalnız başka model seçiliyse gider (eski kapı/API "kaan" adını tanımaz → 422)
export const istekAlanlari = () => (modelKimlik() === 'kaan' ? { efor: eforDeger() } : { model: modelKimlik(), efor: eforDeger() });
export const planArti = artiMi;
/** Seçimi Kaan'a çevirir (kaanq_doldu hata balonundaki düğme). */
export const kaanaGec = () => depo.secimYaz({ model: 'kaan' });
/** "KaanQ ile sor": açıksa seçimi KaanQ yapar (dönüş true: soru yeniden gönderilsin); kilitliyse plan yoluna gider. */
export function kaanqOner() {
  const m = modelBul('kaanq-1');
  if (m && m.acik !== false) { depo.secimYaz({ model: 'kaanq-1' }); return true; }
  if (!artiMi()) planlariGoster();
  return false;
}
export const planlariAc = () => planlariGoster();

// ---------------------------------------------------------------- Düğme etiketi
function tazele() {
  const m = modelBul(modelKimlik());
  $('efor_ad').textContent = `${m?.ad || 'Kaan'} · ${durakAd(eforDeger())}`;
  if (panel?.open) ciz();
}

// ---------------------------------------------------------------- Panel
let panel = null;
let kartlarKap; let top; let yol; let izKap; let eforAdi; let ipucu; let cubuk;
let parcacikKanvas;
let kapanis = null; // geriyleKapat
let ipucuHedef = 0;

function kilitliMi(d) { return d > eforEnFazla(); }
function acanPlan(d) { // d. durağı açan en düşük plan
  const p = veri.efor.plan_sinirlari.filter((x) => x.efor >= d).sort((a, b) => a.efor - b.efor)[0];
  return p ? planKisa(p.gorunen_ad) : '';
}

function kartCiz(m) {
  const secili = m.kimlik === modelKimlik();
  const kilit = m.acik === false;
  const kalan = Number.isInteger(m.kalan) && Number.isInteger(m.gunluk);
  const doldu = kilit && kalan && m.kalan <= 0;
  const etiket = !kilit && kalan ? el('span', { class: 'mp-kalan' }, `bugün ${m.kalan}`)
    : kilit ? el('span', { class: 'mp-etiket' }, simge('kilit'), el('span', {}, artiMi() ? 'Doldu' : 'Artı')) : null;
  const k = el('button', {
    type: 'button', role: 'radio', class: `mp-kart ${String(m.kimlik).startsWith('kaanq') ? 'mp-q' : 'mp-kaan'}`, 'aria-checked': String(secili),
    'aria-disabled': kilit ? 'true' : null, veri: { kimlik: m.kimlik },
  },
  el('span', { class: 'mp-kart-metin' },
    el('span', { class: 'mp-kart-ust' }, el('i', { class: 'mp-isaret', 'aria-hidden': 'true' }), el('strong', { class: 'mp-kart-ad' }, m.ad || m.kimlik), etiket, secili ? simge('tik') : null),
    m.aciklama ? el('span', { class: 'mp-kart-acik' }, m.aciklama) : null));
  if (kilit) k.setAttribute('aria-label', `${m.ad}, ${doldu ? 'bugünkü hak doldu' : 'Artı planında açılır'}`);
  k.addEventListener('click', () => {
    if (kilit) { if (!artiMi()) { kapat(); planlariGoster(); } return; }
    depo.secimYaz({ model: m.kimlik });
  });
  return k;
}

const oran = (d) => { const a = veri.efor.duraklar[0].deger; const b = veri.efor.duraklar.at(-1).deger; return (d - a) / (b - a); };

function ciz() {
  const odak = document.activeElement?.closest?.('.mp-kart')?.dataset.kimlik; // yeniden çizim odağı düşürmesin
  kartlarKap.replaceChildren(...veri.modeller.filter((m) => m && m.kimlik).map(kartCiz));
  const dz = veri.efor.duraklar;
  const d = eforDeger();
  top.setAttribute('aria-valuemin', dz[0].deger); top.setAttribute('aria-valuemax', eforEnFazla());
  durumYaz(d);
  if (!cubuk.classList.contains('surukle')) cubuk.style.setProperty('--d', oran(d));
  cubuk.style.setProperty('--kilit', oran(eforEnFazla()));
  panel.dataset.kilitVar = String(eforEnFazla() < dz.at(-1).deger);
  izKap.replaceChildren(
    ...dz.map((x) => el('i', { class: `mp-nokta${x.deger <= d ? ' dolu' : ''}`, style: `--f:${oran(x.deger)}` })),
    ...veri.efor.plan_sinirlari.filter((p) => p && Number.isInteger(p.efor) && p.efor > eforEnFazla() && p.efor <= dz.at(-1).deger).map((p) =>
      el('span', { class: 'mp-sinir', style: `--f:${oran(p.efor)}` }, el('em', {}, planKisa(p.gorunen_ad || p.plan)))));
  if (odak) kartlarKap.querySelector(`.mp-kart[data-kimlik="${CSS.escape(odak)}"]`)?.focus({ preventScroll: true });
}
function durumYaz(d) { // sürgünün okunan değeri (sürüklerken de canlı)
  top.setAttribute('aria-valuenow', d);
  top.setAttribute('aria-valuetext', durakAd(d));
  eforAdi.textContent = durakAd(d);
  cubuk.dataset.seviye = d;
  parcacikUyandir();
}

function ipucuGoster(d) {
  const plan = acanPlan(d);
  ipucuHedef = d;
  ipucu.replaceChildren(
    el('span', {}, plan ? `${durakAd(d)}, ${plan} ile açılır.` : `${durakAd(d)} için daha yüksek bir plan gerekir.`),
    el('button', { type: 'button', class: 'metin-dugme', onclick: () => { kapat(); planlariGoster(); } }, 'Planları gör'));
  ipucu.hidden = false;
  ipucu.classList.remove('gir'); void ipucu.offsetWidth; ipucu.classList.add('gir');
}

function degerGir(d) {
  if (kilitliMi(d)) ipucuGoster(d);
  else { ipucu.hidden = true; depo.secimYaz({ efor: d }); }
  ciz();
}

function panelKur() {
  kartlarKap = el('div', { class: 'mp-kartlar', role: 'radiogroup', 'aria-label': 'Model' });
  parcacikKanvas = el('canvas', { class: 'mp-parcacik' });
  izKap = el('div', { class: 'mp-iz', 'aria-hidden': 'true' });
  eforAdi = el('output', { class: 'mp-efor-ad', 'aria-hidden': 'true' });
  ipucu = el('p', { class: 'mp-ipucu', role: 'status', hidden: true });
  top = el('div', { class: 'mp-top', id: 'mp_aralik', role: 'slider', tabindex: '0', 'aria-label': 'Efor', 'aria-orientation': 'horizontal' });
  yol = el('div', { class: 'mp-yol' }, el('i', { class: 'mp-dolgu', 'aria-hidden': 'true' }), el('i', { class: 'mp-kilit-bolge', 'aria-hidden': 'true' }), izKap, top);
  cubuk = el('div', { class: 'mp-efor' }, el('div', { class: 'mp-efekt', 'aria-hidden': 'true' }, el('i', { class: 'mp-aydin' }), el('i', { class: 'mp-isima' }), parcacikKanvas), el('span', { class: 'mp-efor-yazi', 'aria-hidden': 'true' }, el('span', {}, 'EFOR'), eforAdi), yol);
  const tutamac = el('div', { class: 'mp-tutamac', 'aria-hidden': 'true' }, el('i'));
  panel = el('dialog', { class: 'mp', id: 'mp', 'aria-label': 'Model ve efor' }, tutamac, el('div', { class: 'mp-ic' }, kartlarKap, cubuk, kullanimKap(['pencere'], true), ipucu));
  document.body.append(panel);

  panel.addEventListener('cancel', (o) => { o.preventDefault(); kapat(); });
  panel.addEventListener('click', (o) => { if (o.target === panel) kapat(); }); // perdeye dokun
  document.addEventListener('kaan-secim', () => { tazele(); });
  tutamacSurukle(tutamac);
  surgu();
}

/** Gerçek sürgü: hapın her yerine basınca tutamaç oraya atlar, parmağı/fareyi izler, bırakınca en yakın durağa yaylı oturur.
 *  Kilitli bölgede sürükleme direnir; bırakınca en_fazla'ya döner ve plan ipucu çıkar. Klavye: oklar, Home, End. */
function surgu() {
  const dz = () => veri.efor.duraklar;
  const ham = (x) => { const r = yol.getBoundingClientRect(); const w = top.offsetWidth || 20; return (x - r.left - w / 2) / Math.max(1, r.width - w); };
  const yakin = (f) => dz().reduce((b, x) => (Math.abs(oran(x.deger) - f) < Math.abs(oran(b.deger) - f) ? x : b)).deger;
  const direnc = (f) => { const fk = oran(eforEnFazla()); const k = Math.max(0, Math.min(1, f)); return k <= fk ? k : fk + Math.min((k - fk) * 0.3, 0.05); };
  let aktif = false; let son = 0; let x0 = 0; let tasindi = false;
  const git = (x) => {
    son = ham(x);
    cubuk.style.setProperty('--d', direnc(son));
    durumYaz(Math.min(yakin(son), eforEnFazla()));
  };
  cubuk.addEventListener('pointerdown', (o) => {
    if (o.button) return;
    aktif = true; tasindi = false; x0 = o.clientX;
    cubuk.setPointerCapture(o.pointerId);
    top.focus({ preventScroll: true });
    git(o.clientX); // basılan yere atla (yaylı)
    o.preventDefault();
  });
  cubuk.addEventListener('pointermove', (o) => {
    if (!aktif) return;
    if (!tasindi && Math.abs(o.clientX - x0) > 3) { tasindi = true; cubuk.classList.add('surukle'); }
    git(o.clientX);
  });
  const birak = () => {
    if (!aktif) return;
    aktif = false;
    cubuk.classList.remove('surukle');
    degerGir(yakin(son));
  };
  cubuk.addEventListener('pointerup', birak);
  cubuk.addEventListener('pointercancel', birak);
  top.addEventListener('keydown', (o) => {
    const d = eforDeger(); const lo = dz()[0].deger; const hi = dz().at(-1).deger;
    let y = null;
    if (o.key === 'ArrowRight' || o.key === 'ArrowUp') y = d + 1;
    else if (o.key === 'ArrowLeft' || o.key === 'ArrowDown') y = d - 1;
    else if (o.key === 'Home') y = lo;
    else if (o.key === 'End') y = eforEnFazla();
    if (y == null) return;
    o.preventDefault();
    degerGir(Math.max(lo, Math.min(hi, y)));
  });
}

/** Telefonda sayfayı tutamaçtan aşağı sürükleyince kapatır; yeterince çekilmediyse yaylı geri döner. */
function tutamacSurukle(t) {
  let y0 = null; let dy = 0; let t0 = 0;
  t.addEventListener('pointerdown', (o) => { y0 = o.clientY; dy = 0; t0 = o.timeStamp; t.setPointerCapture(o.pointerId); panel.style.transition = 'none'; });
  t.addEventListener('pointermove', (o) => {
    if (y0 == null) return;
    dy = Math.max(0, o.clientY - y0);
    panel.style.transform = `translateY(${dy}px)`;
  });
  const bitir = (o) => {
    if (y0 == null) return;
    const hiz = dy / Math.max(1, o.timeStamp - t0);
    y0 = null;
    panel.style.transition = '';
    if (dy > 90 || hiz > 0.6) {
      panel.style.transition = azHareket() ? 'none' : 'transform 0.3s cubic-bezier(0.2, 0.8, 0.2, 1)';
      panel.style.transform = 'translateY(100%)';
      setTimeout(() => { panel.style.transform = ''; panel.style.transition = ''; bitisKapat(); }, azHareket() ? 0 : 300);
    } else panel.style.transform = '';
  };
  t.addEventListener('pointerup', bitir);
  t.addEventListener('pointercancel', bitir);
}

// Efor arttıkça tutamaçtan sola doğru süzülüp solan nokta/çizgiler (arka katman, tek canvas). Efor 1'de yok.
const PARCACIK = { 2: { hiz: 12, sn: 3, omur: 3 }, 3: { hiz: 24, sn: 7, omur: 3.2 }, 4: { hiz: 40, sn: 11, omur: 3.2 } }; // sn: saniyede doğan; en çok ~36 canlı
let pList = []; let pCiz = 0; let pSon = 0; let pBirik = 0;
function parcacikUyandir() {
  if (pCiz || !panel?.open || document.hidden || azHareket()) return;
  if (!(PARCACIK[cubuk.dataset.seviye] || pList.length)) return;
  pSon = performance.now(); pCiz = requestAnimationFrame(parcacikKare);
}
function parcacikDur() { cancelAnimationFrame(pCiz); pCiz = 0; pList = []; pBirik = 0; }
function parcacikKare(t) {
  pCiz = 0;
  if (!panel?.open || document.hidden) return;
  const dt = Math.min(0.05, (t - pSon) / 1000); pSon = t;
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const w = cubuk.offsetWidth; const h = cubuk.offsetHeight;
  if (parcacikKanvas.width !== Math.round(w * dpr) || parcacikKanvas.height !== Math.round(h * dpr)) { parcacikKanvas.width = Math.round(w * dpr); parcacikKanvas.height = Math.round(h * dpr); }
  const c = parcacikKanvas.getContext('2d');
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, w, h);
  const ayar = PARCACIK[cubuk.dataset.seviye];
  const tx = yol.offsetLeft + top.offsetLeft; // tutamacın sol kenarı (--d'yi yaylı geçişte de izler)
  if (ayar && pList.length < 36) {
    pBirik += ayar.sn * dt;
    while (pBirik >= 1 && pList.length < 36) {
      pBirik -= 1;
      pList.push({ x: tx + 4, y: 6 + Math.random() * (h - 12), v: ayar.hiz * (0.7 + Math.random() * 0.6), omur: ayar.omur * (0.8 + Math.random() * 0.4), yas: 0, cizgi: Math.random() < 0.4, b: 1 + Math.random() * 6 });
    }
  }
  c.fillStyle = c.strokeStyle = getComputedStyle(cubuk).getPropertyValue('--vurgu').trim() || '#4FD0BF';
  c.lineCap = 'round'; c.lineWidth = 1.2;
  pList = pList.filter((p) => {
    p.yas += dt; p.x -= p.v * dt;
    if (p.yas >= p.omur || p.x < 0) return false;
    const a = Math.min(1, p.yas / 0.25) * (1 - p.yas / p.omur) * Math.max(0, Math.min(1, (p.x - 44) / 56)) * 0.6; // yazının altında solar
    if (a < 0.01) return true;
    c.globalAlpha = a;
    const y = p.y + Math.sin(p.yas * 1.5 + p.b) * 1.5;
    if (p.cizgi) { c.beginPath(); c.moveTo(p.x, y); c.lineTo(p.x + 4 + p.b, y); c.stroke(); } else { c.beginPath(); c.arc(p.x, y, 0.8 + p.b / 6, 0, 6.3); c.fill(); }
    return true;
  });
  if (PARCACIK[cubuk.dataset.seviye] || pList.length) parcacikUyandir(); else c.clearRect(0, 0, w, h);
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) parcacikUyandir(); });

function konumla() {
  const genis = matchMedia('(min-width: 640px)').matches;
  if (!genis) { panel.style.left = panel.style.bottom = ''; return; }
  const r = $('efor_dugme').getBoundingClientRect(); // panel çipin üstünden çıkar: alt kenarı çipe değer, sol kenarı hizalı (çip panelin parçası gibi görünür)
  const w = Math.min(panel.offsetWidth || 352, innerWidth - 16);
  panel.style.left = `${Math.max(8, Math.min(r.left, innerWidth - w - 8))}px`;
  panel.style.bottom = `${innerHeight - r.top}px`;
  panel.style.setProperty('--cw', `${r.width}px`);
}

function bitisKapat() {
  if (!panel.open) return;
  panel.classList.remove('kapaniyor');
  panel.close();
  kapanis?.bitir(); kapanis = null;
  parcacikDur();
  $('efor_dugme').setAttribute('aria-expanded', 'false');
  $('efor_dugme').focus({ preventScroll: true });
}
export function kapat() {
  if (!panel?.open || panel.classList.contains('kapaniyor')) return;
  if (azHareket()) { bitisKapat(); return; }
  panel.classList.add('kapaniyor');
  setTimeout(bitisKapat, 200);
}

function ac() {
  if (!panel) panelKur();
  if (panel.open) { kapat(); return; }
  ipucu.hidden = true;
  kullanimTazele();
  ciz();
  panel.classList.remove('kapaniyor');
  panel.showModal();
  konumla();
  parcacikUyandir();
  $('efor_dugme').setAttribute('aria-expanded', 'true');
  kapanis = geriyleKapat(() => { kapanis = null; kapat(); });
  panel.querySelector('.mp-kart[aria-checked="true"]')?.focus({ preventScroll: true });
  yukle(); // kalan hak güncel olsun
}

export function eforBaslat() {
  $('efor_dugme').addEventListener('click', ac);
  oturumAbone((b) => { if (b) yukle(); });
  tazele();
  yukle();
}
