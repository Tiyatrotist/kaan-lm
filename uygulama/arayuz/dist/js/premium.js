// Ayarlar → Hesap ve güvenlik içindeki Plan bölümü ve Dürüm Endeksi (products/PREMIUM_SOZLESMESI.md §4). Sunucu: kapı /v1/abonelik/*.
// Kapı yolu yoksa ya da cevap bozuksa bölümler "şu an gösterilemiyor" durumuna düşer; sayfanın kalanı etkilenmez.
// Ödeme bugün kapalı: bu dosya yalnız durumu gösterir. Satın alma kodu (playIleSatinAl) hazır ama HİÇBİR yerden çağrılmaz.
import * as api from './api.js?v=20261207174954';
import { cevapUstSinirYaz } from './depo.js?v=20261207174954';
import { el } from './gorunum.js?v=20261207174954';
import { oturumBilgisi, oturumAbone } from './oturum.js?v=20261207174954';
import { uygulamaPaketi } from './ses.js?v=20261207174954';
import { kullanimKap, kullanimVar } from './kullanim.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const PAKET_ADRES = 'https://play.google.com/store/account/subscriptions';   // sku'suz genel abonelikler sayfası
const PAKET = 'tr.com.tiyatrotist.kaan';   // products/mobil-kabuk/app/build.gradle.kts applicationId
const PLAY_ADRES = 'https://play.google.com/billing';

