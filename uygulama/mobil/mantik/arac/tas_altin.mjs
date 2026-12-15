// Altın üretici: sitenin tas.js/gorunum.js'inden gerçek çıktıyı alıp tas_altin.json'a yazar (algoritma kopyalanmaz).
// Komut (depo kökünden): node mantik/arac/tas_altin.mjs
// Site kaynağı yolu varsayılan /srv/apps/kaan/products/arayuz/dist/js; değiştirmek için SITE_JS ortam değişkeni.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const siteJs = process.env.SITE_JS ?? '/srv/apps/kaan/products/arayuz/dist/js';

// Tarayıcı kabukları: yalnız modüllerin üst düzey kodu ve tuval/ImageData için. Uint8ClampedArray gerçek tuvaldeki
// yuvarlamayı (0-255 kıstırma, yarıma-çifte yuvarlama) birebir verir.
globalThis.window = {};
globalThis.Path2D = class {};
globalThis.document = {
  hidden: false,
  addEventListener() {},
  createElement() {
    let veri = null;
    return {
      width: 0, height: 0,
      getContext: () => ({
        createImageData: (g, y) => { veri = { data: new Uint8ClampedArray(g * y * 4), width: g, height: y }; return veri; },
        putImageData() {},
      }),
      get __veri() { return veri; },
    };
  },
};

const { tasUret } = await import(pathToFileURL(`${siteJs}/tas.js`));
const { tohumdan } = await import(pathToFileURL(`${siteJs}/gorunum.js`));
// mulberry32 dışa aktarılmıyor: tasUret'in aldığı ilk rastgele diziyi değil, gerçek fonksiyonu kaynaktan çıkarırız.
const kaynak = readFileSync(`${siteJs}/tas.js`, 'utf8');
const bas = kaynak.indexOf('const mulberry32');
const son = kaynak.indexOf('};', bas) + 2;
const mulberry32 = new Function(`${kaynak.slice(bas, son)}; return mulberry32;`)();

const rastgele = mulberry32(42);
const mulberry = Array.from({ length: 5 }, () => rastgele());

const G = 64;
const noktalar = [[0, 0], [G - 1, 0], [0, G - 1], [G - 1, G - 1], [G / 2, G / 2]];
for (let i = 0; i < 11; i++) noktalar.push([(i * 37 + 5) % G, (i * 53 + 11) % G]);

const tuvaller = tasUret({ g: G, y: G, tohum: 12345, adet: 2, birim: 64 });
const dokular = tuvaller.map((t) => {
  const d = t.__veri.data;
  return noktalar.map(([x, y]) => { const i = (y * G + x) * 4; return { x, y, r: d[i], g: d[i + 1], b: d[i + 2] }; });
});

const cikti = {
  tohumdan: { a: tohumdan('a'), Kaan: tohumdan('Kaan'), '1730000000000': tohumdan('1730000000000') },
  mulberry42: mulberry,
  doku: { tohum: 12345, genislik: G, yukseklik: G, birim: 64, adet: 2, ornekler: dokular },
};
const hedef = fileURLToPath(new URL('../src/test/resources/tas_altin.json', import.meta.url));
writeFileSync(hedef, JSON.stringify(cikti, null, 1) + '\n');
