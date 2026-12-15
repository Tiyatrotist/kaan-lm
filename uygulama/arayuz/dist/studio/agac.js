// İş akışı diyagramı yerleşimi (STUDIO.md §17): üstten alta ağaç, kardeşler yan yana. Saf işlevler, DOM yok.
export const OLCU = { w: 232, h: 76, hw: 400, hh: 148, bosx: 24, bosy: 64, kenar: 32 };
export const EN_DERIN = 3;

/** Düz görev listesi → kök düğümler. Kardeşler sira'ya (sonra kimliğe) göre. Üstü bulunmayan görev kök sayılır. */
export function agacKur(gorevler) {
  const harita = new Map(gorevler.map((g) => [g.id, { g, id: g.id, cocuk: [] }]));
  const kokler = [];
  const sirala = (a, b) => (a.g.sira - b.g.sira) || String(a.id).localeCompare(String(b.id), 'tr', { numeric: true });
  for (const d of harita.values()) { const u = d.g.ust_id != null && d.g.ust_id !== d.id ? harita.get(d.g.ust_id) : null; (u ? u.cocuk : kokler).push(d); }
  const gez = (l, n) => { l.sort(sirala); for (const d of l) { d.derinlik = n; gez(d.cocuk, n + 1); } };
  gez(kokler, 1);
  return { kokler, harita };
}

/** Kök listesi (ve isteğe bağlı önizleme düğümleri) altında Hedef düğümüyle birlikte yerleştirir.
 *  Dönüş: { dugumler: [{d, x, y, w, h, ust}], baglar: [{x1, y1, x2, y2}], gen, yuk }. d.hedef = Hedef düğümü. */
export function yerlestir(kokler, onizleme = [], dikey = false) {
  const O = OLCU;
  if (dikey) {   // dar tuval: yaprak kardeşler alt alta, Hedef'ten sol raya bağlı (zoom okunaklı kalır)
    const hedef = { hedef: true, id: '#hedef', cocuk: [...kokler, ...onizleme] }, h = { d: hedef, x: O.kenar, y: O.kenar, w: O.hw, h: O.hh }, dugumler = [h], baglar = [];
    let y = O.kenar + O.hh + 28;
    for (const c of hedef.cocuk) { const n = { d: c, x: O.kenar + 40, y, w: O.w, h: O.h, ust: h }; dugumler.push(n); baglar.push({ x1: O.kenar + 20, y1: h.y + h.h, x2: n.x, y2: y + O.h / 2, sol: true, onizleme: !!c.onizleme }); y += O.h + 16; }
    return { dugumler, baglar, gen: O.kenar * 2 + O.hw, yuk: y - 16 + O.kenar };
  }
  const hedef = { hedef: true, id: '#hedef', cocuk: [...kokler, ...onizleme] };
  const gen = (d) => {
    const k = d.cocuk.length, ic = k ? d.cocuk.reduce((t, c) => t + gen(c), 0) + O.bosx * (k - 1) : 0;
    return (d.gen = Math.max(d.hedef ? O.hw : O.w, ic));
  };
  gen(hedef);
  const dugumler = [], baglar = [];
  const yer = (d, sol, seviye, ust) => {
    const w = d.hedef ? O.hw : O.w, h = d.hedef ? O.hh : O.h;
    const y = O.kenar + (seviye === 0 ? 0 : O.hh + O.bosy + (seviye - 1) * (O.h + O.bosy));
    const n = { d, x: sol + d.gen / 2 - w / 2, y, w, h, ust };
    dugumler.push(n);
    if (ust) baglar.push({ x1: ust.x + ust.w / 2, y1: ust.y + ust.h, x2: n.x + w / 2, y2: y, onizleme: !!d.onizleme });
    const ic = d.cocuk.reduce((t, c) => t + c.gen, 0) + O.bosx * Math.max(0, d.cocuk.length - 1);
    let x = sol + (d.gen - ic) / 2;
    for (const c of d.cocuk) { yer(c, x, seviye + 1, n); x += c.gen + O.bosx; }
  };
  yer(hedef, O.kenar, 0, null);
  const en = Math.max(...dugumler.map((n) => n.y + n.h));
  return { dugumler, baglar, gen: hedef.gen + O.kenar * 2, yuk: en + O.kenar };
}

/** Dik açılı, yumuşak köşeli bağlantı yolu (SVG path). */
export function bagYolu({ x1, y1, x2, y2, sol }) {
  if (sol) return `M${x1} ${y1}V${y2 - 12}Q${x1} ${y2} ${x1 + 12} ${y2}H${x2}`;
  const dx = x2 - x1;
  if (Math.abs(dx) < 1) return `M${x1} ${y1}V${y2}`;
  const orta = (y1 + y2) / 2, r = Math.min(14, Math.abs(dx) / 2, (y2 - y1) / 4), s = Math.sign(dx);
  return `M${x1} ${y1}V${orta - r}Q${x1} ${orta} ${x1 + s * r} ${orta}H${x2 - s * r}Q${x2} ${orta} ${x2} ${orta + r}V${y2}`;
}

/** d düğümü ve altındakiler. */
export function altAgac(d) { const l = [d]; for (const c of d.cocuk) l.push(...altAgac(c)); return l; }
export const yukseklik = (d) => 1 + Math.max(0, ...d.cocuk.map(yukseklik));

/** Görevin yeni üst altında olabileceği düğümler (kendisi ve altı hariç, derinlik ≤ 3). */
export function uygunUstler(harita, d) {
  const yasak = new Set(altAgac(d).map((x) => x.id)), y = yukseklik(d);
  return [...harita.values()].filter((x) => !yasak.has(x.id) && x.derinlik + y <= EN_DERIN);
}

/** Önizleme ağacı ([{baslik, aciklama, alt}]) → yerleştirilebilir sahte düğümler. */
export function onizlemeKur(liste, derin = 1, on = 'o') {
  return liste.map((x, i) => {
    const d = { id: `${on}${i}`, onizleme: true, derinlik: derin, g: { baslik: x.baslik, aciklama: x.aciklama || '', durum: 'yapilacak', dosyalar: [], tur: x.tur || 'yok', model: x.model || null, hedef_dosya: x.hedef_dosya || null, talimat: x.talimat || '' }, cocuk: [] };
    d.cocuk = onizlemeKur(x.alt || [], derin + 1, d.id + '.');
    return d;
  });
}
