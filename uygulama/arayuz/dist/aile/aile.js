// Alfabe sitesi: taş harfli logo ve adlar, "tek kelime" bölünmesi, kaydırınca belirme. Veri toplamaz, ağ isteği yapmaz.
import { tasYazisi } from '../js/harfler.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const azHareket = matchMedia('(prefers-reduced-motion: reduce)').matches;
document.documentElement.classList.add('js');

$('logo').append(tasYazisi('alfabe', { palet: 'bor', kayma: true, giris: true, rol: 'alfabe' }));
$('imza').append(tasYazisi('alfabe', { palet: 'bor', canli: false, rol: '' }));
$('alt_imza').append(tasYazisi('alfabe', { palet: 'bor', canli: false, rol: '' }));
$('k_isaret').append(tasYazisi('K', { palet: 'firuze', rol: '' }));
document.querySelectorAll('.uye-ad').forEach((k) => {
  k.append(tasYazisi(k.dataset.ad, { palet: k.dataset.palet, altUzanti: true, ustAksan: false, rol: '' }));
});

// ---- Tek kelime. Bölünme Kaan'ın bugünkü sözlüğünden (releases/guncel/tokenizer.model, 2026-10-19 ölçüldü); uydurma değil.
const PARCALAR = [
  ['gid', 'kök: gitmek'],
  ['emeyecek', 'yapamayacak'],
  ['lerden', 'olanlardan'],
  ['miş', 'anlaşılan'],
  ['siniz', 'siz'],
];
const kutu = $('parcalar');
for (const [i, [parca, anlam]] of PARCALAR.entries()) {
  const f = document.createElement('div');
  f.className = 'parca';
  f.style.setProperty('--sira', String(i));
  const ek = document.createElement('span');
  ek.className = 'parca-ek';
  ek.setAttribute('aria-hidden', 'true');
  ek.textContent = anlam;
  f.append(tasYazisi(parca, { palet: 'bor', canli: false, altUzanti: true, ustAksan: false, rol: '' }), ek);
  kutu.append(f);
}
// Birleşik kelime satıra sığacak kadar büyük olsun (telefonda en az 30 px; sığmazsa ek sınırından alt satıra geçer)
function boyutla() {
  const oran = [...kutu.querySelectorAll('canvas')].reduce((t, c) => {
    const [w, h] = (c.style.aspectRatio || '1 / 1').split('/').map(Number);
    return t + w / h;
  }, 0);
  const h = Math.max(30, Math.min(64, Math.floor((kutu.parentElement.clientWidth - 40) / oran)));
  kutu.style.setProperty('--h', `${h}px`);
}
boyutla();
addEventListener('resize', boyutla, { passive: true });

const bolunme = $('bolunme');
if (azHareket || !('IntersectionObserver' in window)) {
  bolunme.classList.add('bolundu');
} else {
  const g = new IntersectionObserver(([k]) => {
    if (k.isIntersecting) { setTimeout(() => bolunme.classList.add('bolundu'), 500); g.disconnect(); }
  }, { threshold: 0.6 });
  g.observe(bolunme);
}

// ---- 29 harfte ailenin harfleri (K, C, B) firuzeyle
const harfler = document.querySelector('.harfler');
const harfSatiri = (dizi) => {
  const satir = document.createElement('span');
  satir.className = 'harf-satir';
  satir.append(...[...dizi].map((h) => {
    const s = document.createElement('span');
    s.textContent = h;
    if ('KCB'.includes(h)) s.className = 'uye-harf';
    return s;
  }));
  return satir;
};
const tum = harfler.textContent; // iki dengeli satır: 15 + 14 harf
harfler.replaceChildren(harfSatiri(tum.slice(0, 15)), harfSatiri(tum.slice(15)));

// ---- Üst çubuk: açılışı geçince belirir
const ust = $('ust');
const kaydi = () => ust.toggleAttribute('data-kaydi', window.scrollY > window.innerHeight * 0.7);
addEventListener('scroll', kaydi, { passive: true });
kaydi();

// ---- Kaydırınca belirme
const ogeler = [...document.querySelectorAll('.belir')];
if (azHareket || !('IntersectionObserver' in window)) {
  ogeler.forEach((e) => e.classList.add('gor'));
} else {
  const g = new IntersectionObserver((kayitlar) => kayitlar.forEach((k) => {
    if (k.isIntersecting) { k.target.classList.add('gor'); g.unobserve(k.target); }
  }), { rootMargin: '0px 0px -10% 0px' });
  ogeler.forEach((e) => {
    const kardesler = [...e.parentElement.children].filter((x) => x.classList.contains('belir'));
    e.style.setProperty('--sira', String(Math.max(0, kardesler.indexOf(e)) % 6));
    g.observe(e);
  });
}
