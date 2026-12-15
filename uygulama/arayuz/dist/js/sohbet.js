// Sohbet ekranı: mesajları "yazılı sayfa" düzeninde çizer, akışlı cevabı yazar, durdurma/yeniden deneme/kopyalama yapar.
import * as depo from './depo.js?v=20261207174954';
import { sohbetAkisi, ApiHatasi } from './api.js?v=20261207174954';
import { el, simge, isaret, tasYuzey, tohumdan, azHareket, bekle } from './gorunum.js?v=20261207174954';
import { ICERIK_ENFAZLA, MESAJ_ENFAZLA, MESGUL_BEKLEME_MS, MESGUL_DENEME, ORNEK_SORULAR, ILGI_SORULARI } from './sabitler.js?v=20261207174954';
import { kodCiz } from './kod.js?v=20261207174954';
import { kullanimVar } from './kullanim.js?v=20261207174954';
import { istekAlanlari, kaanaGec, kaanqOner, planArti, planlariAc } from './efor.js?v=20261207174954';
import { oturumHatasiniIsle, oturumYukle, oturumAbone } from './oturum.js?v=20261207174954';
import { degerlendirmeDugmeleri, paylasimOgesi, cevapBitti, kunyeYaz } from './geri_bildirim.js?v=20261207174954';
import { sesVar, okut, okunanMesaj, sustur, akisBasla, akisEkle, akisBitir } from './ses.js?v=20261207174954';
import { menuAc } from './menu.js?v=20261207174954';
import { cevabiPaylas } from './paylas_kart.js?v=20261207174954';
import { belgeKimligi, belgeMesgul, belgeUyar, belgeSuresiDoldu } from './belge.js?v=20261207174954';
import { kaynakliIstek, kaynakBolumu, kaynaklariTemizle, kaynakNotuTazele, aramaIskeleti } from './kaynak.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const HASSAS_NIYET = new Set(['kriz', 'destek', 'cocuk_guvenligi', 'tehlikeli']); // görevli satırı ve tür etiketi gösterilmez (§3)
const liste = $('mesaj_listesi');
const sayfa = $('sayfa');
const bos = $('bos');
const kutu = $('yazi_kutusu');
const form = $('yazi_form');
const gonderDugme = $('gonder');
const sayac = $('sayac');
const altaGit = $('alta_git');
const ust = $('ust');

/** mesaj nesnesi → ekrandaki öğeler */
const girisler = new Map();
/** Süren üretim: {sohbetId, kontrol, m, giris} — aynı anda en fazla bir tane (sunucuda tek kilit var). */
let uretim = null;
let yapiskan = true;
const dinleyenler = new Set();

export const uretiyorMu = () => uretim !== null;
export const uretimAbone = (fn) => dinleyenler.add(fn);
const uretimYay = () => dinleyenler.forEach((fn) => fn(uretim));

// ---------------------------------------------------------------- Kaydırma

function kaydirAlta(yumusak = true) {
  sayfa.scrollTo({ top: sayfa.scrollHeight, behavior: yumusak && !azHareket() ? 'smooth' : 'auto' });
}
let kaydirmaBekliyor = false;
function kaydirmaIste() {
  if (!yapiskan || kaydirmaBekliyor) return;
  kaydirmaBekliyor = true;
  requestAnimationFrame(() => { kaydirmaBekliyor = false; kaydirAlta(true); });
}
sayfa.addEventListener('scroll', () => {
  const uzak = sayfa.scrollHeight - sayfa.scrollTop - sayfa.clientHeight;
  yapiskan = uzak < 120;
  altaGit.hidden = uzak < 160;
  if (sayfa.scrollTop > 4) ust.setAttribute('data-kaydi', ''); else ust.removeAttribute('data-kaydi');
}, { passive: true });
altaGit.addEventListener('click', () => { yapiskan = true; kaydirAlta(true); });

// ---------------------------------------------------------------- Boş durum

function bosGizle() {
  if (bos.hidden || bos.classList.contains('cikiyor')) return;
  if (azHareket()) { bos.hidden = true; return; }
  // Boş ekranı olduğu yerde akıştan çıkar: mesajlar hemen yukarıdan başlasın, boş ekran solarak kaybolsun
  bos.style.cssText = `position:absolute;left:0;top:${bos.offsetTop}px;width:${bos.offsetWidth}px;height:${bos.offsetHeight}px`;
  bos.classList.add('cikiyor');
  setTimeout(() => {
    if (bos.classList.contains('cikiyor')) { bos.hidden = true; bos.classList.remove('cikiyor'); bos.style.cssText = ''; }
  }, 450);
}
function bosGoster() {
  bos.classList.remove('cikiyor');
  bos.style.cssText = '';
  bos.hidden = false; // display:none → block: giriş animasyonları yeniden oynar
}

// ---------------------------------------------------------------- Mesaj öğeleri

function mesajCiz(m, secenek = {}) {
  const kullanici = m.rol === 'kullanici';
  const govde = el('div', { class: 'mesaj-metin' });
  if (kullanici) govde.textContent = m.icerik || ''; // düz metin: model çıktısı asla innerHTML ile basılmaz (§6)
  else kodCiz(govde, m.icerik || ''); // kod blokları: kod.js yalnız kendi öğelerini kurar, metin textContent ile
  const art = el('article', { class: `mesaj mesaj-${kullanici ? 'kullanici' : 'asistan'}`, veri: { id: m.id } });
  const giris = { m, art, govde, svg: null, durumYazi: null, imlec: null };

  if (kullanici) {
    art.append(govde); // sağda, hafif zeminli balon (etiket yok)
  } else {
    // Cevap: etiketsiz, tam genişlikte serif metin; altında K simgesi (durumuna göre hareket eder) ve eylemler
    giris.svg = isaret(20, 'bekle', tohumdan(m.id));
    giris.durumYazi = el('span', { class: 'etiket-durum' });
    giris.alt = el('div', { class: 'mesaj-alt' }, giris.svg, giris.durumYazi);
    govde.lang = 'tr';
    art.append(govde, giris.alt);
    turUygula(giris);
    kaynaklariYerlestir(giris);
  }
  if (secenek.gir) art.classList.add('gir');
  if (secenek.sira != null) { art.style.setProperty('--sira', secenek.sira); art.classList.add('gir-gec'); }
  liste.append(art);
  girisler.set(m, giris);
  return giris;
}

