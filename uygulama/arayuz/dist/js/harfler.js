// Alfabe taş harfleri: Kaan logosunun elle çizilmiş geometrisinden türetilen tam Türkçe küçük harf takımı (+ aile baş harfleri).
// Hazır bir yazı tipi değildir; her harf çokgen/çizgi olarak çizilir ve tas.js ile firuze taşı dolgusu alır.
//
// Kurallar (logodaki K, a, n'den):
//  - Birim kutu: üst 0, küçük harf yüksekliği 38, taban 100, alt uzantı 136. Aksanlar 4–32 arasında.
//  - Gövde kalınlığı 22; çanaklar sekizgen (köşe kesiği 18), iç boşluklar elmas; uç köşeler 9 birim kesik.
//  - Noktalar (i, ö, ü, j) elmas; ğ'nin şapkası aşağı bakan kesik V; ç ve ş'nin çengeli eğik taş.
// gorunum.js'deki logo bu dosyadan bağımsızdır (logo değişmesin diye); geometri aynıdır.
import { TasCizimi, PALETLER } from './tas.js?v=20261207174954';

const geriYay = (t) => { const c1 = 1.9; const c3 = c1 + 1; return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2; };
const nok = (s) => s.split(' ').map((p) => p.split(',').map(Number));
const kaydir = (liste, dx, dy = 0) => liste.map(([x, y]) => [x + dx, y + dy]);

function yonlu(n) {
  let a = 0;
  n.forEach(([x1, y1], i) => { const [x2, y2] = n[(i + 1) % n.length]; a += x1 * y2 - x2 * y1; });
  return a < 0 ? [...n].reverse() : n;
}
/** Çokgenleri tek yolda doldurur (kenarlarda diş kalmaz). */
function doldur(ctx, listeler) {
  ctx.beginPath();
  for (const l of listeler) { yonlu(l).forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); }
  ctx.fill('nonzero');
}
/** İç boşluk açar (yalnız harfin kendi kutusunda kullanılır; komşu harfe taşmaz). */
function oy(ctx, listeler) {
  ctx.save();
  ctx.globalCompositeOperation = 'destination-out';
  doldur(ctx, listeler);
  ctx.restore();
}
function cizgi(ctx, yol) {
  ctx.save();
  ctx.lineWidth = 22; ctx.lineJoin = 'miter'; ctx.miterLimit = 4; ctx.lineCap = 'butt';
  ctx.stroke(new Path2D(yol));
  ctx.restore();
}

// ---------------------------------------------------------------- parçalar
const SEKIZGEN = nok('22,38 48,38 66,56 66,82 48,100 22,100 4,82 4,56');
const elmas = (cx, cy = 69, r = 13) => nok(`${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}`);
const nokta = (cx, cy = 19, r = 11) => elmas(cx, cy, r);
const iki = (cx, ara = 30) => [nokta(cx - ara / 2, 22, 9), nokta(cx + ara / 2, 22, 9)];
const sapka = (cx) => nok(`${cx - 18},6 ${cx - 7},6 ${cx},16 ${cx + 7},6 ${cx + 18},6 ${cx + 6},30 ${cx - 6},30`);
const cengel = (cx) => nok(`${cx - 2},100 ${cx + 11},100 ${cx + 3},124 ${cx - 13},124`);
const SAP_TAM = nok('0,9 9,0 22,0 22,100 0,100');           // l, h, k gövdesi
const SAP_KISA = nok('0,47 9,38 22,38 22,100 0,100');       // ı, i
const N_YOL = 'M11 100V67L29 49H41L59 67V100';

