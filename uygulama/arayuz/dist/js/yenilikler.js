// "Kaan'da neler yeni?" (Apple "What's New" kalıbı): güncellemeden sonra her girişli kullanıcıya BİR KEZ, sohbet açılınca.
// Yeni güncelleme = YENILIKLER dizisinin BAŞINA bir öğe ekle (kimlik büyüyen tarih). Yeni gelen kullanıcı görmez (tanışma
// bitince görüldü sayılır). Ayarlar → Hakkında → Yenilikler hepsini gösterir. Metinler textContent ile yazılır.
import { el } from './gorunum.js?v=20261207174954';
import { oturumAbone, oturumBilgisi } from './oturum.js?v=20261207174954';

export const YENILIKLER = [
  {
    kimlik: '2026-11-15c', // 'b': paylaş metni düzeltildi; 'c': sesli sohbet eklendi (görenlere bir kez daha)
    tarih: '15 Kasım 2026',
    maddeler: [
      { simge: 'i-dalga', baslik: 'Sesli sohbet', metin: 'Yazı kutusu boşken sağdaki taş düğmeye dokun: konuş, Kaan sesli cevaplasın, sonra yeniden dinlesin. Telefona bakmadan sohbet.' },
      { simge: 'i-gorsel', baslik: 'Cevabı görsel olarak paylaş', metin: 'Cevabın altındaki ⋯ menüsünden “Görsel olarak paylaş”ı seç: soru ve cevap Kaan kartı olur, istediğin uygulamayla gönder. Kart cihazında hazırlanır.' },
      { simge: 'i-ayar', baslik: 'Bilgisayarda daha rahat', metin: 'Geniş ekranda yazılar, menüler ve pencereler büyüdü; ayarlarda bölümler solda, seçtiğin bölüm sağda açılır.' },
      { simge: 'i-kisi', baslik: 'Kullanıcı adı', metin: 'Artık herkesin kendine ait bir @adı var. Ayarlar → Hesap ve güvenlik’ten değiştirebilirsin.' },
    ],
  },
  {
    kimlik: '2026-11-13',
    tarih: '13 Kasım 2026',
    maddeler: [
      { simge: 'i-kisi', baslik: 'Hesabınla giriş', metin: 'E-posta ya da Google ile gir. Hakkın ve izinlerin hesabında durur, her cihazda aynıdır.' },
      { simge: 'i-ayar', baslik: 'Yenilenen ayarlar', metin: 'Ayarlar bölüm bölüm: bir satıra dokun, kendi sayfasında açılsın. Sağa kaydırınca geri dönersin.' },
      { simge: 'i-mikrofon', baslik: 'Konuşarak sor', metin: 'Mikrofona dokun ve konuş. İstersen cevabı sesli de okurum.' },
      { simge: 'i-kalem', baslik: 'Kaan’ı kendine göre ayarla', metin: 'Cevap uzunluğunu, sesli okumayı ve görünümü birkaç dokunuşla seç: Ayarlar → Hakkında → Kaan’la tanış.' },
    ],
  },
];

const ANAHTAR = 'kaan.yenilik';
const $ = (id) => document.getElementById(id);
const sonGorulen = () => { try { return localStorage.getItem(ANAHTAR) || ''; } catch { return YENILIKLER[0].kimlik; } };

export function yeniliklerGoruldu() {
  try { localStorage.setItem(ANAHTAR, YENILIKLER[0].kimlik); } catch { /* sorun değil */ }
}

function madde(m, i) {
  return el('li', { style: `--sira:${i}` },
    el('span', { class: 'ayar-simge', 'aria-hidden': 'true' }, simge(m.simge)),
    el('span', {}, el('strong', {}, m.baslik), el('small', {}, m.metin)));
}
function simge(ad) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('class', 'simge');
  const u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  u.setAttribute('href', `#${ad}`);
  s.append(u);
  return s;
}

/** hepsi=false: yalnız görülmemiş güncellemeler (en yeni başta); hepsi=true: tüm geçmiş. */
export function yeniliklerGoster(hepsi = false) {
  const p = $('yenilikler');
  const son = sonGorulen();
  const liste = hepsi ? YENILIKLER : YENILIKLER.filter((y) => y.kimlik > son);
  if (!liste.length || p.open) return;
  const ic = $('yenilik_icerik');
  ic.replaceChildren(...liste.map((y, n) => el('section', {},
    n > 0 || hepsi ? el('h3', { class: 'yenilik-donem' }, y.tarih) : null,
    el('ul', { class: 'yenilik-liste' }, y.maddeler.map(madde)))));
  $('yenilik_tarih').textContent = hepsi ? 'Tüm güncellemeler' : `Güncelleme · ${liste[0].tarih}`;
  p.showModal();
  ic.scrollTop = 0;
  $('yenilik_tamam').focus({ preventScroll: true, focusVisible: false });
}

function kapat() {
  const p = $('yenilikler');
  if (!p.open) return;
  yeniliklerGoruldu();
  p.classList.add('kapaniyor');
  setTimeout(() => { p.classList.remove('kapaniyor'); p.close(); }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 240);
}

/** Girişli, tanışmayı bitirmiş, izin penceresi cevaplanmış ve önünde başka ekran yokken açılır. */
function gerekirseAc(b) {
  if (!b || !(sonGorulen() < YENILIKLER[0].kimlik)) return;
  let tanismaBitti = true;
  try { tanismaBitti = localStorage.getItem('kaan.tanisma') === '1'; } catch { /* açık say */ }
  if (!tanismaBitti) return;   // tanışma bitince "görüldü" yazar; eski beta kullanıcısı ise tanışmadan sonra gelmez, yenilikler zaten orada
  const bekle = () => {
    const acilis = $('acilis');
    const g = oturumBilgisi();
    if (!g) return;
    const rizaBekliyor = g.riza && !g.riza.onaylandi;
    const hazir = (!acilis || acilis.hasAttribute('data-gizli')) && $('giris').hidden && $('yas').hidden && $('tanisma').hidden && $('sesli').hidden && !rizaBekliyor && !document.querySelector('dialog[open]');
    if (hazir) setTimeout(() => { if (!document.querySelector('dialog[open]')) yeniliklerGoster(); }, 600);
    else setTimeout(bekle, 500);
  };
  bekle();
}

export function yeniliklerBaslat() {
  const p = $('yenilikler');
  p.querySelector('form').addEventListener('submit', (o) => { o.preventDefault(); kapat(); });
  p.addEventListener('cancel', (o) => { o.preventDefault(); kapat(); });
  p.addEventListener('click', (o) => { if (o.target === p) kapat(); });
  $('yenilikler_ac')?.addEventListener('click', () => { $('ayarlar')?.close(); yeniliklerGoster(true); });
  let gosterildi = false;
  oturumAbone((b) => { if (!gosterildi && b) { gosterildi = true; gerekirseAc(b); } });
}
