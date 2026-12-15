// Sesli okuma: Kaan'ın cevabını cihazın kendi Türkçe sesiyle (speechSynthesis) cümle cümle okur; ses sunucuya gitmez.
// Akış sürerken biten her cümle sıraya girer → cevap bitmeden okuma başlar (eski Android uygulamasındaki Okuyucu'nun karşılığı).
// İleride "Kaan'ın kendi sesi" (MOBIL_PLANI.md) aynı arayüzle buraya takılır.
import { dinlemeyiAc, kopruHazirla } from './kopru.js?v=20261207174954';

const AYAR_ANAHTAR = 'kaan-ses';
const VARSAYILAN = { oku: 'sesle', hiz: 1, hemen: false };   // oku: 'kapali' | 'sesle' (sesle sorulan cevap okunur) | 'her'
const UYGULAMA_ANAHTAR = 'kaan-uygulama';   // sessionStorage: Android uygulamasının paket adı (TWA ilk açılışta referrer verir)
const KISALTMA = new Set(['dr', 'prof', 'doç', 'doc', 'av', 'sn', 'vb', 'vs', 'örn', 'orn', 'bkz', 'yy', 'mö', 'ms', 'st', 'no', 'alb', 'org', 'gen', 'yrd', 'öğr', 'ögr', 'uzm', 'op', 'bk', 'çev', 'yay', 'haz']);

export const sesVar = () => typeof window !== 'undefined' && 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;

/**
 * Metindeki BİTMİŞ cümleleri ayırır: [cümleler, kalan]. Sınır: . ! ? … (ardından boşluk) ya da satır sonu.
 * Kısaltma ("Dr. Ali") ve sıra sayısı ("1. Dünya Savaşı") sınır sayılmaz; "3.5" boşluksuz olduğu için zaten bölünmez.
 */