/** Cevap türü (§3 `tur`): bilinen türler biçim alır, bilinmeyen tür normal cevap gibi kalır (§11). */
const TURLER = new Set(['model', 'kaynak_cumlesi', 'kural', 'sozluk', 'metin', 'canli']);
function turUygula(giris) {
  // Kriz ve destek cevabı (tur: kural) normal bir Kaan balonu gibi görünür: etiket, çerçeve, uyarı rengi yok (§3).
  const t = HASSAS_NIYET.has(giris.m.niyet) ? null : giris.m.tur;
  if (TURLER.has(t)) giris.art.dataset.tur = t; else delete giris.art.dataset.tur;
  giris.art.querySelector(':scope > .tur-etiket')?.remove();
  if (t === 'kural') {
    giris.govde.before(el('p', { class: 'tur-etiket' }, simge('bilgi'), el('span', {}, 'Bilgilendirme')));
  }
  gorevliYaz(giris);
}

/** Cevabı Kaan'ın hangi görevlisi verdi (§3 `gorevli`): araç satırının üstünde ince bir not (araçlar tek satırda kalsın). Krizde, hatada ve bilinmeyen değerde yok. */
const GOREVLILER = {
  bilig: ['Bilig kaynaklarda aradı', 'Bilig, Kaan\'ın kaynaklarda arayan görevlisi (Eski Türkçede "bilgi").'],
  belge: ['Belgene bakarak cevapladı', 'Cevap, eklediğin belgeden bulunan pasajlara dayanır. Belgede olmayan bir şeyi söylemesi gerekmez.'],
  ukus: ['Ukuş isteği tanıdı', 'Ukuş, Kaan\'ın isteği anlayan görevlisi (Eski Türkçede "anlayış").'],
};
function gorevliYaz(giris) {
  const m = giris.m;
  giris.art.querySelector(':scope > .gorevli')?.remove();
  const g = !HASSAS_NIYET.has(m.niyet) && m.durum !== 'hata' && m.durum !== 'uretiliyor' && GOREVLILER[m.gorevli];
  if (!g || !giris.alt) return;
  giris.alt.before(el('p', { class: 'gorevli', title: g[1] }, isaret(14, 'bekle', tohumdan(`${m.id}g`)), el('span', {}, g[0])));
}

/** Kaynak bölümünü (ya da "kaynak kullanılmadı" notunu) metnin hemen altına koyar; arama iskeletini kaldırır. */
function kaynaklariYerlestir(giris, { anim = false, bitti = true } = {}) {
  const m = giris.m;
  iskeletiKaldir(giris);
  const mevcut = giris.art.querySelector(':scope > .kaynaklar');
  if (mevcut && m.kaynaklar?.length) { kaynakNotuTazele(mevcut, m.tur); return; } // açılan kartlar korunur
  giris.art.querySelectorAll(':scope > .kaynaklar, :scope > .kaynak-yok').forEach((e) => e.remove());
  // Not yalnızca cevap bittiğinde: kaynaklar ilk olayda gelmezse "kullanılmadı" demek için bitişi bekle
  const kaynakli = bitti && (m.kaynakli || m.niyet === 'bilgi') && m.gorevli !== 'belge' && m.durum !== 'uretiliyor' && m.durum !== 'hata' && !!m.icerik;
  const b = kaynakBolumu({ kaynaklar: m.kaynaklar, tur: m.tur, kaynakli, anim });
  if (b) giris.govde.after(b);
}

function iskeletiKaldir(giris) {
  const i = giris.art.querySelector(':scope > .kaynak-iskelet');
  if (!i) return;
  if (azHareket()) { i.remove(); return; }
  i.classList.add('cik');
  setTimeout(() => i.remove(), 260);
}

function durumYaz(giris, metin) {
  const y = giris.durumYazi;
  if (!y) return;
  if (!metin) { y.textContent = ''; return; }
  y.textContent = metin;
  y.classList.remove('gir');
  void y.offsetWidth;
  y.classList.add('gir');
}

function parcaYaz(giris, metin) {
  if (!giris.imlec) giris.imlec = el('span', { class: 'imlec', 'aria-hidden': 'true' });
  if (giris.m.icerik.includes('`')) { kodCiz(giris.govde, giris.m.icerik); giris.govde.append(giris.imlec); return; } // kod/çit var: baştan kur (kapanmamış blok da kod)
  giris.govde.append(el('span', { class: 'parca' }, metin), giris.imlec);
}

function imleciKaldir(giris) {
  giris.imlec?.remove();
  giris.imlec = null;
}

function notuKaldir(giris) {
  giris.art.querySelectorAll('.mesaj-not, .mesaj-araclar').forEach((e) => e.remove());
}