const uygulamadaMi = () => !!uygulamaPaketi() || 'getDigitalGoodsService' in window;
const TL = new Intl.NumberFormat('tr-TR', { minimumFractionDigits: 2 });
const para = (n) => `₺${TL.format(n)}`;
const tarih = (iso) => { const d = new Date(iso); return Number.isNaN(+d) ? '' : d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' }); };
const ayYaz = (ay, kisa = false) => {
  const [y, m] = String(ay).split('-').map(Number);
  return m ? new Date(y, m - 1, 1).toLocaleDateString('tr-TR', { month: kisa ? 'short' : 'long', year: 'numeric' }) : String(ay);
};
const sayi = (n) => Number(n).toLocaleString('tr-TR');

// ---------------------------------------------------------------- Play satın alma (HAZIR, BAĞLI DEĞİL)
// Kapı açılış kapısı geçilip /v1/abonelik/durum → odeme_acik true olunca "geç" düğmelerine bağlanır; o zamana dek çağrılmaz.
// urunId: planlar[].urun_id ("kaan_baslangic_aylik" ya da "kaan_arti_aylik").
export async function playIleSatinAl(urunId) {
  const servis = await window.getDigitalGoodsService(PLAY_ADRES);
  const [urun] = await servis.getDetails([urunId]);
  const istek = new PaymentRequest(
    [{ supportedMethods: PLAY_ADRES, data: { sku: urunId } }],
    { total: { label: urun.title, amount: { currency: urun.price.currency, value: urun.price.value } } },
  );
  const yanit = await istek.show();
  await api.playDogrula(urunId, yanit.details.token);   // sunucu doğrular; istemcinin "aldım" demesine güvenilmez
  await yanit.complete('success');
}

// ---------------------------------------------------------------- Ortak: yükleme / hata durumları
const iskelet = () => el('div', { class: 'prem-iskelet', 'aria-hidden': 'true' }, el('i'), el('i'), el('i'));

/** Hata gövdesi: girişsiz (401) ile "gösterilemiyor" ayrılır. */
function hataKarti(h, tekrar) {
  const giris = h?.durum === 401;
  return el('div', { class: 'prem-kart prem-bos' },
    el('p', { class: 'prem-bos-baslik' }, giris ? 'Önce giriş yap' : 'Şu an gösterilemiyor'),
    el('p', { class: 'ipucu' }, giris ? 'Bu bilgi hesabına bağlı; giriş yaptıktan sonra görünür.' : 'Bu bölüm şu an açılamadı. Biraz sonra tekrar dene; sohbetini etkilemez.'),
    giris ? null : el('button', { type: 'button', class: 'metin-dugme', onclick: tekrar }, 'Tekrar dene'));
}

// ---------------------------------------------------------------- Plan bölümü (Hesap ve güvenlik içinde)
let abonelik = null;

/** Plana göre cevap uzunluğu üst sınırı (yeni biçimdeki `ozellikler` dizisi); alınamazsa ya da eski biçimdeyse 300. */
function sinirUygula(d) {
  const k = Array.isArray(d?.ozellikler) ? d.ozellikler.find((o) => o?.alan === 'en_fazla_cevap_token' && o.hazir !== false) : null;
  cevapUstSinirYaz(Number(k?.deger));
}
let sinirDeneme = 0;
async function sinirTazele() {
  if (Date.now() - sinirDeneme < 300000) return;   // oturum her tazelendiğinde değil, en çok 5 dakikada bir
  sinirDeneme = Date.now();
  try { sinirUygula(await api.abonelikDurum()); } catch { /* 300'de kal */ }
}

// Özellik alanı → madde metni. Değeri olmayan (0 / false) alan madde sayılmaz; bilinmeyen alan gizlenir.
const MADDE = {
  gunluk_token: (v) => `Günde ${sayi(v)} token`,
  sira_onceligi: (v) => (v >= 2 ? 'Sırada en önde' : v === 1 ? 'Sırada öncelik' : null),
  en_fazla_cevap_token: (v) => `${sayi(v)} tokene kadar cevap`,
  yetenek_secimi: (v) => (v ? 'Yetenek seçimi' : null),
  orkestra: (v) => (v ? 'Orkestra' : null),
  ceren_cozunurluk: (v) => `${v}p görsel`,
  ceren_gunluk_gorsel: (v) => `Günde ${sayi(v)} Ceren görseli`,
  ses_gunluk_dakika: (v) => `Günde ${sayi(v)} dk sesli sohbet`,
  erken_erisim: (v) => (v ? 'Yeni özelliklere erken erişim' : null),
};
const KISA = { ucretsiz: 'Kaan’ı tanımak için', baslangic: 'Her gün kullananlar için', arti: 'En çok kullananlar için' };
const GEC = { baslangic: 'Kaan Başlangıç’a geç', arti: 'Kaan Artı’ya geç' };
const ALT_AD = { ucretsiz: 'Ücretsiz’deki', baslangic: 'Kaan Başlangıç’taki' };

/** Özellikleri {alan: {deger, hazir}} yapar. Yeni biçim: dizi; eski kapı: düz nesne (hepsi hazır sayılır). */
function ozellikHaritasi(oz) {
  if (Array.isArray(oz)) return Object.fromEntries(oz.filter((o) => o && o.alan).map((o) => [o.alan, { deger: o.deger, hazir: o.hazir !== false }]));
  if (oz && typeof oz === 'object') return Object.fromEntries(Object.entries(oz).map(([k, v]) => [k, { deger: v, hazir: true }]));
  return {};
}

/** Kullanım maddesi: yeni kapıda pencere_sinir ve hafta_sinir gelir; ücretsizin katı olarak yazılır. Eski kapıda (gunluk_token) yok. */
function kullanimMaddesi(oz, taban) {
  const ps = oz.pencere_sinir; const ts = taban?.pencere_sinir;
  if (!ps || !oz.hafta_sinir || !(Number(ts?.deger) > 0)) return null;
  const kat = Number(ps.deger) / Number(ts.deger);
  return { yazi: kat === 1 ? 'Ücretsiz kullanım' : `${kat.toLocaleString('tr-TR', { maximumFractionDigits: 1 })} kat kullanım`, not: '5 saatlik ve haftalık sınırla', hazir: ps.hazir };
}

/** Kart maddeleri: alt plandan farklı olanlar (alt yoksa hepsi); hazır olanlar önce; en çok 6. `hazir` her zaman API'den. */
function maddeler(p, alt, taban) {
  const oz = ozellikHaritasi(p.ozellikler);
  const azOz = alt ? ozellikHaritasi(alt.ozellikler) : {};
  const liste = Object.entries(MADDE).filter(([a]) => a in oz && (!alt || oz[a].deger !== azOz[a]?.deger))
    .map(([a, bicim]) => ({ yazi: bicim(oz[a].deger), hazir: oz[a].hazir })).filter((m) => m.yazi);
  const ku = kullanimMaddesi(oz, ozellikHaritasi(taban?.ozellikler));
  if (ku) liste.unshift(ku);
  return [...liste.filter((m) => m.hazir), ...liste.filter((m) => !m.hazir)].slice(0, 6);
}

function planKarti(p, alt, d, seviye, app, taban) {
  const mevcut = p.ad === d.plan;
  const ad = p.gorunen_ad || p.ad;
  let eylem = null;
  if (mevcut) eylem = el('button', { type: 'button', class: 'pl-dugme', disabled: true }, 'Mevcut planın');
  else if (p.seviye > seviye) {
    eylem = el('button', { type: 'button', class: 'pl-dugme', disabled: true },
      ...(app ? [GEC[p.ad] || `${ad} planına geç`, el('span', { class: 'prem-yakinda' }, 'Yakında')] : ['Uygulamadan alınır']));
  } else if (p.ad !== 'ucretsiz') eylem = el('p', { class: 'pl-not' }, 'Planını Google Play’den değiştirebilirsin');
  const liste = maddeler(p, alt, taban).map((m) => el('li', { class: m.hazir ? '' : 'pl-yakinda' }, m.yazi, m.not ? el('small', { class: 'pl-alt' }, m.not) : null, m.hazir ? null : el('small', {}, 'yakında')));
  return el('article', { class: 'pl-kart', ...(mevcut ? { 'aria-current': 'true' } : {}) },
    el('h3', { class: 'pl-ad' }, ad, mevcut ? el('span', { class: 'prem-rozet prem-mevcut' }, 'Mevcut planın') : null),
    KISA[p.ad] ? el('p', { class: 'pl-kisa' }, KISA[p.ad]) : null,
    p.ad === 'ucretsiz' ? el('p', { class: 'pl-fiyat' }, '₺0')
      : typeof p.fiyat_tl === 'number' ? el('p', { class: 'pl-fiyat' }, para(p.fiyat_tl), el('small', {}, ' / ay'))
      : el('p', { class: 'pl-fiyat pl-fiyat-yok' }, 'Fiyat yakında belli olacak'),
    el('p', { class: 'pl-odeme' }, p.ad !== 'ucretsiz' && typeof p.fiyat_tl === 'number' ? 'Ödeme henüz açık değil.' : '\u00a0'),
    el('div', { class: 'pl-eylem' }, eylem),
    alt ? el('p', { class: 'pl-ustu' }, `${ALT_AD[alt.ad] || 'Alt plandaki'} her şey, artı:`) : null,
    el('ul', { class: 'pl-liste' }, ...liste));
}

/** "Planın" kısa kartı + Planlar katmanının içeriği. */
export function premiumCiz(d) {
  const ucretli = d.plan !== 'ucretsiz';
  $('prem_ad').textContent = d.gorunen_ad || (ucretli ? 'Ücretli plan' : 'Ücretsiz');
  $('prem_test_rozet').hidden = !(ucretli && d.saglayici === 'test');
  const t = ucretli && d.bitis ? tarih(d.bitis) : '';
  $('prem_tarih').textContent = d.durum === 'iptal' ? `Bitiş: ${t} · o tarihe kadar açık` : d.saglayici === 'test' ? `Bitiş: ${t}` : `Yenileme: ${t}`;  // test kaydı yenilenmez
  $('prem_tarih').hidden = !t;
  hakYaz();

  const not = ucretli && d.durum === 'iptal' ? 'Aboneliğin iptal edildi; bitiş tarihine kadar açık kalır.'
    : ucretli && d.durum === 'odeme_sorunu' ? 'Son ödemende bir sorun var. Google Play’de ödeme yöntemini kontrol et.' : '';
  $('prem_durum_not').textContent = not;
  $('prem_durum_not').hidden = !not;

  // iptal/yönetim yolu: ücretli planda. Test kaydında sku yok → genel abonelikler sayfası
  $('prem_yonet').hidden = !ucretli;
  if (ucretli) {
    const sku = d.saglayici !== 'test' && d.urun_id ? `?${new URLSearchParams({ sku: d.urun_id, package: PAKET })}` : '';
    $('prem_yonet_bag').href = PAKET_ADRES + sku;
  }

  // planlar: yalnız yeni biçimde (planlar alanı varsa); eski kapı cevabında "Planları gör" gizlenir
  const planlar = (Array.isArray(d.planlar) ? d.planlar.filter((p) => p && p.ad) : []).sort((a, b) => a.seviye - b.seviye);
  $('planlar_ac').hidden = !planlar.length;
  const seviye = planlar.find((p) => p.ad === d.plan)?.seviye ?? 0;
  const app = uygulamadaMi();
  $('planlar_kart').replaceChildren(...planlar.map((p, i) => planKarti(p, planlar[i - 1], d, seviye, app, planlar.find((x) => x.ad === 'ucretsiz'))));
  $('prem_test').hidden = !(d.test_modu && oturumBilgisi()?.kullanici?.rol === 'yonetici');
}

/** Bugünkü kalan hak: /v1/ben kota alanları, hesap kartındaki çubuk kalıbıyla. */
function hakYaz() {
  const b = oturumBilgisi();
  const var_ = b && b.token_toplam != null && !kullanimVar();   // yeni kapıda iki çubuk gösterilir
  $('prem_hak_kap').hidden = !var_;
  if (!var_) return;
  $('prem_hak_cubuk').style.transform = `scaleX(${b.token_toplam ? Math.max(0, b.token_kalan) / b.token_toplam : 0})`;
  $('prem_hak').textContent = b.token_kalan > 0 ? `Bugün ${sayi(b.token_kalan)} / ${sayi(b.token_toplam)} token` : 'Bugünkü hakkın doldu';
}

// ---- Planlar katmanı: telefonda tam ekran, masaüstünde geniş pencere. Esc / geri tuşu / kapat düğmesi; kapanınca odak "Planları gör"e döner.
function planlarAc() {
  const k = $('planlar');
  k.classList.remove('kapaniyor');
  if (!k.open) k.showModal();
  k.querySelector('.pl-ic').scrollTop = 0;
}
function planlarKapat() {
  const k = $('planlar');
  if (!k.open || k.classList.contains('kapaniyor')) return;
  k.classList.add('kapaniyor');
  setTimeout(() => { k.classList.remove('kapaniyor'); k.close(); }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 240);
}

/** Sohbetteki model/efor panelinden: planlar görünümünü açar (Ayarlar'ı hiç açmamış olsa da kartlar yüklenir). */
export async function planlariGoster() {
  if (!abonelik) await premiumYukle();
  if (abonelik) planlarAc();
}

async function premiumYukle() {
  const ilk = !abonelik;
  if (ilk) { $('prem_icerik').hidden = true; $('prem_yuk').replaceChildren(iskelet()); }
  try {
    const d = await api.abonelikDurum();
    if (!d || typeof d !== 'object' || typeof d.plan !== 'string') throw new Error('beklenmeyen');
    abonelik = d;
    sinirUygula(d);
    $('prem_yuk').replaceChildren();
    $('prem_icerik').hidden = false;
    premiumCiz(d);
  } catch (h) {
    abonelik = null;
    $('prem_icerik').hidden = true;
    $('prem_yuk').replaceChildren(hataKarti(h, premiumYukle));
  }
}

async function testSatinAl(plan) {
  const dugmeler = document.querySelectorAll('#prem_test button[data-plan]');
  const ileti = $('prem_test_ileti');
  dugmeler.forEach((b) => { b.disabled = true; });
  ileti.hidden = true;
  try {
    await api.testSatinAl(plan);
    await premiumYukle();
  } catch (h) {
    ileti.textContent = h?.durum === 403 ? 'Test aboneliği şu an kapalı.' : 'Test aboneliği alınamadı.';
    ileti.hidden = false;
  }
  dugmeler.forEach((b) => { b.disabled = false; });
}

// ---------------------------------------------------------------- Dürüm Endeksi sayfası
const SVG = 'http://www.w3.org/2000/svg';
const sv = (ad, ozellik = {}, ...cocuk) => {
  const e = document.createElementNS(SVG, ad);
  for (const [k, v] of Object.entries(ozellik)) e.setAttribute(k, v);
  e.append(...cocuk);
  return e;
};

const PLAN_AD = { baslangic: 'Kaan Başlangıç', arti: 'Kaan Artı' };

/** İki plan fiyatı (₺) zaman çizgisi. Tahmini aylar kesikli çizgi + boş nokta. */
export function grafikCiz(gecmis) {
  const G = 320, Y = 168, sol = 46, sag = 12, ust = 12, alt = 26;
  const seri = [{ ad: 'bas', alan: 'baslangic' }, { ad: 'arti', alan: 'arti' }].map((x) => ({ ...x, v: gecmis.map((g) => g[x.alan]) }));
  const tum = seri.flatMap((x) => x.v);
  let en = Math.min(...tum), cok = Math.max(...tum);
  if (cok - en < 1) { cok += 1; en -= 1; }
  const x = (i) => sol + (i * (G - sol - sag)) / (gecmis.length - 1);
  const y = (v) => ust + ((cok - v) * (Y - ust - alt)) / (cok - en);
  const tl = (v) => `₺${Math.round(v).toLocaleString('tr-TR')}`;
  const svg = sv('svg', { viewBox: `0 0 ${G} ${Y}`, class: 'prem-grafik', role: 'img',
    'aria-label': `${ayYaz(gecmis[0].ay)} ile ${ayYaz(gecmis.at(-1).ay)} arasında Kaan Başlangıç ${para(gecmis[0].baslangic)} → ${para(gecmis.at(-1).baslangic)}, Kaan Artı ${para(gecmis[0].arti)} → ${para(gecmis.at(-1).arti)}.` });
  for (const v of [en, cok]) {
    svg.append(sv('line', { x1: sol, x2: G - sag, y1: y(v), y2: y(v), class: 'g-izgara' }));
    const t = sv('text', { x: sol - 6, y: y(v) + 4, class: 'g-yazi', 'text-anchor': 'end' });
    t.textContent = tl(v);
    svg.append(t);
  }
  [0, gecmis.length - 1].forEach((i) => {
    const t = sv('text', { x: x(i), y: Y - 6, class: 'g-yazi', 'text-anchor': i === 0 ? 'start' : 'end' });
    t.textContent = ayYaz(gecmis[i].ay, true);
    svg.append(t);
  });
  for (const s of seri) {
    for (let i = 1; i < gecmis.length; i++) {
      svg.append(sv('line', { x1: x(i - 1), y1: y(s.v[i - 1]), x2: x(i), y2: y(s.v[i]), class: `g-cizgi g-${s.ad}${gecmis[i].tahmini ? ' g-tahmin' : ''}` }));
    }
    s.v.forEach((v, i) => svg.append(sv('circle', { cx: x(i), cy: y(v), r: 3.5, class: `g-nokta g-${s.ad}${gecmis[i].tahmini ? ' g-tahmin' : ''}` })));
  }
  return svg;
}

const kart = (...c) => el('div', { class: 'prem-kart' }, ...c);

export function endeksCiz(d) {
  if (d.durum === 'bekleniyor') {
    return [
      el('div', { class: 'prem-kart prem-bos' },
        el('p', { class: 'prem-bos-baslik' }, 'İlk ölçüm bekleniyor'),
        el('p', { class: 'satir-ad' }, d.mesaj || ''),
      ),
      el('p', { class: 'bolum-not' }, 'Fiyat, bir dürüm parası civarındadır. TÜFE lokanta ve konaklama enflasyonuyla güncellenir; dönem başlarında değişir.'),
    ];
  }
  const planlar = Object.entries(d.planlar || {}).filter(([, p]) => typeof p?.guncel_fiyat === 'number');
  if (d.durum !== 'hazir' || !planlar.length || !Array.isArray(d.gecmis) || !d.gecmis.length) throw new Error('beklenmeyen');
  const cikti = [el('div', { class: 'prem-ikili' }, ...planlar.map(([ad, p]) => kart(
    el('p', { class: 'ipucu' }, PLAN_AD[ad] || ad),
    el('p', { class: 'prem-fiyat' }, para(p.guncel_fiyat), el('small', {}, ' / ay')),
    p.referans ? el('p', { class: 'ipucu' }, `≈ bir ${p.referans}`) : null)))];
  const g = d.gecmis;
  const ikiFiyat = (x) => `${para(x.baslangic)} · ${para(x.arti)}`;
  if (g.length < 2) cikti.push(kart(el('p', { class: 'satir-ad' }, 'Geçmiş'), el('p', { class: 'ipucu' }, `${ayYaz(g[0].ay)}: ${ikiFiyat(g[0])}`)));
  else {
    cikti.push(kart(
      el('p', { class: 'satir-ad' }, 'Fiyat geçmişi'),
      grafikCiz(g),
      el('div', { class: 'prem-anahtar' }, el('span', { class: 'prem-a-bas' }, 'Kaan Başlangıç'), el('span', { class: 'prem-a-arti' }, 'Kaan Artı'),
        g.some((x) => x.tahmini) ? el('span', { class: 'prem-a-tahmin' }, 'Boş nokta: tahmini') : null)));
  }
  if (d.dayanak) cikti.push(el('p', { class: 'bolum-not' }, el('strong', {}, 'Dayanak: '), d.dayanak));
  if (d.yontem) cikti.push(el('p', { class: 'bolum-not' }, el('strong', {}, 'Yöntem: '), d.yontem));
  return cikti;
}

async function endeksYukle() {
  const kap = $('durum_icerik');
  if (!kap.children.length) kap.replaceChildren(iskelet());
  try {
    const d = await api.durumEndeksi();
    kap.replaceChildren(...endeksCiz(d));
    $('ozet_durum').textContent = d.durum === 'hazir' && typeof d.planlar?.baslangic?.guncel_fiyat === 'number' ? `${TL.format(d.planlar.baslangic.guncel_fiyat)}’dan` : '';
  } catch (h) {
    $('ozet_durum').textContent = '';
    kap.replaceChildren(hataKarti(h, endeksYukle));
  }
}

// ---------------------------------------------------------------- Bağlama
export function premiumBaslat({ endeksiAc }) {
  oturumAbone((b) => { if (b) sinirTazele(); if (abonelik) hakYaz(); });
  $('prem_kullanim').append(kullanimKap(['pencere', 'hafta']));
  $('planlar_ac').addEventListener('click', planlarAc);
  $('planlar_geri').addEventListener('click', planlarKapat);
  $('planlar_kapat').addEventListener('click', planlarKapat);
  $('planlar').addEventListener('cancel', (o) => { o.preventDefault(); planlarKapat(); });
  $('planlar').addEventListener('click', (o) => { if (o.target === $('planlar')) planlarKapat(); });
  $('planlar_endeks').addEventListener('click', () => { planlarKapat(); setTimeout(endeksiAc, 250); });
  $('ayarlar').addEventListener('ayar-sayfa', (o) => {
    if (o.detail === 'hesap_karti') premiumYukle();
    else if (o.detail === 'ayar_durum') endeksYukle();
  });
  $('prem_test').addEventListener('click', (o) => { const b = o.target.closest('button[data-plan]'); if (b) testSatinAl(b.dataset.plan); });
  $('durum_ac').addEventListener('click', endeksiAc);
}
