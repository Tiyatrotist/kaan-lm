// Satır farkı: ortak baş/son kırpılır, kalanına LCS uygulanır. Dönüş: [{t:' '|'+'|'-', s:satır}]
export function farkHesapla(eski, yeni) {
  const a = eski.split('\n'), b = yeni.split('\n');
  let bas = 0;
  while (bas < a.length && bas < b.length && a[bas] === b[bas]) bas++;
  let son = 0;
  while (son < a.length - bas && son < b.length - bas && a[a.length - 1 - son] === b[b.length - 1 - son]) son++;
  const x = a.slice(bas, a.length - son), y = b.slice(bas, b.length - son);
  const sonuc = a.slice(0, bas).map((s) => ({ t: ' ', s }));
  const n = x.length, m = y.length;
  if (n * m > 4e6) { // shortcut: çok büyük değişiklikte LCS yok, blok olarak göster
    x.forEach((s) => sonuc.push({ t: '-', s })); y.forEach((s) => sonuc.push({ t: '+', s }));
  } else {
    const w = m + 1, T = new Uint32Array((n + 1) * w);
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
      T[i * w + j] = x[i] === y[j] ? T[(i + 1) * w + j + 1] + 1 : Math.max(T[(i + 1) * w + j], T[i * w + j + 1]);
    let i = 0, j = 0;
    while (i < n && j < m) {
      if (x[i] === y[j]) { sonuc.push({ t: ' ', s: x[i] }); i++; j++; }
      else if (T[(i + 1) * w + j] >= T[i * w + j + 1]) sonuc.push({ t: '-', s: x[i++] });
      else sonuc.push({ t: '+', s: y[j++] });
    }
    while (i < n) sonuc.push({ t: '-', s: x[i++] });
    while (j < m) sonuc.push({ t: '+', s: y[j++] });
  }
  for (let k = a.length - son; k < a.length; k++) sonuc.push({ t: ' ', s: a[k] });
  return sonuc;
}