async function kopyala(m, dugme) {
  let basarili = false;
  try {
    await navigator.clipboard.writeText(m.icerik);
    basarili = true;
  } catch {
    const g = el('textarea', { 'aria-hidden': 'true', tabindex: '-1' });
    g.value = m.icerik;
    g.style.cssText = 'position:fixed;opacity:0;pointer-events:none';
    document.body.append(g);
    g.select();
    try { basarili = document.execCommand('copy'); } catch { basarili = false; }
    g.remove();
  }
  const eskiAd = dugme.getAttribute('aria-label');
  dugme.replaceChild(simge(basarili ? 'tik' : 'kopyala'), dugme.querySelector('.simge'));
  dugme.setAttribute('aria-label', basarili ? 'Kopyalandı' : 'Kopyalanamadı');
  dugme.title = basarili ? 'Kopyalandı' : 'Kopyalanamadı';
  if (basarili) dugme.setAttribute('data-kopyalandi', '');
  setTimeout(() => {
    dugme.replaceChild(simge('kopyala'), dugme.querySelector('.simge'));
    dugme.setAttribute('aria-label', eskiAd);
    dugme.title = eskiAd;
    dugme.removeAttribute('data-kopyalandi');
  }, 1800);
}

/** Cevabı soru ile birlikte görsel kart yapıp paylaşır; indirildiyse düğme kısa süre ✓ gösterir. */
async function kartPaylas(m, dugme) {
  if (dugme.hasAttribute('aria-busy')) return;
  const msj = depo.aktif()?.mesajlar || [];
  const soru = msj.slice(0, Math.max(0, msj.indexOf(m))).findLast((x) => x.rol === 'kullanici')?.icerik || '';
  dugme.setAttribute('aria-busy', 'true');
  let sonuc = 'hata';
  try { sonuc = await cevabiPaylas({ soru, cevap: m.icerik, kimlik: String(m.id) }); } catch { /* aşağıda gösterilir */ }
  dugme.removeAttribute('aria-busy');
  if (sonuc === 'paylasildi' || sonuc === 'vazgecildi') return;
  const ad = dugme.getAttribute('aria-label');
  const eskiSimge = dugme.querySelector('.simge');
  const yeni = sonuc === 'indirildi' ? 'Görsel indirildi' : 'Görsel hazırlanamadı';
  dugme.replaceChild(simge(sonuc === 'indirildi' ? 'tik' : 'kapat'), eskiSimge);
  dugme.setAttribute('aria-label', yeni); dugme.title = yeni;
  if (sonuc === 'indirildi') dugme.setAttribute('data-kopyalandi', '');
  setTimeout(() => {
    dugme.replaceChild(eskiSimge, dugme.querySelector('.simge'));
    dugme.setAttribute('aria-label', ad); dugme.title = ad;
    dugme.removeAttribute('data-kopyalandi');
  }, 1800);
}

/** Mesaj eylemleri hep aynı biçimde: küçük, yalnızca ikonlu düğmeler (ad ipucu ve ekran okuyucu için etikette). */
/** KaanQ günlük hakkı doldu (403 kaanq_doldu): sohbet Kaan'la sürer; Artı değilse planlara yol. */
function kaanqDolduDugmeleri() {
  return el('span', { class: 'dugme-sira' },
    el('button', { type: 'button', class: 'metin-dugme birincil', onclick: () => { kaanaGec(); yenidenUret(); } }, el('span', {}, 'Kaan’a geç')),
    planArti() ? null : el('button', { type: 'button', class: 'metin-dugme', onclick: () => planlariAc() }, el('span', {}, 'Planları gör')));
}

function ikonDugme(ad, simgeAd, tikla) {
  return el('button', { type: 'button', class: 'simge-dugme kucuk', 'aria-label': ad, title: ad, onclick: tikla }, simge(simgeAd));
}