const C_ = (c) => { doldur(c, [SEKIZGEN]); oy(c, [elmas(35), nok('35,62 67,62 67,76 35,76')]); };
const G_ = (c) => { doldur(c, [SEKIZGEN, nok('48,38 61,38 70,47 70,127 61,136 6,136 6,118 48,118')]); oy(c, [elmas(31)]); };
const O_ = (c) => { doldur(c, [SEKIZGEN]); oy(c, [elmas(35)]); };
const S_ = nok('17,38 62,38 62,55 34,55 62,74 62,91 53,100 4,100 4,83 32,83 4,64 4,47');
const U_ = 'M11 38V71L29 89H41L59 71V38';
const BC_ = (c) => doldur(c, [nok('28,0 58,0 84,26 84,36 62,36 52,22 34,22 22,34 22,66 34,78 52,78 62,64 84,64 84,74 58,100 28,100 0,72 0,28')]);
const BG_ = (c) => doldur(c, [nok('28,0 58,0 84,26 84,36 62,36 52,22 34,22 22,34 22,66 34,78 52,78 62,68 62,62 46,62 46,44 84,44 84,74 58,100 28,100 0,72 0,28')]);
const BO_ = (c) => { doldur(c, [nok('26,0 58,0 84,26 84,74 58,100 26,100 0,74 0,26')]); oy(c, [nok('35,22 49,22 62,35 62,65 49,78 35,78 22,65 22,35')]); };
const BS_ = (c) => doldur(c, [nok('14,0 78,0 78,22 26,22 78,74 78,86 64,100 0,100 0,78 52,78 0,26 0,14')]);
const BU_ = (c) => doldur(c, [nok('0,0 22,0 22,70 32,80 48,80 58,70 58,0 80,0 80,78 58,100 22,100 0,78')]);
const K_KOL_UST = nok('56,0 86,0 22.5,82.7 22.5,42.7');
const K_KOL_ALT = nok('22.5,57.3 56,100 88,100 49.5,48.7');

