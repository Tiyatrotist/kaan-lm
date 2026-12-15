// Kaynak satırı (ve eski sunucular için "Kaynaklarla cevapla" anahtarı): kaynaklı cevapta sunucu Vikipedi/Vikisözlük/Vikikaynak'ta
// arar, bulduklarını akışın ilk olayıyla gönderir (§3). Ekranda yalnızca başlıklar (düz metin) ve kaynağın sayfasına bağlantı.
// Niyet yönlendiricili sunucuda (§11, 2026-10-19) anahtar gizlenir ve `kaynakli` hiç gönderilmez: sunucu bilgi sorusunu kendisi tanır.
import { el, simge } from './gorunum.js?v=20261207174954';

const ANAHTAR = 'kaan-kaynakli';
const $ = (id) => document.getElementById(id);

let acik = false;
let destekli = false;
let yonlendirici = false; // sunucu niyete göre kendisi karar veriyor

function oku() {
  try { return localStorage.getItem(ANAHTAR) === '1'; } catch { return false; }
}
function yaz(d) {
  try { localStorage.setItem(ANAHTAR, d ? '1' : '0'); } catch { /* sorun değil */ }
}

function dugmeTazele() {
  const d = $('kaynak_dugme');
  if (!d) return;
  d.hidden = !destekli || yonlendirici;
  d.setAttribute('aria-pressed', String(acik));
  d.title = acik
    ? 'Kaynaklarla cevaplıyor: bilgi sorularında Vikipedi’de arar. Kapatmak için tıklayın.'
    : 'Kaynaklarla cevapla: bilgi sorularında Kaan önce Vikipedi’de arar, cevabın altında kaynakları gösterir.';
  const kutu = $('yazi_kutusu');
  if (kutu) kutu.placeholder = kaynakliIstek() ? 'Bir bilgi sor; Kaan kaynaklarda arasın…' : 'Kaan’a yaz…';
}

/** Sunucu kaynaklı modu destekliyorsa anahtar görünür (`/v1/model` → `ozellikler.kaynakli`; yoksa false say, §11). */
export function kaynakDestegi(model) {
  destekli = model?.ozellikler?.kaynakli === true;
  yonlendirici = model?.ozellikler?.niyet_yonlendirici === true;
  dugmeTazele();
}

/** Bu istekte `kaynakli: true` gönderilsin mi? Yönlendiricili sunucuda hiçbir zaman (sunucu karar verir). */
export const kaynakliIstek = () => acik && destekli && !yonlendirici;

export function kaynakBaslat() {
  acik = oku();
  const d = $('kaynak_dugme');
  d?.addEventListener('click', () => {
    acik = !acik;
    yaz(acik);
    dugmeTazele();
    d.classList.remove('degisti');
    void d.offsetWidth;
    d.classList.add('degisti');
  });
  dugmeTazele();
}

// ---------------------------------------------------------------- Kaynak satırı

/** Kaynağın kendi sayfası (§3 `adres`, canlı veride): yalnız https; başka şema (javascript:, data:) bağlantı olmaz. */
function guvenliAdres(a) {
  if (typeof a !== 'string' || a.length > 500) return null;
  try { const u = new URL(a); return u.protocol === 'https:' ? u.href : null; } catch { return null; }
}

/** Sunucudan gelen listeyi güvenli biçime indirger: yalnızca metin alanları, en fazla 8 kaynak. */
export function kaynaklariTemizle(liste) {
  if (!Array.isArray(liste)) return [];
  return liste
    .filter((k) => k && typeof k === 'object')
    .map((k) => {
      const t = {
        baslik: typeof k.baslik === 'string' ? k.baslik.slice(0, 200) : '',
        kaynak: typeof k.kaynak === 'string' ? k.kaynak.slice(0, 40) : '',
        adres: guvenliAdres(k.adres),
      };
      // Belge kaynağı ({parca, sayfa?, metin?}): "Belge · s. 3" / "Belge · parça 5". Alıntı kalıcı depoya yazılmaz (numaralandırılamaz alan).
      if (typeof k.alinti === 'string') Object.defineProperty(t, 'alinti', { value: k.alinti, enumerable: false }); // ikinci temizlemede korunur
      if (!t.baslik && (Number.isInteger(k.sayfa) || Number.isInteger(k.parca))) {
        t.kaynak = 'Belge';
        t.baslik = Number.isInteger(k.sayfa) ? `s. ${k.sayfa}` : `parça ${k.parca}`;
        if (typeof k.metin === 'string' && k.metin.trim()) Object.defineProperty(t, 'alinti', { value: k.metin.trim().replace(/\s+/g, ' ').slice(0, 180), enumerable: false });
      }
      return t;
    })
    .filter((k) => k.baslik)
    .slice(0, 8);
}

/** Cevabın nereden geldiğini kısaca söyler (dürüstlük: doğrudan alıntıyı model özetinden ayırır). Model özetinde
 *  ayrı not yok: kalıcı dürüstlük uyarısı zaten görünür. Kaynak cümlesinde de not yok (kurucu, 2026-11-25:
 *  ekranı kaplıyordu); "Kaynaklara göre:" ve kaynak çipleri kökeni zaten gösteriyor. */