export function cumleBol(metin) {
  const cumleler = [];
  let bas = 0;
  const desen = /([.!?…]+)["'”’)\]]*(\s+)|\n+/g;
  let e;
  while ((e = desen.exec(metin))) {
    if (e[1] === '.') {
      const onceki = metin.slice(bas, e.index).split(/\s+/).at(-1) || '';
      const kelime = onceki.toLocaleLowerCase('tr').replace(/^[("'“‘]+/, '');
      if (KISALTMA.has(kelime) || /^\d+$/.test(kelime) || /^\p{L}$/u.test(kelime)) continue;
    }
    const c = metin.slice(bas, e.index + e[0].length).trim();
    if (c) cumleler.push(c);
    bas = e.index + e[0].length;
  }
  return [cumleler, metin.slice(bas)];
}

// Okunacak metinden işaretleme ve okunmaması gereken parçalar atılır (yalnız cevap metni okunur)
const temizle = (s) => s.replace(/[*_#`>|~]+/g, ' ').replace(/\s+/g, ' ').trim();

export function sesAyari() {
  try {
    const g = JSON.parse(localStorage.getItem(AYAR_ANAHTAR) || 'null');
    if (g && typeof g === 'object') {
      return { oku: ['kapali', 'sesle', 'her'].includes(g.oku) ? g.oku : VARSAYILAN.oku, hiz: Math.min(1.6, Math.max(0.7, Number(g.hiz) || 1)), hemen: g.hemen === true };
    }
  } catch { /* varsayılan */ }
  return { ...VARSAYILAN };
}
export function sesAyariKaydet(a) {
  try { localStorage.setItem(AYAR_ANAHTAR, JSON.stringify(a)); } catch { /* sorun değil */ }
}

let okunan = null;      // şu an okunan mesajın kimliği (yoksa null)
let akisKalan = null;   // akışla okunurken henüz cümleye dönüşmemiş kısım
let bekleyen = 0;       // sıradaki söyleyiş sayısı
let nesil = 0;          // sustur() eski söyleyişlerin olaylarını geçersiz kılar
const yay = () => document.dispatchEvent(new CustomEvent('kaan-ses', { detail: { okunan } }));

function turkceSes() {
  const sesler = speechSynthesis.getVoices();
  return sesler.find((s) => /^tr([-_]|$)/i.test(s.lang) && s.localService) || sesler.find((s) => /^tr([-_]|$)/i.test(s.lang)) || null;
}

function soyle(cumle) {
  const metin = temizle(cumle);
  if (!metin) return;
  const s = new SpeechSynthesisUtterance(metin);
  s.lang = 'tr-TR';
  const ses = turkceSes();
  if (ses) s.voice = ses;
  s.rate = sesAyari().hiz;
  const n = nesil;
  bekleyen += 1;
  s.onboundary = (o) => { if (n === nesil && o.name !== 'sentence') document.dispatchEvent(new Event('kaan-ses-kelime')); };   // sesli sohbet küresi kelimeyle vurur
  // dokunuş olmadan okuma (Android Chrome: uygulamadan dönüşte) engellenebilir → sesli sohbet "okumam için dokun" der
  s.onerror = (o) => { if (n === nesil && o?.error === 'not-allowed') document.dispatchEvent(new CustomEvent('kaan-ses-engel', { detail: { okunan } })); s.onend(); };
  s.onend = () => {
    if (n !== nesil) return;
    bekleyen -= 1;
    if (bekleyen <= 0 && akisKalan === null) { okunan = null; yay(); }   // akış bitti ve sıra boşaldı
  };
  try { speechSynthesis.speak(s); } catch { s.onend(); }   // tarayıcı reddederse düğme "okuyor"da takılı kalmasın
}

/** Okumayı hemen keser (yeni mesaj, başka sohbet, uygulama arka plana geçince). */
export function sustur() {
  if (!sesVar()) return;
  nesil += 1;
  bekleyen = 0;
  akisKalan = null;
  speechSynthesis.cancel();
  if (okunan !== null) { okunan = null; yay(); }
}

export const okunanMesaj = () => okunan;

/** Bitmiş bir cevabı baştan okur (cevap altındaki hoparlör düğmesi). Aynı mesaj okunuyorsa susturur. */
export function okut(kimlik, metin) {
  if (!sesVar()) return;
  const ayni = okunan === kimlik;
  sustur();
  if (ayni) return;
  const [cumleler, kalan] = cumleBol(`${metin}\n`);
  if (!cumleler.length && !kalan.trim()) return;
  okunan = kimlik;
  yay();
  cumleler.forEach(soyle);
  if (kalan.trim()) soyle(kalan);
  if (!bekleyen) { okunan = null; yay(); }
}

let sesliMod = false;       // sesli sohbet modu açıkken her cevap okunur (okuma ayarından bağımsız)
export const sesliModAyarla = (acik) => { sesliMod = !!acik; };
let bastir = false;        // uygulamadaki sesli sohbette cevabı Dinle ekranı okur: sayfa okumasın (iki ses üst üste binmesin)
export const okumaBastir = (b) => { bastir = !!b; };
let sesleSoruldu = false;   // son soru mikrofonla mı geldi ("Sesle sorunca" okuma için)
export const sesliSoruIsaretle = () => { sesleSoruldu = true; };

/** Akışlı cevap: ayar "her" (ya da soru sesle geldiyse "sesle") ise okumaya başlar; dönüş: okunacak mı. */
export function akisBasla(kimlik) {
  const oku = sesAyari().oku;
  const sesle = sesleSoruldu;
  sesleSoruldu = false;
  if (bastir || !sesVar() || !(sesliMod || oku === 'her' || (oku === 'sesle' && sesle))) return false;
  sustur();
  okunan = kimlik;
  akisKalan = '';
  yay();
  return true;
}
export function akisEkle(kimlik, parca) {
  if (okunan !== kimlik || akisKalan === null) return;
  const [cumleler, kalan] = cumleBol(akisKalan + parca);
  akisKalan = kalan;
  cumleler.forEach(soyle);
}
export function akisBitir(kimlik) {
  if (okunan !== kimlik || akisKalan === null) return;
  const kalan = akisKalan;
  akisKalan = null;
  if (kalan.trim()) soyle(kalan);
  if (bekleyen <= 0) { okunan = null; yay(); }
}

/** Ayarlar → "Sesli okuma" bölümünü bağlar (tarayıcı desteklemiyorsa bölüm gizli kalır). */
export function sesBaslat() {
  const grup = document.getElementById('ses_grubu');
  const hemen = document.getElementById('ses_hemen');
  if (hemen) {
    hemen.closest('.ses-hemen').hidden = !mikrofonVar();
    hemen.addEventListener('change', () => sesAyariKaydet({ ...sesAyari(), hemen: hemen.checked }));
  }
  if (!sesVar()) {   // okuma yok ama mikrofon varsa yalnız "hemen gönder" görünür
    if (grup && mikrofonVar()) { grup.hidden = false; grup.querySelectorAll('.ses-okuma').forEach((e) => { e.hidden = true; }); }
    return;
  }
  if (grup) grup.hidden = false;
  speechSynthesis.getVoices();   // bazı tarayıcılarda ses listesi ilk çağrıda dolmaya başlar
  const hiz = document.getElementById('ses_hiz');
  const hizYaz = () => { document.getElementById('ses_hiz_deger').textContent = `${sesAyari().hiz.toLocaleString('tr-TR', { minimumFractionDigits: 1 })}×`; };
  const yaz = () => {
    const a = sesAyari();
    document.querySelectorAll('input[name="ses_oku"]').forEach((r) => { r.checked = r.value === a.oku; });
    if (hiz) hiz.value = a.hiz;
    if (hemen) hemen.checked = a.hemen;
    hizYaz();
  };
  yaz();
  document.querySelectorAll('input[name="ses_oku"]').forEach((r) => r.addEventListener('change', () => {
    sesAyariKaydet({ ...sesAyari(), oku: r.value });
    if (r.value === 'kapali') sustur();
  }));
  hiz?.addEventListener('input', () => { sesAyariKaydet({ ...sesAyari(), hiz: Number(hiz.value) }); hizYaz(); });
  document.getElementById('ayarlar')?.addEventListener('toggle', yaz);
  document.addEventListener('visibilitychange', () => { if (document.hidden) sustur(); });
  addEventListener('pagehide', sustur);
}

// ---------------------------------------------------------------- Konuşarak sorma (mikrofon)
// Android uygulamasında: uygulamanın cihaz içi tanıyıcısı (mobil-kabuk Dinle.java; ses telefondan çıkmaz), sonuç ?soru=…&ses=1 ile döner.
// Uygulama dışında: tarayıcının ses tanıması (Chrome → Google, Safari → Apple sunucuları; gizlilik metni §"Sesli soru").
// Brave'de tarayıcı tanıması tanımlı görünür ama çalışmaz → yalnız uygulamada.

export function uygulamaPaketi() {
  try {
    const r = document.referrer;
    if (r.startsWith('android-app://')) {
      const p = r.slice(14).split('/')[0];
      if (/^tr\.com\.tiyatrotist\.kaan(\.deneme)?$/.test(p)) sessionStorage.setItem(UYGULAMA_ANAHTAR, p);
    }
    return sessionStorage.getItem(UYGULAMA_ANAHTAR);
  } catch { return null; }
}
export const Taniyici = () => (typeof window !== 'undefined' && !navigator.brave && (window.SpeechRecognition || window.webkitSpeechRecognition)) || null;
export const mikrofonVar = () => !!(uygulamaPaketi() || Taniyici());

let tanima = null;   // tarayıcı tanıması sürerken SpeechRecognition nesnesi

/** Mikrofon düğmesini bağlar. kutu: yazı alanı; gonder(metin) → gönderildiyse true. */
export function mikrofonBaslat({ dugme, kutu, gonder }) {
  if (!dugme || !mikrofonVar()) return;
  dugme.hidden = false;
  if (uygulamaPaketi()) kopruHazirla();
  const durum = (dinliyor) => { dugme.setAttribute('aria-pressed', String(dinliyor)); dugme.setAttribute('aria-label', dinliyor ? 'Dinlemeyi bitir' : 'Konuşarak sor'); dugme.title = dugme.getAttribute('aria-label'); };
  durum(false);
  dugme.addEventListener('click', () => {
    sustur();
    const paket = uygulamaPaketi();
    if (paket) {   // uygulamanın Dinle ekranı; söz köprüyle gelir (kopru.js), köprü yoksa #soru=…&ses=1 ile (ana.js)
      dinlemeyiAc(paket, 'tek', (tur, metin) => {
        if (tur !== 'soru' || !metin.trim()) return;
        const onceki = kutu.value.trim() ? `${kutu.value.trim()} ` : '';
        kutu.value = onceki + metin.trim();
        kutu.dispatchEvent(new Event('input', { bubbles: true }));
        sesliSoruIsaretle();
        if (sesAyari().hemen && gonder(kutu.value)) return;
      });
      return;
    }
    if (tanima) { tanima.stop(); return; }
    const T = Taniyici();
    const t = new T();
    t.lang = 'tr-TR';
    t.interimResults = true;
    t.continuous = false;
    const onceki = kutu.value.trim() ? `${kutu.value.trim()} ` : '';
    let son = '';
    t.onresult = (o) => {
      son = [...o.results].map((r) => r[0].transcript).join('');
      kutu.value = onceki + son;
      kutu.dispatchEvent(new Event('input', { bubbles: true }));
    };
    t.onerror = (o) => {
      if (o.error === 'not-allowed' || o.error === 'service-not-allowed') kutu.placeholder = 'Mikrofon izni verilmedi.';
      else if (o.error === 'no-speech') kutu.placeholder = 'Seni duyamadım. Yeniden dene.';
      else if (o.error !== 'aborted') kutu.placeholder = 'Ses tanınamadı. Yeniden dene.';
    };
    t.onend = () => {
      tanima = null;
      durum(false);
      setTimeout(() => { kutu.placeholder = "Kaan'a yaz…"; }, 2500);
      if (!son.trim()) return;
      sesliSoruIsaretle();
      if (sesAyari().hemen && gonder(kutu.value)) return;
      kutu.focus();
    };
    try { t.start(); tanima = t; durum(true); kutu.placeholder = 'Dinliyorum…'; } catch { tanima = null; }
  });
}

/** Uygulamadan dönen sesli soru (?ses=1): işaretle; "Konuşunca hemen gönder" açıksa gönderilmesi gerektiğini söyler. */
export function sesliGelenSoru() {
  sesliSoruIsaretle();
  return sesAyari().hemen;
}