// Her harf: [sol, sağ, çiz]. Sınırlar harf aralığını belirler (taban 100).
export const HARF = {
  a: [4, 70, (c) => { doldur(c, [SEKIZGEN, nok('48,38 61,38 70,47 70,100 48,100')]); oy(c, [elmas(31)]); }],
  b: [4, 66, (c) => { doldur(c, [nok('4,9 13,0 26,0 26,100 4,100'), SEKIZGEN]); oy(c, [elmas(41)]); }],
  c: [4, 66, C_],
  'ç': [4, 66, (c) => { C_(c); doldur(c, [cengel(33)]); }],
  d: [4, 66, (c) => { doldur(c, [nok('44,0 57,0 66,9 66,100 44,100'), SEKIZGEN]); oy(c, [elmas(29)]); }],
  e: [4, 66, (c) => { doldur(c, [SEKIZGEN]); oy(c, [nok('35,52 51,66 19,66'), nok('38,74 67,74 67,81 38,81')]); }],
  f: [0, 50, (c) => doldur(c, [nok('8,91 8,18 26,0 50,0 50,17 34,17 30,21 30,100 17,100'), nok('0,38 46,38 46,56 0,56')])],
  g: [4, 70, G_],
  'ğ': [4, 70, (c) => { G_(c); doldur(c, [sapka(35)]); }],
  h: [0, 70, (c) => { doldur(c, [SAP_TAM]); cizgi(c, 'M11 67L29 49H41L59 67V100'); }],
  'ı': [0, 22, (c) => doldur(c, [SAP_KISA])],
  i: [0, 22, (c) => doldur(c, [SAP_KISA, nokta(11)])],
  j: [0, 36, (c) => doldur(c, [nok('14,47 23,38 36,38 36,127 27,136 0,136 0,118 14,118'), nokta(25)])],
  k: [0, 68, (c) => doldur(c, [SAP_TAM, nok('44,38 68,38 22.5,86 22.5,62'), nok('22.5,74 42,100 66,100 37,61')])],
  l: [0, 22, (c) => doldur(c, [SAP_TAM])],
  m: [0, 118, (c) => cizgi(c, 'M11 100V67L29 49H41L59 67V100M59 67L77 49H89L107 67V100')],
  n: [0, 70, (c) => cizgi(c, N_YOL)],
  o: [4, 66, O_],
  'ö': [4, 66, (c) => { O_(c); doldur(c, iki(35)); }],
  p: [4, 66, (c) => { doldur(c, [nok('4,38 26,38 26,136 13,136 4,127'), SEKIZGEN]); oy(c, [elmas(41)]); }],
  q: [4, 66, (c) => { doldur(c, [nok('44,38 66,38 66,127 57,136 44,136'), SEKIZGEN]); oy(c, [elmas(29)]); }],
  r: [0, 52, (c) => cizgi(c, 'M11 100V67L29 49H52')],
  s: [4, 62, (c) => doldur(c, [S_])],
  'ş': [4, 62, (c) => doldur(c, [S_, cengel(31)])],
  t: [0, 52, (c) => doldur(c, [nok('12,23 21,14 34,14 34,79 38,83 52,83 52,100 30,100 12,82'), nok('0,38 50,38 50,56 0,56')])],
  u: [0, 70, (c) => cizgi(c, U_)],
  'ü': [0, 70, (c) => { cizgi(c, U_); doldur(c, iki(35)); }],
  v: [0, 70, (c) => doldur(c, [nok('0,38 22,38 35,72 48,38 70,38 46,100 24,100')])],
  w: [0, 96, (c) => doldur(c, [nok('0,38 21,38 30,70 39,44 57,44 66,70 75,38 96,38 76,100 56,100 48,76 40,100 20,100')])],
  x: [0, 66, (c) => doldur(c, [nok('0,38 22,38 66,100 44,100'), nok('44,38 66,38 22,100 0,100')])],
  y: [0, 70, (c) => doldur(c, [nok('48,38 70,38 31,136 9,136'), nok('0,38 22,38 46,88 36,104')])],
  z: [4, 62, (c) => doldur(c, [nok('13,38 62,38 62,54 32,84 62,84 62,91 53,100 4,100 4,84 34,54 4,54 4,47')])],
  // ---- Büyük harfler (büyük harf yüksekliği 0–100; aksanlar -34…-9 ya da 100…124)
  A: [0, 80, (c) => { doldur(c, [nok('24,0 56,0 80,100 57,100 52,79 28,79 23,100 0,100')]); oy(c, [nok('40,24 47,58 33,58')]); }],
  B: [0, 80, (c) => { doldur(c, [nok('0,9 9,0 58,0 74,16 74,34 64,44 80,60 80,84 64,100 0,100')]); oy(c, [elmas(40, 22, 9), elmas(42, 72, 13)]); }],
  C: [0, 84, BC_],
  'Ç': [0, 84, (c) => { BC_(c); doldur(c, [cengel(42)]); }],
  D: [0, 80, (c) => { doldur(c, [nok('0,9 9,0 54,0 80,26 80,74 54,100 0,100')]); oy(c, [nok('22,22 46,22 58,34 58,66 46,78 22,78')]); }],
  E: [0, 72, (c) => doldur(c, [nok('0,9 9,0 72,0 72,20 22,20 22,40 62,40 62,60 22,60 22,80 72,80 72,100 9,100 0,91')])],
  F: [0, 72, (c) => doldur(c, [nok('0,9 9,0 72,0 72,20 22,20 22,42 62,42 62,62 22,62 22,100 0,100')])],
  G: [0, 84, BG_],
  'Ğ': [0, 84, (c) => { BG_(c); doldur(c, [kaydir(sapka(42), 0, -40)]); }],
  H: [0, 80, (c) => doldur(c, [nok('0,9 9,0 22,0 22,40 58,40 58,0 80,0 80,100 58,100 58,60 22,60 22,100 0,100')])],
  I: [0, 22, (c) => doldur(c, [SAP_TAM])],
  'İ': [0, 22, (c) => doldur(c, [SAP_TAM, nokta(11, -20)])],
  J: [0, 58, (c) => doldur(c, [nok('36,9 45,0 58,0 58,82 40,100 0,100 0,78 36,78')])],
  K: [0, 88, (c) => doldur(c, [nok('0,9 9,0 24,0 24,100 9,100 0,91'), K_KOL_UST, K_KOL_ALT])],
  L: [0, 66, (c) => doldur(c, [nok('0,9 9,0 22,0 22,80 66,80 66,100 0,100')])],
  M: [0, 96, (c) => doldur(c, [nok('0,9 9,0 26,0 48,40 70,0 87,0 96,9 96,100 74,100 74,44 54,78 42,78 22,44 22,100 0,100')])],
  N: [0, 80, (c) => doldur(c, [nok('0,9 9,0 26,0 58,62 58,0 80,0 80,100 54,100 22,38 22,100 0,100')])],
  O: [0, 84, BO_],
  'Ö': [0, 84, (c) => { BO_(c); doldur(c, iki(42, 34).map((l) => kaydir(l, 0, -40))); }],
  P: [0, 78, (c) => { doldur(c, [nok('0,9 9,0 56,0 78,22 78,46 56,68 22,68 22,100 0,100')]); oy(c, [nok('22,20 48,20 56,28 56,40 48,48 22,48')]); }],
  Q: [0, 92, (c) => { BO_(c); doldur(c, [nok('48,64 70,64 92,100 68,100')]); }],
  R: [0, 84, (c) => { doldur(c, [nok('0,9 9,0 56,0 78,22 78,46 64,60 84,100 60,100 42,68 22,68 22,100 0,100')]); oy(c, [nok('22,20 48,20 56,28 56,40 48,48 22,48')]); }],
  S: [0, 78, BS_],
  'Ş': [0, 78, (c) => { BS_(c); doldur(c, [cengel(39)]); }],
  T: [0, 80, (c) => doldur(c, [nok('0,0 80,0 80,22 51,22 51,100 29,100 29,22 0,22')])],
  U: [0, 80, BU_],
  'Ü': [0, 80, (c) => { BU_(c); doldur(c, iki(40, 34).map((l) => kaydir(l, 0, -40))); }],
  V: [0, 80, (c) => doldur(c, [nok('0,0 23,0 40,68 57,0 80,0 52,100 28,100')])],
  W: [0, 104, (c) => doldur(c, [nok('0,0 21,0 32,62 44,10 60,10 72,62 83,0 104,0 84,100 62,100 52,56 42,100 20,100')])],
  X: [0, 84, (c) => doldur(c, [nok('0,0 24,0 84,100 60,100'), nok('60,0 84,0 24,100 0,100')])],
  Y: [0, 84, (c) => doldur(c, [nok('0,0 24,0 42,40 60,0 84,0 53,58 53,100 31,100 31,58')])],
  Z: [0, 78, (c) => doldur(c, [nok('9,0 78,0 78,20 30,80 78,80 78,91 69,100 0,100 0,80 48,20 0,20 0,9')])],
  // ---- Rakamlar (büyük harf yüksekliğinde, dar)
  0: [0, 66, (c) => { doldur(c, [nok('20,0 46,0 66,20 66,80 46,100 20,100 0,80 0,20')]); oy(c, [nok('28,22 38,22 44,28 44,72 38,78 28,78 22,72 22,28')]); }],
  1: [0, 46, (c) => doldur(c, [nok('4,20 26,0 46,0 46,100 24,100 24,28 4,40')])],
  2: [0, 66, (c) => doldur(c, [nok('0,8 8,0 52,0 66,14 66,46 30,78 66,78 66,100 0,100 0,80 44,40 44,22 0,22')])],
  3: [0, 66, (c) => doldur(c, [nok('0,0 58,0 66,8 66,40 56,50 66,60 66,92 58,100 0,100 0,80 44,80 44,60 16,60 16,40 44,40 44,20 0,20')])],
  4: [0, 68, (c) => doldur(c, [nok('30,0 52,0 24,58 36,58 36,34 58,34 58,58 68,58 68,78 58,78 58,100 36,100 36,78 0,78 0,58')])],
  5: [0, 66, (c) => doldur(c, [nok('0,0 66,0 66,20 22,20 22,36 52,36 66,50 66,86 52,100 0,100 0,80 44,80 44,56 0,56')])],
  6: [0, 66, (c) => { doldur(c, [nok('14,0 62,0 62,20 22,20 22,36 52,36 66,50 66,86 52,100 14,100 0,86 0,14')]); oy(c, [nok('22,56 44,56 44,80 22,80')]); }],
  7: [0, 66, (c) => doldur(c, [nok('0,0 66,0 66,20 34,100 12,100 42,20 0,20')])],
  8: [0, 66, (c) => { doldur(c, [nok('12,0 54,0 64,10 64,38 56,46 66,56 66,88 54,100 12,100 0,88 0,56 10,46 2,38 2,10')]); oy(c, [nok('24,18 42,18 42,32 24,32'), nok('22,60 44,60 44,82 22,82')]); }],
  9: [0, 66, (c) => { doldur(c, [nok('52,100 4,100 4,80 44,80 44,64 14,64 0,50 0,14 14,0 52,0 66,14 66,86')]); oy(c, [nok('22,20 44,20 44,44 22,44')]); }],
  '.': [0, 22, (c) => doldur(c, [elmas(11, 89, 11)])],
  ',': [0, 22, (c) => doldur(c, [nok('5,78 22,78 14,112 0,112')])],
  "'": [0, 16, (c) => doldur(c, [nok('2,0 16,0 12,30 2,30')])],
  '-': [0, 40, (c) => doldur(c, [nok('0,62 40,62 40,78 0,78')])],
  '·': [0, 18, (c) => doldur(c, [elmas(9, 69, 9)])],
  ':': [0, 22, (c) => doldur(c, [elmas(11, 50, 11), elmas(11, 89, 11)])],
  '!': [0, 22, (c) => doldur(c, [nok('0,0 22,0 18,70 4,70'), elmas(11, 89, 11)])],
  '?': [0, 60, (c) => doldur(c, [nok('0,8 8,0 48,0 60,12 60,38 41,54 41,70 19,70 19,46 38,32 38,20 0,20'), elmas(30, 89, 11)])],
};