function kokenNotu(tur) {
  switch (tur) {
    case 'sozluk': return 'Anlamlar sözlükten doğrudan alındı.';
    case 'metin': return 'Metin kaynaktan doğrudan alındı.';
    default: return '';
  }
}

// Kaynak adı → Türkçe vikinin adresi. Başlık, dizindeki gerçek sayfa adıdır (rag/indeks_kur.py).
const BULUNMA = { Vikipedi: 'Vikipedi’de', 'Vikisözlük': 'Vikisözlük’te', Vikikaynak: 'Vikikaynak’ta', 'Open-Meteo': 'Open-Meteo’da', TCMB: 'TCMB’de', AFAD: 'AFAD’da' };
const VIKILER = {
  Vikipedi: 'https://tr.wikipedia.org/wiki/',
  'Vikisözlük': 'https://tr.wiktionary.org/wiki/',
  Vikikaynak: 'https://tr.wikisource.org/wiki/',
};

/** Kaynağın sayfası (bilinmeyen kaynakta null; bağlantı uydurulmaz). */
function adres(k) {
  if (k.adres) return k.adres; // sunucunun verdiği gerçek sayfa (canlı veri)
  const kok = VIKILER[k.kaynak];
  if (!kok || !k.baslik) return null;
  return kok + encodeURIComponent(k.baslik.trim().replace(/ /g, '_'));
}

function bag(k, sira, adGoster) {
  const ad = k.kaynak || 'Kaynak';
  const url = adres(k);
  const icerik = [
    adGoster ? el('span', { class: 'kaynak-yer' }, ad) : null,
    el('span', { class: 'kaynak-baslik' }, k.baslik || 'Başlıksız'),
    url ? simge('disari') : null,
  ];
  const ozellik = url
    ? { class: 'kaynak-bag', href: url, target: '_blank', rel: 'noopener noreferrer', referrerpolicy: 'no-referrer',
        title: `${BULUNMA[ad] || ad} aç (yeni sekme)`, 'aria-label': `${k.baslik || 'Başlıksız'}, ${ad} (yeni sekmede açılır)` }
    : { class: 'kaynak-bag', title: ad };
  return el('li', { style: `--sira:${sira}` }, el(url ? 'a' : 'span', ozellik, icerik));
}

/**
 * Cevabın altındaki ince "Kaynaklar" satırı: yalnızca başlıklar, her biri kaynağın sayfasına bağlantı.
 * Kaynak metni gösterilmez. Kaynak yoksa ve kaynaklı istendiyse kısa bir not döner. Dönüş: öğe ya da null.
 */
export function kaynakBolumu({ kaynaklar, tur, kaynakli, anim = false }) {
  const liste = kaynaklariTemizle(kaynaklar);
  if (!liste.length) {
    if (!kaynakli || tur === 'kural') return null;
    return el('p', { class: `kaynak-yok${anim ? ' gir' : ''}` }, 'Bu cevapta kaynak kullanılmadı.');
  }
  const adlar = [...new Set(liste.map((k) => k.kaynak || 'Kaynak'))];
  const tekAd = adlar.length === 1 ? adlar[0] : null; // hepsi aynı yerdense ad bir kez, başta
  const not = kokenNotu(tur);
  return el('section', { class: `kaynaklar${anim ? ' gir' : ''}`, 'aria-label': 'Kaynaklar' },
    el('div', { class: 'kaynaklar-satir' },
      el('span', { class: 'kaynaklar-etiket' }, simge('kitap'), el('span', {}, tekAd || 'Kaynaklar')),
      el('ul', { class: 'kaynak-liste' }, liste.map((k, i) => bag(k, i, !tekAd)))),
    liste.some((k) => k.alinti) ? el('ul', { class: 'kaynak-alintilar' }, liste.filter((k) => k.alinti).slice(0, 3).map((k) => el('li', {}, el('b', {}, k.baslik), ` “${k.alinti}”`))) : null,
    not ? el('p', { class: 'kaynaklar-not' }, not) : null);
}

/** Var olan bölümün köken notunu cevap türüne göre tazeler (tür, akışın sonunda gelir). */
export function kaynakNotuTazele(bolum, tur) {
  const not = kokenNotu(tur);
  let e = bolum.querySelector('.kaynaklar-not');
  if (!not) { e?.remove(); return; }
  if (!e) { e = el('p', { class: 'kaynaklar-not gir' }); bolum.append(e); }
  e.textContent = not;
}

/** Arama sürerken gösterilen ince yer tutucu. */
export function aramaIskeleti() {
  return el('div', { class: 'kaynak-iskelet', 'aria-hidden': 'true' },
    el('div', { class: 'kaynaklar-satir' },
      el('span', { class: 'kaynaklar-etiket' }, simge('kitap')), // yazı yok: "kaynaklar aranıyor…" alt satırda yazıyor
      el('span', { class: 'kaynak-liste' }, [0, 1, 2].map((i) => el('i', { class: 'bos-bag', style: `--sira:${i}` })))));
}