/** Biten Kaan mesajının altına durum notu ve araçlar (Kopyala / Yeniden üret) ekler. */
function altKisimCiz(giris, { anim = false } = {}) {
  const m = giris.m;
  notuKaldir(giris);
  if (m.durum === 'uretiliyor') return;

  const notlar = [];
  if (m.durum === 'durduruldu') notlar.push(el('div', { class: 'mesaj-not' }, '(durduruldu)'));
  if (m.durum === 'uzunluk') {
    notlar.push(el('div', { class: 'mesaj-not' }, m.hakKirpti
      ? (kullanimVar() ? 'Kalan kullanımın azaldığı için cevap kısa kesildi.' : 'Bugünkü hakkın azaldığı için cevap kısa kesildi; gece yarısı yenilenir.')
      : 'Cevap uzunluk sınırında kesildi. Efor düğmesinden daha yüksek bir durak seçebilirsin.'));
  }
  if (m.durum === 'kesildi' || m.durum === 'hata') {
    // sunucu dinleniyor: hata değil, bilgi notu (§3 "Sunucu dinlenmesi")
    const bilgi = m.durum === 'hata' && m.hataKod === 'dinleniyor';
    notlar.push(el('div', { class: bilgi ? 'mesaj-not bilgi' : 'mesaj-not hata', role: bilgi ? 'status' : 'alert' },
      m.hata || (m.durum === 'kesildi' ? 'Bağlantı koptu; cevap yarım kaldı.' : 'Bir sorun oluştu.'),
      // kota/askı durumunda yeniden denemek işe yaramaz: düğme gösterilmez
      m.hataKod === 'kaanq_doldu' ? kaanqDolduDugmeleri()
      : m.hataKod === 'kota_doldu' ? (!kullanimVar() || planArti() ? null : el('button', { type: 'button', class: 'metin-dugme', onclick: () => planlariAc() }, 'Planları gör'))
      : ['hesap_askida', 'giris_gerekli'].includes(m.hataKod) ? null
        : el('button', { type: 'button', class: 'metin-dugme', onclick: () => yenidenUret() }, simge('yenile'), el('span', {}, 'Yeniden dene'))));
  }
  if (m.oneriModel && giris.art.dataset.son !== undefined && (m.durum === 'tamam' || m.durum === 'uzunluk')) {
    notlar.push(el('div', { class: 'mesaj-not' }, el('button', { type: 'button', class: 'metin-dugme kenarli', onclick: () => { if (kaanqOner()) yenidenUret(); } }, 'KaanQ ile sor')));
  }
  const araclar = el('div', { class: 'mesaj-araclar' });
  if (m.icerik) {
    araclar.append(ikonDugme('Kopyala', 'kopyala', (o) => kopyala(m, o.currentTarget)));
    if (sesVar()) {
      const okunuyor = okunanMesaj() === m.id;
      const d = ikonDugme(okunuyor ? 'Okumayı durdur' : 'Sesli oku', okunuyor ? 'durdur' : 'ses', () => okut(m.id, m.icerik));
      if (okunuyor) d.setAttribute('data-okuyor', '');
      araclar.append(d);
    }
  }
  // 👍 / 👎 (girişli ve biten cevaplarda). Tıklayınca yalnızca bu satır yeniden çizilir, odak korunur.
  const sohbet = depo.aktif();
  const tazele = () => {
    const sira = [...giris.art.querySelectorAll('.mesaj-araclar button')].indexOf(document.activeElement);
    altKisimCiz(giris);
    if (sira >= 0) giris.art.querySelectorAll('.mesaj-araclar button')[sira]?.focus({ preventScroll: true });
  };
  const kayitli = sohbet && sohbet.mesajlar.includes(m) && m.durum !== 'kesildi';
  if (kayitli) araclar.append(...degerlendirmeDugmeleri(sohbet, m, tazele));
  // Az kullanılanlar ⋯ menüsünde: Yeniden üret (son cevap), Görsel olarak paylaş, Değerlendirme için paylaş
  if (m.icerik && m.durum !== 'kesildi') {
    const sonMu = giris.art.dataset.son !== undefined;
    const daha = ikonDugme('Diğer', 'daha', () => {
      const ogeler = [];
      if (sonMu) ogeler.push({ ad: 'Yeniden üret', simge: 'yenile', eylem: () => yenidenUret() });
      if (m.durum !== 'hata') ogeler.push({ ad: 'Görsel olarak paylaş', aciklama: 'Soru ve cevap Kaan kartı olur', simge: 'gorsel', odak: false, eylem: () => kartPaylas(m, daha) });
      const p = kayitli && m.durum !== 'hata' ? paylasimOgesi(sohbet, m, tazele, daha) : null;
      if (p) ogeler.push({ ayrac: true }, p);
      if (ogeler.length) menuAc({ tetik: daha, ogeler, yon: 'yukari', hizala: 'sol', ad: 'Cevap seçenekleri' });
    });
    daha.setAttribute('aria-haspopup', 'menu');
    daha.setAttribute('aria-expanded', 'false');
    araclar.append(daha);
  }
  if (anim) { notlar.forEach((n) => n.classList.add('gir')); araclar.classList.add('gir'); }
  giris.alt.before(...notlar);
  if (araclar.children.length) giris.alt.append(araclar);
}

/** Son kullanıcı mesajını düzenle: metin yerinde bir kutuya dönüşür; kaydedince sonrası silinir, cevap yeniden üretilir. */
function duzenle(giris) {
  const sohbet = depo.aktif();
  const m = giris.m;
  if (uretim || !sohbet) return;
  giris.art.querySelectorAll(':scope > .mesaj-araclar').forEach((e) => e.remove());
  const kutuEl = el('textarea', { class: 'duzenle-kutu', rows: '2', maxlength: String(ICERIK_ENFAZLA), 'aria-label': 'Mesajı düzenle' });
  kutuEl.value = m.icerik;
  const boyutla = () => { kutuEl.style.height = 'auto'; kutuEl.style.height = `${Math.min(kutuEl.scrollHeight, 240)}px`; };
  const iptal = () => { satir.remove(); kutuEl.replaceWith(giris.govde); altKisimlariYenile(); };
  const kaydet = () => {
    const yeni = kutuEl.value.trim();
    if (!yeni || yeni === m.icerik) { iptal(); return; }
    depo.mesajDuzenle(sohbet, m, yeni.slice(0, ICERIK_ENFAZLA));
    goster(sohbet);
    const a = depo.mesajEkle(sohbet, { rol: 'asistan', icerik: '', durum: 'uretiliyor' });
    const ag = mesajCiz(a, { gir: true });
    altKisimlariYenile();
    yapiskan = true;
    requestAnimationFrame(() => kaydirAlta(true));
    uret(sohbet, a, ag);
  };
  const satir = el('div', { class: 'mesaj-araclar duzenle-satir' },
    el('button', { type: 'button', class: 'metin-dugme birincil', onclick: kaydet }, simge('yukari'), el('span', {}, 'Kaydet ve gönder')),
    el('button', { type: 'button', class: 'metin-dugme', onclick: iptal }, 'Vazgeç'));
  kutuEl.addEventListener('input', boyutla);
  kutuEl.addEventListener('keydown', (o) => {
    if (o.key === 'Escape') { o.preventDefault(); o.stopPropagation(); iptal(); }
    else if (o.key === 'Enter' && !o.shiftKey && !o.isComposing) { o.preventDefault(); kaydet(); }
  });
  giris.govde.replaceWith(kutuEl);
  kutuEl.after(satir);
  boyutla();
  kutuEl.focus();
  kutuEl.setSelectionRange(kutuEl.value.length, kutuEl.value.length);
}

/** Son Kaan mesajını işaretle ve tüm biten mesajların alt kısmını tazele. */
function altKisimlariYenile(yeni = null) {
  // Düzenle düğmesi yalnızca son kullanıcı mesajında ve üretim yokken
  const kullanicilar = [...girisler.values()].filter((g) => g.m.rol === 'kullanici');
  kullanicilar.forEach((g) => g.art.querySelectorAll(':scope > .mesaj-araclar:not(.duzenle-satir)').forEach((e) => e.remove()));
  const sonK = kullanicilar.at(-1);
  if (sonK && !uretim && !sonK.art.querySelector('.duzenle-kutu')) {
    sonK.art.append(el('div', { class: 'mesaj-araclar' }, ikonDugme('Düzenle', 'kalem', () => duzenle(sonK))));
  }
  const asistanlar = [...girisler.values()].filter((g) => g.m.rol === 'asistan');
  asistanlar.forEach((g) => g.art.removeAttribute('data-son'));
  asistanlar.at(-1)?.art.setAttribute('data-son', '');
  for (const g of asistanlar) altKisimCiz(g, { anim: g === yeni });
}