export const KUCUK_HARFLER = 'abcçdefgğhıijklmnoöprsştuüvyz';
export const EK_HARFLER = 'qwx';
export const BUYUK_HARFLER = 'ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ';
export const BUYUK_EK = 'QWX';
export const RAKAMLAR = '0123456789';

/** Metni harflerine yerleştirir: [{ciz, x, gen}] ve toplam genişlik. Boşluk 34 birim, harf arası `ara`. */
export function dizgi(metin, ara = 10) {
  const harfler = [];
  let x = 0;
  for (const ch of metin) {
    if (ch === ' ') { x += 34; continue; }
    const h = HARF[ch];
    if (!h) continue;
    const [sol, sag, ciz] = h;
    if (harfler.length) x += ara;
    harfler.push({ ciz, x: x - sol, gen: sag - sol, ch });
    x += sag - sol;
  }
  return { harfler, gen: x };
}

/** Metnin içinde alt uzantılı (g, j, p, q, y, ç, ş, ğ, virgül) harf var mı: kutu yüksekliği buna göre. */
const ALT_UZANTI = /[gjpqyçşğ,ÇŞ]/;
/** Büyük harf aksanı (Ğ İ Ö Ü) varsa kutunun üstü açılır. */
const UST_AKSAN = /[ĞİÖÜ]/;

