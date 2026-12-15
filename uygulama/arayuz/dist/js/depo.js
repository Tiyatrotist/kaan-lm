// Tarayıcı içi depo: çoklu sohbet + ayarlar (yalnızca localStorage; sunucuya içerik gitmez, §6).
import { VARSAYILAN_AYAR, YENI_SOHBET_BASLIGI } from './sabitler.js?v=20261207174954';

const ANAHTAR = 'kaan.sohbetler.v1';
const AYAR_ANAHTAR = 'kaan.ayar.v1';
const SECIM_ANAHTAR = 'kaan.secim.v1';

const durum = { aktif: null, sohbetler: [] };
const dinleyiciler = new Set();
let kaydetZamani = null;
export let kayitHatasi = false;

const kimlik = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`);

/** Yapısal değişiklikleri (sohbet eklendi/silindi/seçildi/başlık değişti) dinle. */
export function abone(fn) {
  dinleyiciler.add(fn);
  return () => dinleyiciler.delete(fn);
}
function yay(tur, veri) {
  dinleyiciler.forEach((fn) => fn(tur, veri));
}

export function yukle() {
  try {
    const ham = localStorage.getItem(ANAHTAR);
    if (ham) {
      const g = JSON.parse(ham);
      if (g && Array.isArray(g.sohbetler)) {
        durum.sohbetler = g.sohbetler.filter((s) => s && Array.isArray(s.mesajlar));
        durum.aktif = g.aktif;
      }
    }
  } catch { /* bozuk kayıt: boş başla */ }
  // Sayfa yenilenirken yarım kalan üretimleri kapat
  for (const s of durum.sohbetler) {
    s.mesajlar = s.mesajlar.filter((m) => !(m.durum === 'uretiliyor' && !m.icerik));
    for (const m of s.mesajlar) if (m.durum === 'uretiliyor') m.durum = 'kesildi';
  }
  durum.sohbetler = durum.sohbetler.filter((s) => s.mesajlar.length > 0);
  if (!durum.sohbetler.some((s) => s.id === durum.aktif)) durum.aktif = null;
  if (!durum.aktif) yeniSohbet(true);
}

export function kaydet() {
  clearTimeout(kaydetZamani);
  kaydetZamani = null;
  try {
    const dolu = durum.sohbetler.filter((s) => s.mesajlar.length > 0);
    localStorage.setItem(ANAHTAR, JSON.stringify({ surum: 1, aktif: durum.aktif, sohbetler: dolu }));
    kayitHatasi = false;
  } catch {
    kayitHatasi = true; // depolama dolu/kapalı: sohbet çalışır ama kalıcı olmaz
  }
}
/** Akış sırasında sık sık yazmamak için ertelenmiş kayıt. */
export function kaydetGec() {
  if (kaydetZamani == null) kaydetZamani = setTimeout(kaydet, 1500);
}

export const liste = () => [...durum.sohbetler].sort((a, b) => b.guncelleme - a.guncelleme);
export const bul = (id) => durum.sohbetler.find((s) => s.id === id) || null;
export const aktif = () => bul(durum.aktif);

export function yeniSohbet(sessiz = false) {
  // Boş bir sohbet zaten varsa onu kullan (boş sohbet yığılmasın)
  const bos = durum.sohbetler.find((s) => s.mesajlar.length === 0);
  if (bos) {
    durum.aktif = bos.id;
    if (!sessiz) { kaydet(); yay('sec', bos); }
    return bos;
  }
  const simdi = Date.now();
  const s = { id: kimlik(), baslik: YENI_SOHBET_BASLIGI, elleAd: false, olusturma: simdi, guncelleme: simdi, mesajlar: [] };
  durum.sohbetler.push(s);
  durum.aktif = s.id;
  if (!sessiz) { kaydet(); yay('yeni', s); }
  return s;
}

export function sec(id) {
  const s = bul(id);
  if (!s) return null;
  durum.aktif = id;
  kaydet();
  yay('sec', s);
  return s;
}

export function sil(id) {
  const i = durum.sohbetler.findIndex((s) => s.id === id);
  if (i < 0) return;
  const [silinen] = durum.sohbetler.splice(i, 1);
  if (durum.aktif === id) {
    const siradaki = liste()[0];
    durum.aktif = siradaki ? siradaki.id : null;
    if (!durum.aktif) yeniSohbet(true);
  }
  kaydet();
  yay('sil', silinen);
}

export function tumunuSil() {
  durum.sohbetler = [];
  durum.aktif = null;
  yeniSohbet(true);
  kaydet();
  yay('hepsi');
}

export function yenidenAdlandir(id, ad) {
  const s = bul(id);
  if (!s) return;
  const temiz = ad.trim().slice(0, 60);
  if (temiz) { s.baslik = temiz; s.elleAd = true; } else { s.elleAd = false; baslikUret(s); }
  kaydet();
  yay('baslik', s);
}

function baslikUret(s) {
  const ilk = s.mesajlar.find((m) => m.rol === 'kullanici');
  if (!ilk) { s.baslik = YENI_SOHBET_BASLIGI; return; }
  const satir = ilk.icerik.trim().split('\n')[0];
  s.baslik = satir.length > 38 ? `${satir.slice(0, 37).trimEnd()}…` : satir;
}

export function mesajEkle(sohbet, m) {
  const yeni = { id: kimlik(), zaman: Date.now(), ...m };
  sohbet.mesajlar.push(yeni);
  sohbet.guncelleme = Date.now();
  if (!sohbet.elleAd && yeni.rol === 'kullanici' && sohbet.mesajlar.filter((x) => x.rol === 'kullanici').length === 1) baslikUret(sohbet);
  kaydet();
  yay('mesaj', sohbet);
  return yeni;
}

/** Kendi mesajını düzenle: metni değiştirir, ondan sonraki her şeyi siler (cevap yeniden üretilecek). */
export function mesajDuzenle(sohbet, m, metin) {
  const i = sohbet.mesajlar.indexOf(m);
  if (i < 0) return;
  m.icerik = metin;
  sohbet.mesajlar.length = i + 1;
  sohbet.guncelleme = Date.now();
  if (!sohbet.elleAd && sohbet.mesajlar.filter((x) => x.rol === 'kullanici').length === 1) baslikUret(sohbet);
  kaydet();
  yay('mesaj', sohbet);
}

/** Sohbeti listenin başına sabitle / sabitlemeyi kaldır. */
export function sabitle(id) {
  const s = bul(id);
  if (!s) return;
  s.sabit = !s.sabit;
  kaydet();
  yay('sabit', s);
}

export function mesajSil(sohbet, m) {
  const i = sohbet.mesajlar.indexOf(m);
  if (i < 0) return;
  sohbet.mesajlar.splice(i, 1);
  kaydet();
}

/** Mesaj durumu değişti (üretim bitti vb.); sıralama güncellensin. */
export function mesajBitti(sohbet) {
  sohbet.guncelleme = Date.now();
  kaydet();
  yay('mesaj', sohbet);
}

// ---- Ayarlar ----
// Cevap uzunluğunun üst sınırı plana göre sunucudan gelir (premium.js → /v1/abonelik/durum). Durum alınamazsa 300'de kalır.
let cevapUst = 300;
export const cevapUstSinir = () => cevapUst;
export function cevapUstSinirYaz(n) {
  const yeni = Number.isFinite(n) ? Math.min(600, Math.max(300, Math.round(n))) : 300;
  if (yeni !== cevapUst) { cevapUst = yeni; document.dispatchEvent(new CustomEvent('kaan-ayar')); }
}
export function ayarlariAl() {
  try {
    const g = JSON.parse(localStorage.getItem(AYAR_ANAHTAR) || 'null');
    if (g && typeof g === 'object') {
      const sicaklik = g.sicaklik == null ? NaN : Number(g.sicaklik);
      const uzunluk = Number(g.en_fazla_token);
      return {
        ...VARSAYILAN_AYAR,
        // surum 2'den önce 0,3/0,4/0,5 efor ön ayarlarından gelirdi: artık modelin önerisine bırakılır
        sicaklik: Number.isFinite(sicaklik) && (g.surum === 2 || ![0.3, 0.4, 0.5].includes(sicaklik)) ? Math.min(1.5, Math.max(0, sicaklik)) : null,
        en_fazla_token: Number.isFinite(uzunluk) ? Math.min(cevapUst, Math.max(1, Math.round(uzunluk))) : VARSAYILAN_AYAR.en_fazla_token,
      };
    }
  } catch { /* varsayılan */ }
  return { ...VARSAYILAN_AYAR };
}
export function ayarlariKaydet(a) {
  try { localStorage.setItem(AYAR_ANAHTAR, JSON.stringify({ surum: 2, sicaklik: a.sicaklik, en_fazla_token: a.en_fazla_token })); } catch { /* sorun değil */ }
  document.dispatchEvent(new CustomEvent('kaan-ayar'));
}

// ---- Model ve efor seçimi (efor.js): model kimliği + efor durağı (1–4); null = kullanıcı seçmedi, uçtan gelen varsayılan geçerli
export function secim() {
  try {
    const g = JSON.parse(localStorage.getItem(SECIM_ANAHTAR) || 'null');
    const e = Number(g?.efor);
    return { model: typeof g?.model === 'string' ? g.model.slice(0, 40) : null, efor: Number.isInteger(e) && e >= 1 && e <= 4 ? e : null };
  } catch { return { model: null, efor: null }; }
}
export function secimYaz(k) {
  try { localStorage.setItem(SECIM_ANAHTAR, JSON.stringify({ ...secim(), ...k })); } catch { /* sorun değil */ }
  document.dispatchEvent(new CustomEvent('kaan-secim'));
}