// ---------------------------------------------------------------- Gösterim

export function goster(sohbet) {
  girisler.clear();
  liste.replaceChildren();
  const ms = sohbet.mesajlar;
  if (!ms.length) {
    bosGoster();
  } else {
    bos.hidden = true;
    bos.classList.remove('cikiyor');
    bos.style.cssText = '';
    const bas = Math.max(0, ms.length - 8);
    ms.forEach((m, i) => {
      const g = mesajCiz(m, { sira: i >= bas ? i - bas : null });
      if (m.rol === 'asistan') {
        if (uretim && uretim.m === m) { // süren üretim: ekrana yeniden bağla
          uretim.giris = g;
          g.svg.dataset.durum = 'yaz';
          durumYaz(g, 'yazıyor…');
          if (m.icerik) parcaYaz(g, m.icerik);
        } else if (m.durum === 'uretiliyor') {
          m.durum = 'kesildi';
        }
      }
    });
    altKisimlariYenile();
  }
  yapiskan = true;
  requestAnimationFrame(() => kaydirAlta(false));
  arayuzTazele();
}

// ---------------------------------------------------------------- Gönderme ve üretim

function gecmisiHazirla(sohbet, hedef) {
  const dizi = [];
  for (const x of sohbet.mesajlar) {
    if (x === hedef) break;
    if (x.durum === 'hata' || !x.icerik) continue;
    dizi.push({ rol: x.rol, icerik: x.icerik.slice(0, ICERIK_ENFAZLA) });
  }
  const son = dizi.slice(-MESAJ_ENFAZLA); // sistem mesajı gönderilmez: sunucu varsayılanı ekler (§3)
  while (son.length && son[0].rol === 'asistan') son.shift();
  return son;
}

function hataMetni(h) {
  if (h instanceof ApiHatasi) {
    if (h.kod === 'mesgul') return h.sirada
      ? 'Kaan şu an çok yoğun; iki dakika içinde sıra sana gelmedi. Biraz sonra tekrar dene.'
      : 'Kaan hâlâ başka bir isteğe cevap veriyor. Biraz sonra tekrar deneyin.';
    if (h.kod === 'hazir_degil') return 'Kaan hâlâ hazırlanıyor. Biraz sonra tekrar deneyin.';
    if (h.kod === 'dinleniyor') return h.message || 'Kaan şu an dinleniyor. Birkaç dakika sonra tekrar dene.';
    return h.message;
  }
  return 'Beklenmeyen bir sorun oluştu. Biraz sonra tekrar deneyin.';
}

/** Sıra olayı metni: 1 → sıradaki sensin; N → N. sıra; 0 → yazmaya başlıyor. */
function siraMetni(n) {
  if (n <= 0) return 'yazıyor…';
  if (n === 1) return 'sıradaki sensin…';
  return `sıradasın · ${n}. sıra`;
}

async function geriSayim(giris, kod, deneme, sinyal) {
  const metin = kod === 'hazir_degil'
    ? 'Kaan hazırlanıyor, birazdan tekrar denenecek'
    : 'Kaan başka bir isteğe cevap veriyor, birazdan tekrar denenecek';
  const bar = el('div', { class: 'geri-sayim', style: `--sure-gs:${MESGUL_BEKLEME_MS}ms` }, el('i'));
  const not = el('div', { class: 'mesaj-not gir' }, MESGUL_DENEME > 1 ? `${metin} (${deneme}/${MESGUL_DENEME})` : metin, bar);
  giris.alt.before(not);
  try { await bekle(MESGUL_BEKLEME_MS, sinyal); } finally { not.remove(); }
}

