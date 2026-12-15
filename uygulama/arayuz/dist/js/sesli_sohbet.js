// Sesli sohbet modu: konuşursun → Kaan cevabı sesli okur → kendiliğinden yeniden dinler. Telefona bakmadan karşılıklı konuşma.
// Mesajlar açık sohbete normal yazılır (çıkınca hepsi orada). Durumlar: dinliyor · dusunuyor · konusuyor · bekliyor · hata.
// Tarayıcıda: tarayıcının ses tanıması, tam döngü (dokunmadan). Android uygulamasında: uygulamanın cihaz içi "Dinle" ekranı
// köprüyle (kopru.js) açık kalır: söz sunucu üzerinden gelir, cevap metni Dinle'ye gider, Dinle cihazda okuyup yeniden dinler.
// Sayfa yeniden yüklenmez; Dinle'yi açmak için yalnız ilk dokunuş gerekir. Köprü kurulamazsa eski yol (her tur bir dokunuş).
import { gonder as mesajGonder, uretimAbone, uretiyorMu } from './sohbet.js?v=20261207174954';
import * as depo from './depo.js?v=20261207174954';
import { sesVar, sustur, okut, okunanMesaj, sesliModAyarla, sesliSoruIsaretle, uygulamaPaketi, Taniyici, mikrofonVar, okumaBastir } from './ses.js?v=20261207174954';
import { dinlemeyiAc, dinleyeYaz, kopruVar, kopruKapat, kopruHazirla } from './kopru.js?v=20261207174954';
import { tasYuzey, azHareket } from './gorunum.js?v=20261207174954';
import { geriyleKapat } from './geri.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const DURUM_METNI = {
  dinliyor: 'Dinliyorum…',
  dusunuyor: 'Düşünüyorum…',
  konusuyor: 'Konuşuyorum · sözümü kesmek için dokun',
  bekliyor: 'Konuşmak için dokun',
  duraklatildi: 'Dinleme duraklatıldı',
};

let acik = false;
let durum = 'bekliyor';
let tanima = null;          // tarayıcı tanıması
let bekledigim = null;      // gönderdiğim sorunun cevap mesajı (kimlik)
let geri = null;
let izleme = 0;             // cevap metnini ekrana taşıyan zamanlayıcı
let duraklatildi = false;
let engelli = null;        // okuma tarayıcı tarafından engellendi (dokunuş yok): bu mesaj dokununca okunur
let sonYazi = 0;           // köprüde ara metnin son gönderildiği an (sık yollanmasın)
let yollananYazi = '';
const OTURUM = 'kaan.sesli_acik';   // eski uygulama sayfayı yeniden yüklerse sesli sohbet kendini geri açsın

const uygulamada = () => !!uygulamaPaketi();

function yaz(metin, kim = '') {
  const m = $('sesli_metin');
  m.textContent = metin;
  m.dataset.kim = kim;
}

function durumAyarla(d, ozel) {
  durum = d;
  $('sesli').dataset.durum = d;
  $('sesli_durum').textContent = ozel || DURUM_METNI[d] || '';
}

// ---------------------------------------------------------------- Dinleme
function dinle() {
  if (!acik || duraklatildi) return;
  sustur();
  if (uygulamada()) {   // uygulamanın Dinle ekranı (köprüyle açık kalır); köprü yoksa metin #soru=…&ses=1 ile döner (ana.js)
    durumAyarla('dinliyor', 'Uygulamada dinliyorum…');
    dinlemeyiAc(uygulamaPaketi(), 'sesli', (tur, metin) => {
      if (!acik) return;
      if (tur === 'kapat') sesliKapat();
      else if (tur === 'soru' && metin.trim()) sor(metin.trim());
    }).then((b) => { okumaBastir(!!b); if (!b) durumAyarla('bekliyor'); });
    return;
  }
  const T = Taniyici();
  if (!T) { durumAyarla('hata', 'Bu tarayıcı konuşmayı tanıyamıyor. Chrome, Edge ya da Safari ile dene.'); return; }
  if (tanima) return;
  const t = new T();
  t.lang = 'tr-TR';
  t.interimResults = true;
  t.continuous = false;
  let son = '';
  t.onresult = (o) => {
    son = [...o.results].map((r) => r[0].transcript).join('');
    yaz(son, 'sen');
  };
  t.onerror = (o) => {
    if (o.error === 'not-allowed' || o.error === 'service-not-allowed') { duraklatildi = true; durumAyarla('hata', 'Mikrofon izni verilmedi. Tarayıcının adres çubuğundaki kilit simgesinden izin ver.'); }
    else if (o.error === 'no-speech') durumAyarla('bekliyor', 'Seni duyamadım · konuşmak için dokun');
    else if (o.error !== 'aborted') durumAyarla('bekliyor', 'Ses tanınamadı · yeniden dokun');
  };
  t.onend = () => {
    tanima = null;
    if (!acik) return;
    if (son.trim()) sor(son.trim());
    else if (durum === 'dinliyor') durumAyarla('bekliyor');
  };
  try { t.start(); tanima = t; durumAyarla('dinliyor'); yaz(''); } catch { tanima = null; durumAyarla('bekliyor'); }
}

