// Cevaptaki Markdown kod blokları (```dil … ```) ve `satır içi kod`: DOM, yalnızca burada kurulan öğelerle ve textContent ile yazılır
// (model çıktısı hiçbir yerde innerHTML'e girmez, §6). Renklendirici küçük, kendi yazımımız: harici kütüphane/ağ yok (CSP 'self').
import { el } from './gorunum.js?v=20261207174954';

const NOHUT = new Set(('def class return if elif else for while in not and or is import from as with try except finally raise pass break continue lambda yield None True False '
  + 'function const let var new this typeof null undefined true false async await export default switch case do throw catch static void int float double char bool string struct enum public private '
  + 'fn mut impl use match echo fi then done esac select SELECT FROM WHERE INSERT UPDATE DELETE CREATE TABLE JOIN').split(' '));
const DIL_ADI = { py: 'python', js: 'javascript', ts: 'typescript', sh: 'bash', shell: 'bash', yml: 'yaml', md: 'markdown', htm: 'html' };
const DIEZ = new Set(['python', 'bash', 'yaml', 'ruby', 'toml', 'r', 'perl', 'makefile', 'dockerfile']);

/** Kodu renk sınıflı span'lara böler. Her parça textContent ile eklenir; tanınmayan her şey düz metin olarak kalır. */
function renklendir(kod, dil, kap) {
  const yorum = DIEZ.has(dil) ? '#[^\\n]*' : '\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?(?:\\*\\/|$)';
  const re = new RegExp(`(${yorum})|("(?:\\\\.|[^"\\\\\\n])*"?|'(?:\\\\.|[^'\\\\\\n])*'?|\`(?:\\\\.|[^\`\\\\])*\`?)|(\\b\\d[\\d_.]*\\b)|([A-Za-z_]\\w*)`, 'g');
  let son = 0;
  const ekle = (metin, sinif) => { if (metin) kap.append(sinif ? el('span', { class: sinif }, metin) : document.createTextNode(metin)); };
  for (let m; (m = re.exec(kod));) {
    ekle(kod.slice(son, m.index));
    if (m[1]) ekle(m[0], 't-c'); else if (m[2]) ekle(m[0], 't-s'); else if (m[3]) ekle(m[0], 't-n');
    else ekle(m[0], NOHUT.has(m[0]) ? 't-k' : '');
    son = m.index + m[0].length;
    if (!m[0]) re.lastIndex++;
  }
  ekle(kod.slice(son));
}

async function panoyaKopyala(metin) {
  try { await navigator.clipboard.writeText(metin); return true; } catch { /* eski yol */ }
  const g = el('textarea', { 'aria-hidden': 'true', tabindex: '-1' });
  g.value = metin;
  g.style.cssText = 'position:fixed;opacity:0;pointer-events:none';
  document.body.append(g);
  g.select();
  let tamam = false;
  try { tamam = document.execCommand('copy'); } catch { tamam = false; }
  g.remove();
  return tamam;
}

function blok(dil, kod) {
  const ad = DIL_ADI[dil] || dil;
  const ic = el('code', {});
  renklendir(kod, ad, ic);
  const dugme = el('button', { type: 'button', class: 'kod-kopyala' }, 'Kopyala');
  let zaman = 0;
  dugme.addEventListener('click', async () => {
    const tamam = await panoyaKopyala(kod);
    dugme.textContent = tamam ? 'Kopyalandı' : 'Kopyalanamadı';
    clearTimeout(zaman);
    zaman = setTimeout(() => { dugme.textContent = 'Kopyala'; }, 1800);
  });
  return el('div', { class: 'kod-blok' },
    el('div', { class: 'kod-ust' }, el('span', { class: 'kod-dil' }, ad || 'kod'), dugme),
    el('pre', { class: 'kod-ic', tabindex: '0', 'aria-label': ad ? `${ad} kodu` : 'Kod' }, ic));
}

function metinYaz(kap, metin) {
  metin.split(/(`[^`\n]+`)/).forEach((p) => {
    if (p.length > 2 && p.startsWith('`') && p.endsWith('`')) kap.append(el('code', { class: 'kod-satir' }, p.slice(1, -1)));
    else if (p) kap.append(document.createTextNode(p));
  });
}

/** Cevap metnini kap'a yazar: ``` çitleri blok, `…` satır içi kod, gerisi düz metin. Kapanmamış (akan) blok da kod görünür. */
export function kodCiz(kap, metin) {
  kap.textContent = '';
  if (!metin.includes('`')) { kap.textContent = metin; return; }
  const satirlar = metin.split('\n');
  let duz = []; let kod = null; let dil = '';
  const duzBosalt = () => { if (duz.length) metinYaz(kap, duz.join('\n')); duz = []; };
  satirlar.forEach((s) => {
    if (kod === null) {
      const a = /^ {0,3}```\s*([\w+#-]*)/.exec(s);
      if (a) { duzBosalt(); kod = []; dil = a[1].toLowerCase(); return; }
      duz.push(s);
    } else if (/^ {0,3}```\s*$/.test(s)) {
      kap.append(blok(dil, kod.join('\n')));
      kod = null;
    } else kod.push(s);
  });
  if (kod !== null) kap.append(blok(dil, kod.join('\n')));
  else duzBosalt();
}