/** Düz (taşsız) çizim: ön izleme ve denetim için. ctx.fillStyle/strokeStyle çağıran belirler. */
export function duzCiz(ctx, metin, { ara = 10 } = {}) {
  const { harfler } = dizgi(metin, ara);
  for (const h of harfler) { ctx.save(); ctx.translate(h.x, 0); h.ciz(ctx); ctx.restore(); }
}

/**
 * Taş dolgulu yazı: canvas döndürür. Genişliği (ya da yüksekliği) CSS ile verin; öteki orantılı.
 * altUzanti / ustAksan: 'oto' (metinde g/p/y… ya da Ğ/İ/Ö/Ü varsa kutu uzar) | true (her zaman: yan yana yazılar aynı boyda görünsün).
 * palet: 'firuze' (varsayılan) | 'bor' | 'lule' | 'zultanit' | 'kalsedon' | 'oltu' ya da tas.js palet nesnesi.
 */
export function tasYazisi(metin, { tohum = (Math.random() * 4294967296) >>> 0, canli = true, kayma = false, ara = 10, rol = metin, altUzanti = 'oto', ustAksan = 'oto', palet, giris = false } = {}) {
  const { harfler, gen } = dizgi(metin, ara);
  const alt = altUzanti === true || (altUzanti === 'oto' && ALT_UZANTI.test(metin)) ? 140 : 106;
  const ust = ustAksan === true || (ustAksan === 'oto' && UST_AKSAN.test(metin)) ? 40 : 6;
  const c = document.createElement('canvas');
  c.className = 'tas-yazi';
  new TasCizimi(c, {
    w: gen + 8, h: alt + ust, x0: -4, y0: -ust, tohum, canli, kayma, giris, rol, palet: palet && (PALETLER[palet] || palet),
    sekil: (ctx, d) => {
      ctx.fillStyle = '#fff'; ctx.strokeStyle = '#fff';
      harfler.forEach((h, i) => {
        const p = giris ? d.ilerleme(i) : 1; // giriş: harfler sırayla aşağıdan yaylanarak yükselir (logodaki gibi)
        if (p <= 0) return;
        ctx.save();
        if (p < 1) {
          const e = geriYay(p);
          const mx = h.x + h.gen / 2;
          ctx.globalAlpha = Math.min(1, p * 1.8);
          ctx.translate(mx, 100 + (1 - e) * 44);
          const o = 0.84 + 0.16 * Math.min(1, e);
          ctx.scale(o, o);
          ctx.translate(-mx, -100);
        }
        ctx.translate(h.x, 0);
        h.ciz(ctx);
        ctx.restore();
      });
    },
  });
  return c;
}