function dinlemeyiKes() {
  if (tanima) { const t = tanima; tanima = null; t.onend = null; try { t.abort(); } catch { /* zaten bitti */ } }
}

// ---------------------------------------------------------------- Soru → cevap
function sor(metin) {
  if (uretiyorMu()) { durumAyarla('bekliyor', 'Kaan önceki cevabı bitiriyor · biraz sonra dokun'); return; }
  sesliSoruIsaretle();
  if (!mesajGonder(metin)) { durumAyarla('bekliyor'); return; }
  bekledigim = depo.aktif()?.mesajlar.at(-1)?.id ?? null;
  durumAyarla('dusunuyor');
  yaz(metin, 'sen');
  clearInterval(izleme);
  izleme = setInterval(cevapIzle, 180);
}

function bekledigimMesaj() {
  return depo.aktif()?.mesajlar.find((m) => m.id === bekledigim) || null;
}

/** Cevap geldikçe metni büyük yazıda gösterir; okuma başlayınca "konuşuyor"a geçer. */
function cevapIzle() {
  const m = bekledigimMesaj();
  if (!acik || !m) { clearInterval(izleme); return; }
  if (m.icerik) yaz(m.icerik.length > 320 ? `…${m.icerik.slice(-320)}` : m.icerik, 'kaan');
  if (kopruVar() && m.icerik && m.icerik !== yollananYazi && Date.now() - sonYazi > 600) {
    sonYazi = Date.now(); yollananYazi = m.icerik; dinleyeYaz('yazi', m.icerik);
  }
  if (okunanMesaj() === m.id && durum !== 'konusuyor') durumAyarla('konusuyor');
}

/** Üretim bitti ve okuma bitti (ya da okuma yok) → sıradaki tur. */
function turBitti() {
  if (engelli) return;   // okuma engellendi: dokunuşu bekle
  const m = bekledigimMesaj();
  if (!acik || !m || m.durum === 'uretiliyor' || okunanMesaj() === m.id) return;
  clearInterval(izleme);
  bekledigim = null;
  yollananYazi = '';
  if (m.durum === 'hata' || m.durum === 'kesildi') {
    if (kopruVar()) dinleyeYaz('hata', m.hata || 'Bir sorun oluştu.');
    yaz(m.hata || 'Bir sorun oluştu.', 'kaan');
    durumAyarla('bekliyor', 'Konuşmak için dokun');
    return;
  }
  if (m.icerik) yaz(m.icerik.length > 320 ? `…${m.icerik.slice(-320)}` : m.icerik, 'kaan');
  if (kopruVar()) { dinleyeYaz('cevap', m.icerik || ''); durumAyarla('konusuyor', 'Uygulamada okuyorum…'); return; }   // Dinle okur, sonra kendisi dinler
  if (uygulamada()) { durumAyarla('bekliyor'); return; }   // köprü yok: Dinle ekranı ancak dokunuşla açılır
  setTimeout(() => { if (acik && !bekledigim && durum !== 'dinliyor') dinle(); }, 350);
}

// ---------------------------------------------------------------- Açma / kapama
/** o: tıklama olayı (dokunuşla açıldıysa uygulamada Dinle hemen açılır; adresle gelince dokunuş beklenir). */
export function sesliAc(o) {
  if (acik) return;
  try { sessionStorage.setItem(OTURUM, '1'); } catch { /* sorun değil */ }
  const p = $('sesli');
  acik = true;
  duraklatildi = false;
  sesliModAyarla(true);
  if (!p.dataset.hazir) { tasYuzey($('sesli_kure_tas')); p.dataset.hazir = '1'; }
  p.hidden = false;
  p.classList.remove('kapaniyor');
  $('sesli_duraklat').setAttribute('aria-pressed', 'false');
  yaz(sesVar() ? '' : 'Bu cihazda sesli okuma yok; Kaan’ın cevabını burada okuyabilirsin.', '');
  geri = geriyleKapat(() => sesliKapat());
  p.focus({ preventScroll: true });   // küreye değil: odak halkası küreyi çerçevelemesin; Tab ile küreye geçilir
  if (uygulamada() && !(o instanceof Event)) durumAyarla('bekliyor');   // dokunuşsuz (bileşenden adresle): Dinle açılamaz
  else dinle();
}