async function uret(sohbet, m, giris) {
  const kontrol = new AbortController();
  uretim = { sohbetId: sohbet.id, kontrol, m, giris };
  m.durum = 'uretiliyor';
  m.icerik = '';
  delete m.hata;
  delete m.hataKod;
  delete m.tur;
  delete m.niyet;
  delete m.gorevli;
  delete m.kaynaklar;
  delete m.hakKirpti;
  delete m.oneriModel;
  m.kaynakli = kaynakliIstek(); // anahtar açıksa bu istek kaynaklı gider (varsayılan kapalı, §11)
  if (!m.kaynakli) delete m.kaynakli;
  notuKaldir(giris);
  giris.art.querySelectorAll(':scope > .kaynaklar, :scope > .kaynak-yok, :scope > .kaynak-iskelet').forEach((e) => e.remove());
  turUygula(giris);
  giris.govde.textContent = '';
  giris.imlec = null;
  liste.querySelectorAll('.mesaj-kullanici > .mesaj-araclar').forEach((e) => e.remove()); // üretim sırasında düzenleme yok
  liste.setAttribute('aria-busy', 'true'); // ekran okuyucu: cevap yazılırken parça parça değil, bitince bir kerede okunsun
  arayuzTazele();
  uretimYay();

  akisBasla(m.id); // sesli okuma "her cevapta" açıksa cümleler geldikçe okunur
  const G = () => uretim.giris; // sohbet değiştirilirse öğeler yeniden kurulur
  let sonuc = 'tamam';
  let deneme = 0;
  let ilk = true;
  let sirada = false; // sıra beklediyse süre aşımında yeniden denenmez (yeniden deneme sırayı arkaya atar, §3)

  const arama = () => m.kaynakli && ilk && !m.kaynaklar;
  for (;;) {
    G().svg.dataset.durum = 'dusun';
    durumYaz(G(), arama() ? 'kaynaklar aranıyor…' : 'yazıyor…');
    if (arama() && !G().art.querySelector(':scope > .kaynak-iskelet')) G().govde.after(aramaIskeleti());
    try {
      let bitti = false;
      let neden = 'dur';
      const mesajlar = gecmisiHazirla(sohbet, m);
      const ayar = depo.ayarlariAl();
      if (ayar.sicaklik == null) delete ayar.sicaklik; // §3: göndermeyin, model kendi önerisini kullanır
      if (m.kaynakli) ayar.kaynakli = true;
      delete ayar.en_fazla_token; Object.assign(ayar, istekAlanlari()); // model + efor; efor cevap uzunluğunu belirler, en_fazla_token gitmez
      kunyeYaz(m, ayar); // model sürümü ve ayarlar cevapla saklanır (paylaşılırsa değerlendirmede gerekir)
      const belgeId = belgeKimligi();
      if (belgeId) ayar.belge_id = belgeId; // kunyeden sonra: belge kimliği kayda girmez
      for await (const olay of sohbetAkisi({ mesajlar, ayar, sinyal: kontrol.signal })) {
        if (olay.kirpildi) m.hakKirpti = true;
        if (Number.isInteger(olay.sira)) { // üretim sırası (§3): N = önündeki istek sayısı; 0 = sıra geldi
          sirada = sirada || olay.sira > 0;
          durumYaz(G(), siraMetni(olay.sira));
        }
        if (Array.isArray(olay.kaynaklar)) { // ilk olay: kaynaklar (token'lardan önce)
          m.kaynaklar = kaynaklariTemizle(olay.kaynaklar);
          kaynaklariYerlestir(G(), { anim: true, bitti: false });
          if (ilk) durumYaz(G(), 'yazıyor…');
          depo.kaydetGec();
          kaydirmaIste();
        }
        if (typeof olay.parca === 'string' && olay.parca) {
          if (ilk) { ilk = false; G().svg.dataset.durum = 'yaz'; iskeletiKaldir(G()); if (m.kaynakli && !m.kaynaklar) durumYaz(G(), 'yazıyor…'); }
          m.icerik += olay.parca;
          parcaYaz(G(), olay.parca);
          akisEkle(m.id, olay.parca);
          depo.kaydetGec();
          kaydirmaIste();
        }
        if (olay.bitti) {
          bitti = true;
          neden = olay.bitis_nedeni;
          if (typeof olay.tur === 'string' && olay.tur) m.tur = olay.tur.slice(0, 40);
          if (typeof olay.niyet === 'string' && olay.niyet) m.niyet = olay.niyet.slice(0, 40); // bilinmeyen değer zararsız (§3)
          if (typeof olay.gorevli === 'string' && olay.gorevli) m.gorevli = olay.gorevli.slice(0, 20); // null = Kaan'ın kendisi
          if (olay.oneri_model === 'kaanq-1') m.oneriModel = 'kaanq-1'; // uç: bu soru KaanQ ile daha iyi gider
        }
      }
      if (!bitti) throw new ApiHatasi('baglanti_koptu', 'Bağlantı koptu.');
      if (!m.icerik) {
        sonuc = 'hata';
        m.hata = 'Kaan bu sefer bir şey yazamadı. Soruyu başka türlü sormayı deneyin.';
      } else {
        sonuc = neden === 'uzunluk' ? 'uzunluk' : 'tamam';
      }
      break;
    } catch (h) {
      if (kontrol.signal.aborted) { sonuc = 'durduruldu'; break; }
      const hata = h instanceof ApiHatasi ? h : new ApiHatasi('sunucu_hatasi', hataMetni(h));
      if (sirada) hata.sirada = true;
      if ((hata.kod === 'mesgul' || hata.kod === 'hazir_degil') && !m.icerik && !sirada && deneme < MESGUL_DENEME) {
        deneme += 1;
        try { await geriSayim(G(), hata.kod, deneme, kontrol.signal); } catch { sonuc = 'durduruldu'; break; }
        continue;
      }
      if (hata.kod === 'belge_yok') { belgeSuresiDoldu(); hata.message = 'Belgenin süresi doldu. Belgeyi yeniden ekleyip sorunu tekrar sor.'; }
      else if (hata.kod === 'belge_hazir_degil') hata.message = 'Belge henüz hazır değil. Birazdan tekrar sor.';
      else if (hata.kod === 'baglam_asildi') hata.message = 'Soru ve belge birlikte sığmadı. Daha kısa sor ya da yeni sohbet aç.';
      sonuc = m.icerik ? 'kesildi' : 'hata';
      m.hata = hataMetni(hata);
      m.hataKod = hata.kod;
      oturumHatasiniIsle(hata); // giriş gerekli → giriş ekranı; kota doldu → gösterge
      break;
    }
  }

  // ---- bitiş
  if (sonuc === 'tamam' || sonuc === 'uzunluk') akisBitir(m.id); else if (okunanMesaj() === m.id) sustur();
  liste.removeAttribute('aria-busy');
  const son = uretim.giris;
  uretim = null;
  imleciKaldir(son);
  iskeletiKaldir(son);
  durumYaz(son, '');
  if (sonuc === 'durduruldu' && !m.icerik) {
    // hiçbir şey yazılmadan durduruldu: boş mesajı kaldır
    depo.mesajSil(sohbet, m);
    girisler.delete(m);
    son.art.classList.add('cik');
    setTimeout(() => son.art.remove(), 380);
    depo.mesajBitti(sohbet);
    arayuzTazele();
    uretimYay();
    altKisimlariYenile();
    return;
  }
  m.durum = sonuc;
  turUygula(son);
  kaynaklariYerlestir(son, { anim: true });
  const sarsil = (sonuc === 'hata' || sonuc === 'kesildi') && m.hataKod !== 'dinleniyor';
  son.svg.dataset.durum = sarsil ? 'hata' : 'bekle';
  if (sarsil) setTimeout(() => { son.svg.dataset.durum = 'bekle'; }, 1400);
  altKisimlariYenile(son);
  depo.mesajBitti(sohbet);
  if (sonuc === 'tamam' || sonuc === 'uzunluk' || sonuc === 'durduruldu') oturumYukle(); // kalan hakkı tazele
  if (sonuc === 'tamam' || sonuc === 'uzunluk') cevapBitti(sohbet, m, () => { if (son.art.isConnected) altKisimCiz(son); }); // rıza açıksa paylaş
  // Parça öğelerini tek metne indir (DOM küçülsün); animasyon bittikten sonra
  setTimeout(() => {
    if (son.art.isConnected && m.icerik && !(uretim && uretim.m === m)) kodCiz(son.govde, m.icerik);
  }, 1500);
  kaydirmaIste();
  arayuzTazele();
  uretimYay();
}