export function sesliKapat() {
  if (!acik) return;
  acik = false;
  try { sessionStorage.removeItem(OTURUM); } catch { /* sorun değil */ }
  sesliModAyarla(false);
  okumaBastir(false);
  kopruKapat();
  dinlemeyiKes();
  sustur();
  clearInterval(izleme);
  bekledigim = null;
  engelli = null;
  geri?.bitir();
  const p = $('sesli');
  if (azHareket()) { p.hidden = true; }
  else { p.classList.add('kapaniyor'); setTimeout(() => { p.hidden = true; p.classList.remove('kapaniyor'); }, 260); }
  $('sesli_giris')?.focus({ preventScroll: true });
}

export const sesliAcikMi = () => acik;
/** Sayfa (eski uygulama sürümünde) yeniden yüklendiyse: sesli sohbet bu sekmede açıktı mı. */
export const sesliOturumdaAcikti = () => { try { return sessionStorage.getItem(OTURUM) === '1'; } catch { return false; } };

/** Uygulamanın Dinle ekranından dönen metin (ana.js): mod açıksa hemen sorulur. Dönüş: işlendiyse true. */
export function sesliGelen(metin) {
  if (!acik) return false;
  if (metin.trim()) sor(metin.trim());
  else durumAyarla('bekliyor');
  return true;
}

function kureyeDokun() {
  if (engelli) {   // bu dokunuş okumaya izin verir
    const m = depo.aktif()?.mesajlar.find((x) => x.id === engelli);
    engelli = null;
    if (m?.icerik) { bekledigim = m.id; durumAyarla('konusuyor'); okut(m.id, m.icerik); return; }
  }
  if (uygulamada() && durum !== 'dusunuyor') { dinle(); return; }   // Dinle'yi (yeniden) aç: bu dokunuş izin verir
  if (durum === 'konusuyor' || okunanMesaj() !== null) { sustur(); bekledigim = null; clearInterval(izleme); duraklatildi = false; dinle(); return; }
  if (durum === 'dinliyor') { tanima?.stop(); return; }   // konuşmayı bitirdim: şimdi gönder
  if (durum === 'dusunuyor') return;
  duraklatildi = false;
  $('sesli_duraklat').setAttribute('aria-pressed', 'false');
  dinle();
}

function duraklatDegistir() {
  duraklatildi = !duraklatildi;
  const d = $('sesli_duraklat');
  d.setAttribute('aria-pressed', String(duraklatildi));
  d.setAttribute('aria-label', duraklatildi ? 'Dinlemeyi sürdür' : 'Dinlemeyi duraklat');
  d.title = d.getAttribute('aria-label');
  if (duraklatildi) { dinlemeyiKes(); if (durum === 'dinliyor' || durum === 'bekliyor') durumAyarla('duraklatildi'); }
  else if (durum !== 'dusunuyor' && durum !== 'konusuyor') dinle();
}

export function sesliBaslat() {
  const giris = $('sesli_giris');
  if (!giris || !$('sesli')) return;
  if (!mikrofonVar()) return;   // konuşma tanınamıyorsa giriş düğmesi hiç görünmez
  giris.hidden = false;
  if (uygulamada()) kopruHazirla();
  tasYuzey($('sesli_tas'));
  giris.addEventListener('click', sesliAc);
  $('sesli_kure').addEventListener('click', kureyeDokun);
  $('sesli_duraklat').addEventListener('click', duraklatDegistir);
  $('sesli_bitir').addEventListener('click', sesliKapat);
  $('sesli').addEventListener('keydown', (o) => { if (o.key === 'Escape') { o.preventDefault(); o.stopPropagation(); sesliKapat(); } });
  // okuma bitti / üretim bitti → sıradaki tur
  document.addEventListener('kaan-ses', () => { if (acik) setTimeout(turBitti, 0); });
  uretimAbone((u) => { if (acik && !u) setTimeout(turBitti, 0); });
  document.addEventListener('kaan-ses-engel', (o) => {
    if (!acik || !o.detail?.okunan) return;
    engelli = o.detail.okunan;
    durumAyarla('bekliyor', 'Cevabı sesli okumam için dokun');
  });
  // kelime söylendikçe küre hafifçe vurur (yalnız hareket azaltılmamışsa)
  document.addEventListener('kaan-ses-kelime', () => {
    if (!acik || azHareket()) return;
    const k = $('sesli_kure');
    k.classList.remove('vur');
    void k.offsetWidth;
    k.classList.add('vur');
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden && acik && !uygulamada()) { dinlemeyiKes(); if (durum === 'dinliyor') durumAyarla('bekliyor'); } });
}