/** Örnek soru düğmesinden sohbete uçan kopya (FLIP benzeri). */
function ucus(kaynak, hedef) {
  if (!kaynak || !hedef || azHareket()) return;
  const a = kaynak.getBoundingClientRect();
  const b = hedef.getBoundingClientRect();
  if (!a.width || !b.width) return;
  const klon = el('div', { class: 'ucan', 'aria-hidden': 'true' }, kaynak.textContent);
  klon.style.left = `${a.left + 16}px`;
  klon.style.top = `${a.top + 9}px`;
  klon.style.whiteSpace = 'nowrap';
  document.body.append(klon);
  hedef.animate([{ opacity: 0 }, { opacity: 0, offset: 0.7 }, { opacity: 1 }], { duration: 650, easing: 'ease-out' });
  const oran = 16 / 15;
  klon.animate([
    { transform: 'translate(0, 0) scale(1)', opacity: 1, color: 'var(--vurgu)' },
    { transform: `translate(${b.left - a.left - 16}px, ${b.top - a.top - 9}px) scale(${oran})`, opacity: 1, offset: 0.78 },
    { transform: `translate(${b.left - a.left - 16}px, ${b.top - a.top - 9}px) scale(${oran})`, opacity: 0, color: 'var(--murekkep)' },
  ], { duration: 650, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)' }).finished.then(() => klon.remove(), () => klon.remove());
}

export function gonder(metin, kaynak = null) {
  if (belgeMesgul()) { belgeUyar(); return false; }
  let temiz = (metin || '').trim();
  if (!temiz || uretim) return false;
  sustur(); // yeni soru: okunan cevap susar
  if (temiz.length > ICERIK_ENFAZLA) temiz = temiz.slice(0, ICERIK_ENFAZLA);
  const sohbet = depo.aktif() || depo.yeniSohbet();
  const k = depo.mesajEkle(sohbet, { rol: 'kullanici', icerik: temiz });
  const a = depo.mesajEkle(sohbet, { rol: 'asistan', icerik: '', durum: 'uretiliyor' });
  bosGizle();
  const kg = mesajCiz(k, { gir: !kaynak });
  const ag = mesajCiz(a, { gir: true });
  altKisimlariYenile();
  yapiskan = true;
  if (kaynak) ucus(kaynak, kg.govde); // konum henüz sabit: kaydırmadan önce ölç
  requestAnimationFrame(() => kaydirAlta(true));
  uret(sohbet, a, ag);
  return true;
}

export function yenidenUret() {
  if (uretim) return;
  sustur();
  const sohbet = depo.aktif();
  const son = sohbet?.mesajlar.at(-1);
  if (!son || son.rol !== 'asistan') return;
  const eski = girisler.get(son);
  depo.mesajSil(sohbet, son);
  girisler.delete(son);
  if (eski) { eski.art.classList.add('cik'); setTimeout(() => eski.art.remove(), 350); }
  const a = depo.mesajEkle(sohbet, { rol: 'asistan', icerik: '', durum: 'uretiliyor' });
  const ag = mesajCiz(a, { gir: true });
  altKisimlariYenile();
  yapiskan = true;
  requestAnimationFrame(() => kaydirAlta(true));
  uret(sohbet, a, ag);
}

export function durdur() {
  uretim?.kontrol.abort();
}
export const uretilenSohbet = () => uretim?.sohbetId ?? null;

// ---------------------------------------------------------------- Yazı alanı

function kutuyuBoyutla() {
  const onceki = kutu.offsetHeight;
  kutu.style.transition = 'none';
  kutu.style.height = 'auto';
  const tam = kutu.scrollHeight;
  const h = Math.min(tam, 176);
  kutu.style.height = `${onceki}px`;
  void kutu.offsetHeight;
  kutu.style.transition = '';
  kutu.style.height = `${h}px`;
  kutu.style.overflowY = tam > 176 ? 'auto' : 'hidden';
}

export function arayuzTazele() {
  const yaziyor = uretim !== null;
  const bosMu = !kutu.value.trim();
  gonderDugme.dataset.mod = yaziyor ? 'durdur' : 'gonder';
  gonderDugme.setAttribute('aria-label', yaziyor ? 'Durdur' : 'Gönder');
  gonderDugme.setAttribute('aria-disabled', String(!yaziyor && bosMu));
  gonderDugme.title = yaziyor ? 'Durdur (Esc)' : 'Gönder (Enter)';
  const n = kutu.value.length;
  if (n >= ICERIK_ENFAZLA - 300) {
    sayac.hidden = false;
    sayac.textContent = `${n.toLocaleString('tr-TR')} / ${ICERIK_ENFAZLA.toLocaleString('tr-TR')}`;
    if (n >= ICERIK_ENFAZLA) sayac.setAttribute('data-sinir', ''); else sayac.removeAttribute('data-sinir');
  } else {
    sayac.hidden = true;
  }
}

export function sohbetBaslat() {
  tasYuzey($('gonder_tas'));
  // Giriş/rıza değişince ya da paylaşım silinince cevap altındaki düğmeler tazelenir
  let imza = '';
  oturumAbone((b) => {
    const yeni = JSON.stringify([!!b, b?.riza]); // kota sayacı değişince değil, yalnızca giriş/rıza değişince
    if (yeni !== imza) { imza = yeni; altKisimlariYenile(); }
  });
  document.addEventListener('kaan-paylasim', () => altKisimlariYenile());
  document.addEventListener('kaan-ses', () => altKisimlariYenile()); // hoparlör ⇄ durdur düğmesi
  // Örnek sorular
  const oneriler = $('oneriler');
  // Havuz: önce seçilen ilgiler sırayla harmanlanır, sonra kalan ilgiler; "Başka öneriler" 4'er ilerler, sıra bu cihazda hatırlanır
  // (her açılışta da bir sonraki 4'lü gelir, kullanıcı hep aynı soruları görmesin).
  let oneriSira = 0;
  try { oneriSira = Number(localStorage.getItem('kaan.oneri-sira')) || 0; } catch { /* 0 */ }
  const havuzKur = () => {
    let ilgi = [];
    try { ilgi = JSON.parse(localStorage.getItem('kaan.ilgi') || '[]'); } catch { /* yok */ }
    const once = (Array.isArray(ilgi) ? ilgi : []).filter((k) => ILGI_SORULARI[k]);
    const sira = [...once, ...Object.keys(ILGI_SORULARI).filter((k) => !once.includes(k))];
    const liste = [];
    const harmanla = (anahtarlar) => {
      const h = anahtarlar.map((k) => ILGI_SORULARI[k]);
      for (let i = 0; h.some((x) => x[i]); i++) h.forEach((x) => { if (x[i] && !liste.includes(x[i])) liste.push(x[i]); });
    };
    harmanla(once.length ? once : sira);
    harmanla(sira);
    for (const s of ORNEK_SORULAR) if (!liste.includes(s)) liste.push(s);
    return liste;
  };
  const onerileriYaz = () => {
    const liste = havuzKur();
    const bas = ((oneriSira * 4) % liste.length + liste.length) % liste.length;
    const secilen = Array.from({ length: Math.min(4, liste.length) }, (_, i) => liste[(bas + i) % liste.length]);
    oneriler.replaceChildren(...secilen.map((s, i) => el('li', {},
      el('button', { type: 'button', class: 'oneri', style: `--sira:${i}`, onclick: (o) => { if (!uretim) gonder(s, o.currentTarget); } }, s))));
  };
  // kaydedilen = bir sonraki açılışta gösterilecek 4'lü (hep bir ilerisi)
  const siraKaydet = () => { try { localStorage.setItem('kaan.oneri-sira', String(oneriSira + 1)); } catch { /* sorun değil */ } };
  onerileriYaz();
  siraKaydet();
  document.addEventListener('kaan-ilgi', () => { oneriSira = 0; siraKaydet(); onerileriYaz(); });
  $('oneri_yenile')?.addEventListener('click', (o) => {
    oneriSira += 1;
    siraKaydet();
    oneriler.setAttribute('data-yenile', '');
    onerileriYaz();
    const s = o.currentTarget.querySelector('.simge');
    s?.animate?.([{ transform: 'rotate(0)' }, { transform: 'rotate(360deg)' }], { duration: 500, easing: 'cubic-bezier(.2,.8,.2,1)' });
  });

  kutu.addEventListener('input', () => { kutuyuBoyutla(); arayuzTazele(); });
  // Klavye açıkken araç düğmelerine (gönder, mikrofon, efor) dokunmak yazı alanının odağını ÇALMASIN: odak gidince klavye kapanır ve
  // gizli uyarı satırı geri gelir, kutu yukarı kayar, parmak kalktığında düğme altında olmaz → dokunuş boşa gider (telefonda ölçüldü
  // 2026-11-13: click hedefi form oluyordu). Odak yazı alanında kalır; mesaj gönderince klavye de açık kalır (sohbet uygulamaları gibi).
  kutu.closest('.yazi-kutu')?.querySelectorAll('.yazi-arac button').forEach((d) => d.addEventListener('mousedown', (o) => {
    if (document.activeElement === kutu) o.preventDefault();
  }));
  // Yazı kutusunun boş yerine (alt satır, kenarlar) dokununca da klavye açılsın: yazı alanı kutunun yalnız üst kısmı (telefonda ölçüldü)
  kutu.closest('.yazi-kutu')?.addEventListener('click', (o) => {
    if (o.target === kutu || o.target.closest('button, a, input, select, label, [role="menu"]')) return;
    kutu.focus();
  });
  kutu.addEventListener('keydown', (o) => {
    // Enter gönder, Shift+Enter satır; yazım yöntemi (IME) sürerken gönderme
    if (o.key === 'Enter' && !o.shiftKey && !o.isComposing) {
      o.preventDefault();
      form.requestSubmit();
    }
  });
  form.addEventListener('submit', (o) => {
    o.preventDefault();
    if (uretim) { durdur(); return; }
    if (gonder(kutu.value)) {
      kutu.value = '';
      kutuyuBoyutla();
      arayuzTazele();
    }
  });
  document.addEventListener('keydown', (o) => {
    if (o.key !== 'Escape' || !uretim) return;
    if (document.querySelector('dialog[open]') || document.getElementById('uygulama').dataset.cekmece === 'acik') return;
    durdur();
  });
  kutuyuBoyutla();
  arayuzTazele();
}

export function yaziyaOdaklan() {
  kutu.focus({ preventScroll: true });
}
