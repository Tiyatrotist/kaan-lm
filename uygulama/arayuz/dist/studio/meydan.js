/* Meydan: Kaan'ı sınama alanı (API: /v1/studio/meydan/, sözleşme tmp/meydan/SOZLESME.md).
   studio.js yardımcıları (el, api, toast…) parametre olarak verir. Model çıktısı HER ZAMAN textContent ile yazılır. */
let Y = null;
const S = { bolum: 'satranc', model: 'kaan', skor: { sen: 0, kaan: 0 } };   // oturum boyunca (sayfa yenilenene dek)
const BOLUMLER = [['satranc', 'Satranç'], ['bulmaca', 'Bulmaca'], ['kor', 'Kim daha iyi?'], ['skor', 'Skor tablosu']];
const TURLER = [['sayi_dizisi', 'Sayı dizisi'], ['hesap', 'Hesap'], ['siralama', 'Kim en uzun?'], ['harf', 'Harf oyunu'], [null, 'Karışık']];
const TUR_AD = Object.fromEntries(TURLER.filter((t) => t[0]));
const MODELLER = [{ ad: 'kaan', etiket: 'Kaan 0.4' }, { ad: 'kaanq-1', etiket: 'KaanQ' }];   // /ozet gelince güncellenir
const etiketi = (ad) => (MODELLER.find((m) => m.ad === ad) || { etiket: ad }).etiket;
const GLIF = { k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟' };   // dolu takım; ♟ emoji olmasın diye VS15
const METIN_SECICI = '︎';
const TAS_AD = { k: 'şah', q: 'vezir', r: 'kale', b: 'fil', n: 'at', p: 'piyon' };
const KAYIT = 'meydan_satranc', KAYIT_HAM = 'meydan_satranc_ham';
const depo = {
  oku: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  yaz: (k, v) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* özel pencere */ } },
};
const m = (yol, o) => Y.api('/meydan' + yol, o);
const post = (yol, govde) => m(yol, { metod: 'POST', govde: govde || {} });
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));

/** Ne oldu + ne yapabilirsin. */
function hataYaz(e, ne) {
  if (e instanceof Y.ApiHata && e.durum === 429) return 'Önceki hamle sürüyor, biraz bekle.';
  const t = Y.hataMetni(e);
  return (ne ? ne + ' ' : '') + t + (ne && !/dene/.test(t) ? ' Biraz sonra yeniden dene.' : '');
}
function hataKutu(mesaj, tekrar) {
  const { el } = Y;
  return el('div', { class: 'my-hata-kutu', role: 'alert' }, el('p', { text: mesaj }), tekrar ? el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Yeniden dene', onclick: tekrar }) : null);
}
const iskelet = (y = 48) => Y.el('div', { class: 'st-iskelet', style: `height:${y}px`, 'aria-hidden': 'true' });

/** Segmentli seçici: seçili dilim yaylı kayar. */
function segment(etiket, ogeler, ilk, degis) {
  const { el } = Y;
  let secili = ilk;
  const kaydir = el('span', { class: 'my-seg-kaydir', 'aria-hidden': 'true' });
  const dugmeler = ogeler.map(([k, ad]) => el('button', { type: 'button', role: 'tab', class: 'my-seg-d', 'data-k': k, text: ad, onclick: () => sec(k, true) }));
  const kok = el('div', { class: 'my-seg', role: 'tablist', 'aria-label': etiket }, kaydir, dugmeler);
  function konumla() {
    const d = dugmeler.find((x) => x.dataset.k === secili); if (!d || !d.offsetWidth) return;
    kaydir.style.width = d.offsetWidth + 'px'; kaydir.style.height = d.offsetHeight + 'px';
    kaydir.style.transform = `translate(${d.offsetLeft}px, ${d.offsetTop}px)`;
  }
  function sec(k, kullanici) {
    secili = k;
    for (const d of dugmeler) { const a = d.dataset.k === k; d.setAttribute('aria-selected', String(a)); d.tabIndex = a ? 0 : -1; }
    konumla(); if (kullanici && degis) degis(k);
  }
  kok.addEventListener('keydown', (o) => {
    const i = dugmeler.findIndex((d) => d.dataset.k === secili), j = o.key === 'ArrowRight' ? i + 1 : o.key === 'ArrowLeft' ? i - 1 : -1;
    if (j < 0 || j >= dugmeler.length) return; o.preventDefault(); dugmeler[j].focus(); sec(dugmeler[j].dataset.k, true);
  });
  sec(ilk, false);
  new ResizeObserver(() => { konumla(); kok.classList.add('my-hazir'); }).observe(kok);
  return { kok, sec: (k) => sec(k, false), al: () => secili, kilit: (v) => dugmeler.forEach((d) => { d.disabled = v; }) };
}
const modelSegment = (ilk, degis) => segment('Model', MODELLER.map((x) => [x.ad, x.etiket]), ilk, degis);

/* ======================= SATRANÇ ======================= */
const kareAd = (f, r) => 'abcdefgh'[f] + (8 - r);
const kareKonum = (sq) => [sq.charCodeAt(0) - 97, 8 - Number(sq[1])];
const beyazMi = (ch) => ch === ch.toUpperCase();

function satrancKur() {
  const { el, ic } = Y;
  const st = { oyun: null, sec: null, bekle: false, terfi: null, ham: {}, model: S.model, ilk: true };
  const taslar = new Map();   // kare -> {el, ch}
  const kareler = new Map();
  const kareDiz = [];
  for (let r = 0; r < 8; r++) for (let f = 0; f < 8; f++) {
    const sq = kareAd(f, r);
    const b = el('button', { type: 'button', class: 'my-kare ' + ((f + r) % 2 ? 'my-k' : 'my-a'), 'data-sq': sq, onclick: () => kareTikla(sq) },
      f === 0 ? el('span', { class: 'my-et my-et-r', 'aria-hidden': 'true', text: String(8 - r) }) : null,
      r === 7 ? el('span', { class: 'my-et my-et-f', 'aria-hidden': 'true', text: 'abcdefgh'[f] }) : null);
    kareler.set(sq, b); kareDiz.push(b);
  }
  const tasKat = el('div', { class: 'my-taslar', 'aria-hidden': 'true' });
  const dusunuyor = el('div', { class: 'my-dusunuyor', role: 'status', hidden: true }, el('span', { class: 'st-nokta', 'aria-hidden': 'true' }), 'Kaan düşünüyor…');
  const terfiKat = el('div', { class: 'my-terfi-kat', hidden: true });
  const baslaKart = el('div', { class: 'my-tahta-kart' },
    el('p', { class: 'my-tahta-kart-b', text: 'Beyazla sen başlarsın.' }), el('p', { class: 'st-not', text: 'Taşı seç, noktayla işaretlenen kareye dokun.' }),
    el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Oyuna başla', onclick: () => yeniOyun(true) }));
  const baslaKat = el('div', { class: 'my-tahta-ust-kat' }, baslaKart);
  const tahta = el('div', { class: 'my-tahta', role: 'group', 'aria-label': 'Satranç tahtası' }, el('div', { class: 'my-kareler' }, kareDiz), tasKat, dusunuyor, terfiKat, baslaKat);
  const durumSatir = el('p', { class: 'my-durum-satir', role: 'status' });
  const gecSon = el('p', { class: 'my-gec-son', hidden: true, text: 'Kaan geçersiz hamle yazdı, rastgele oynandı.' });
  const hamleListe = el('ol', { class: 'my-hamleler', 'aria-label': 'Hamle listesi' });
  const hamleKap = el('div', { class: 'my-hamle-kap' }, hamleListe);
  const sonucKart = el('div', { class: 'my-sonuc-kart', hidden: true });
  const hataYer = el('div', { class: 'my-hata-yer' });
  const yeniDugme = el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Yeni oyun', onclick: () => yeniOyun() });
  const teslimDugme = el('button', { type: 'button', class: 'st-dugme', text: 'Teslim ol', onclick: teslimOl });
  const seg = modelSegment(st.model, (k) => { st.model = S.model = k; });
  const yan = el('div', { class: 'my-yan' },
    sonucKart, el('div', { class: 'my-dugmeler' }, yeniDugme, teslimDugme),
    el('div', { class: 'my-alan' }, el('p', { class: 'my-etiket', text: 'Karşındaki model' }), seg.kok, el('p', { class: 'st-not my-model-not', text: 'Seçim yeni oyunda geçerli olur.' })), hataYer,
    el('div', { class: 'my-alan' }, el('p', { class: 'my-etiket', text: 'Hamleler' }), hamleKap));
  const kok = el('section', { class: 'my-bolum my-sat', 'aria-label': 'Satranç' }, el('div', { class: 'my-tahta-sutun' }, durumSatir, gecSon, tahta), yan);

  /* --- taşlar: FEN'den yerleştir; yeni konumda kayarak gelir --- */
  const konumYaz = (e, sq) => { const [f, r] = kareKonum(sq); e.style.transform = `translate(${f * 100}%, ${r * 100}%)`; };
  const glif = (ch) => GLIF[ch.toLowerCase()] + METIN_SECICI;
  function tasKur(ch, sq, anim) {
    const e = el('div', { class: 'my-tas ' + (beyazMi(ch) ? 'my-tb' : 'my-ts') + (anim ? ' my-yeni' : ''), text: glif(ch) });
    konumYaz(e, sq); tasKat.append(e); return { el: e, ch };
  }
  function tasGit(t) { t.el.classList.add('my-git'); setTimeout(() => t.el.remove(), 260); }
  function fenCoz(fen) {
    const yeni = new Map(); let r = 0, f = 0;
    for (const c of fen.split(' ')[0]) { if (c === '/') { r++; f = 0; } else if (/\d/.test(c)) f += Number(c); else { yeni.set(kareAd(f, r), c); f++; } }
    return yeni;
  }
  function tasYaz(fen, sonlar) {
    const yeni = fenCoz(fen), eski = new Map(taslar), son = new Map(), kalan = [], kaynak = {};
    for (const u of sonlar || []) kaynak[u.slice(2, 4)] = u.slice(0, 2);
    for (const [sq, ch] of yeni) { const t = eski.get(sq); if (t && t.ch === ch) { son.set(sq, t); eski.delete(sq); } else kalan.push([sq, ch]); }
    const yenidenKullan = (sq, ch, os, t) => { eski.delete(os); if (t.ch !== ch) { t.ch = ch; t.el.textContent = glif(ch); t.el.classList.toggle('my-tb', beyazMi(ch)); t.el.classList.toggle('my-ts', !beyazMi(ch)); } konumYaz(t.el, sq); son.set(sq, t); };
    const ikinci = [];
    for (const [sq, ch] of kalan) { const os = kaynak[sq], t = os && eski.get(os); if (t && beyazMi(t.ch) === beyazMi(ch)) yenidenKullan(sq, ch, os, t); else ikinci.push([sq, ch]); }
    for (const [sq, ch] of ikinci) {
      const [os, t] = [...eski].find(([, x]) => x.ch === ch) || [];
      if (t) yenidenKullan(sq, ch, os, t); else son.set(sq, tasKur(ch, sq, !st.ilk));
    }
    for (const t of eski.values()) tasGit(t);
    taslar.clear(); for (const [k, v] of son) taslar.set(k, v);
    st.ilk = false;
  }
  function yerelHamle(uci) {   // yanıt gelene dek kullanıcının taşı hemen kayar
    const [a, b] = [uci.slice(0, 2), uci.slice(2, 4)], t = taslar.get(a); if (!t) return;
    const y = taslar.get(b); if (y) tasGit(y);
    taslar.delete(a); konumYaz(t.el, b); taslar.set(b, t);
    if (uci[4]) { t.ch = uci[4].toUpperCase(); t.el.textContent = glif(t.ch); }
  }

  /* --- seçim, hedefler, vurgu --- */
  const yasal = () => (st.oyun && st.oyun.durum === 'devam' && !st.bekle ? st.oyun.yasal || [] : []);
  const hedefler = (sq) => [...new Set(yasal().filter((u) => u.startsWith(sq)).map((u) => u.slice(2, 4)))];
  const adim = (sq) => { const t = taslar.get(sq); return t ? `${sq}, ${beyazMi(t.ch) ? 'beyaz' : 'siyah'} ${TAS_AD[t.ch.toLowerCase()]}` : sq; };
  function boya() {
    const o = st.oyun, son = o && o.hamleler.length ? o.hamleler[o.hamleler.length - 1].uci : '';
    const hd = st.sec ? hedefler(st.sec) : [], oynanabilir = new Set(yasal().map((u) => u.slice(0, 2)));
    for (const [sq, b] of kareler) {
      const hedef = hd.includes(sq), t = taslar.get(sq);
      b.classList.toggle('my-sec', sq === st.sec); b.classList.toggle('my-hedef', hedef && !t); b.classList.toggle('my-yakala', hedef && !!t);
      b.classList.toggle('my-son', sq === son.slice(0, 2) || sq === son.slice(2, 4));
      b.tabIndex = oynanabilir.has(sq) || hedef ? 0 : -1;
      b.setAttribute('aria-label', adim(sq) + (hedef ? ', hamle yapılabilir' : '') + (sq === st.sec ? ', seçili' : ''));
      b.setAttribute('aria-pressed', sq === st.sec ? 'true' : 'false');
      b.style.cursor = oynanabilir.has(sq) || hedef ? 'pointer' : 'default';
    }
    for (const [sq, t] of taslar) t.el.classList.toggle('my-ucta', sq === st.sec);
  }
  function kareTikla(sq) {
    if (!yasal().length || st.terfi) return;
    if (st.sec && hedefler(st.sec).includes(sq)) return oyna(st.sec, sq);
    st.sec = (sq !== st.sec && hedefler(sq).length) ? sq : null; boya();
  }
  const TERFI = [['q', 'Vezir'], ['r', 'Kale'], ['b', 'Fil'], ['n', 'At']];
  function oyna(a, b) {
    if (yasal().some((u) => u.startsWith(a + b) && u.length === 5)) return terfiSor(a, b);
    gonder(a + b);
  }
  function terfiSor(a, b) {
    st.terfi = { a, b }; bosalt(terfiKat);
    terfiKat.append(el('div', { class: 'my-terfi', role: 'group', 'aria-label': 'Terfi taşı' }, el('p', { class: 'my-etiket', text: 'Piyon neye dönüşsün?' }),
      el('div', { class: 'my-terfi-dizi' }, TERFI.map(([k, ad], i) => el('button', { type: 'button', class: 'my-terfi-d' + (i === 0 ? ' my-varsayilan' : ''), onclick: () => { terfiKapat(); gonder(a + b + k); } },
        el('span', { class: 'my-terfi-glif', 'aria-hidden': 'true', text: GLIF[k] + METIN_SECICI }), el('span', { text: ad })))),
      el('button', { type: 'button', class: 'st-dugme st-yalin', text: 'Vazgeç', onclick: terfiKapat })));
    terfiKat.hidden = false; requestAnimationFrame(() => terfiKat.querySelector('.my-varsayilan').focus({ preventScroll: true }));
  }
  function terfiKapat() { st.terfi = null; terfiKat.hidden = true; bosalt(terfiKat); }
  terfiKat.addEventListener('keydown', (o) => { if (o.key === 'Escape') { o.stopPropagation(); terfiKapat(); } });

  /* --- sunucuyla --- */
  function uygula(o) {
    st.oyun = o; st.sec = null;
    if (o.kaan_hamle && o.kaan_hamle.gecersiz) { st.ham[o.hamleler.length - 1] = o.kaan_hamle.ham || ''; depo.yaz(KAYIT_HAM, JSON.stringify({ id: o.id, ham: st.ham })); }
    tasYaz(o.fen, o.hamleler.slice(-2).map((h) => h.uci)); ciz();
  }
  async function gonder(uci) {
    st.bekle = true; st.sec = null; hataYer.replaceChildren(); yerelHamle(uci); ciz();
    try { uygula(await post(`/satranc/${st.oyun.id}/hamle`, { uci })); }
    catch (e) { Y.toast(hataYaz(e)); }
    st.bekle = false; if (st.oyun) { tasYaz(st.oyun.fen); } ciz();
  }
  async function yeniOyun(dogrudan) {
    if (!dogrudan && st.oyun && st.oyun.durum === 'devam' && !(await Y.onay('Yeni oyun', 'Süren oyun bırakılır ve Kaan kazanmış sayılır. Yeni oyun başlasın mı?', 'Başlat'))) return;
    st.bekle = true; ciz();
    try {
      const o = await post('/satranc', { model: st.model });
      st.ham = {}; depo.yaz(KAYIT, o.id); depo.yaz(KAYIT_HAM, null); hataYer.replaceChildren(); uygula(o);
    } catch (e) { hataYer.replaceChildren(hataKutu(hataYaz(e, 'Oyun başlamadı.'), () => yeniOyun(true))); }
    st.bekle = false; ciz();
  }
  async function teslimOl() {
    if (!(await Y.onay('Teslim ol', 'Oyunu bırakırsan Kaan kazanmış sayılır.', 'Teslim ol'))) return;
    st.bekle = true; ciz();
    try { uygula(await post(`/satranc/${st.oyun.id}/teslim`)); } catch (e) { Y.toast(hataYaz(e)); }
    st.bekle = false; ciz();
  }
  async function devam() {
    const id = depo.oku(KAYIT);
    tasYaz('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'); st.ilk = false;
    if (!id) return ciz();
    try {
      const h = JSON.parse(depo.oku(KAYIT_HAM) || 'null'); if (h && h.id === id) st.ham = h.ham || {};
    } catch { /* bozuk kayıt */ }
    try { const o = await m(`/satranc/${encodeURIComponent(id)}`); st.model = S.model = o.model; seg.sec(o.model); uygula(o); }
    catch (e) {
      if (e instanceof Y.ApiHata && e.durum === 404) depo.yaz(KAYIT, null);
      else hataYer.replaceChildren(hataKutu(hataYaz(e, 'Süren oyun açılamadı.'), devam));
      ciz();
    }
  }

  /* --- çizim --- */
  function ciz() {
    const o = st.oyun, bitti = !!o && o.durum !== 'devam', sira = !!o && !bitti && !st.bekle;
    tahta.classList.toggle('my-bekle', st.bekle); tahta.classList.toggle('my-pasif', !o);
    baslaKat.hidden = !!o; dusunuyor.hidden = !(st.bekle && o && o.durum === 'devam' && !st.terfi);
    if (!o) durumSatir.textContent = 'Beyaz sensin, Kaan siyahla oynar.';
    else if (st.bekle) durumSatir.textContent = 'Kaan düşünüyor…';
    else if (bitti) durumSatir.textContent = o.sonuc || 'Oyun bitti.';
    else durumSatir.textContent = 'Sıra sende. Beyazla oynuyorsun.';
    durumSatir.classList.toggle('my-sira', sira);
    const sh = o && o.hamleler[o.hamleler.length - 1]; gecSon.hidden = !(sh && sh.kim === 'kaan' && sh.gecersiz);
    teslimDugme.hidden = !o || bitti; yeniDugme.hidden = !o || bitti; yeniDugme.disabled = st.bekle; teslimDugme.disabled = st.bekle;
    kok.querySelector('.my-model-not').hidden = !o || bitti;
    sonucYaz(); hamleYaz(); boya();
  }
  function sonucYaz() {
    const o = st.oyun; sonucKart.hidden = !(o && o.durum !== 'devam'); if (sonucKart.hidden) { bosalt(sonucKart); return; }
    const anahtar = o.durum + o.id; if (sonucKart.dataset.k === anahtar) return; sonucKart.dataset.k = anahtar;
    sonucKart.className = 'my-sonuc-kart my-sonuc-' + o.durum;
    sonucKart.replaceChildren(el('p', { class: 'my-etiket', text: 'Oyun sonu' }), el('p', { class: 'my-sonuc-metin', text: o.sonuc || 'Oyun bitti.' }),
      el('p', { class: 'st-not', text: `${etiketi(o.model)} ile ${o.hamleler.length} yarım hamle oynandı.` }),
      el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Yeniden oyna', onclick: () => yeniOyun(true) }));
    sonucKart.scrollIntoView({ block: 'nearest', behavior: Y.azaltilmis() ? 'auto' : 'smooth' });
  }
  function hamleYaz() {
    const h = st.oyun ? st.oyun.hamleler : [], satirSayi = Math.ceil(h.length / 2), onceki = st.satirSayi || 0; st.satirSayi = satirSayi;
    hamleListe.replaceChildren();
    if (!h.length) { hamleListe.append(el('li', { class: 'my-hamle-bos', text: 'Henüz hamle yok.' })); return; }
    for (let i = 0; i < h.length; i += 2) {
      const bs = [h[i], h[i + 1]];
      const hucre = (x, j) => el('span', { class: 'my-hamle' + (x && x.gecersiz ? ' my-gec' : ''), text: x ? x.san : '' });
      const li = el('li', { class: 'my-hamle-satir' + (i / 2 === satirSayi - 1 && satirSayi > onceki - 1 && st.oyun && onceki ? ' my-yeni-satir' : '') }, el('span', { class: 'my-no', text: String(i / 2 + 1) + '.' }), hucre(bs[0], i), hucre(bs[1], i + 1));
      if (bs[1] && bs[1].gecersiz) {
        const ham = st.ham[i + 1];
        li.append(el('p', { class: 'my-gec-not' }, 'Kaan geçersiz hamle yazdı, rastgele oynandı.', ham ? el('span', { class: 'my-gec-ham', text: ' Yazdığı: ' }) : null));
        if (ham) li.lastChild.lastChild.append(el('code', { text: ham }));
      }
      hamleListe.append(li);
    }
    hamleKap.scrollTop = hamleKap.scrollHeight;
  }
  tasYaz('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'); st.ilk = false; ciz();
  return { kok, ac: () => { if (!st.oyun && !st.yuklendi) { st.yuklendi = true; devam(); } } };
}

function bosalt(n) { n.replaceChildren(); }

/* ======================= BULMACA ======================= */
function bulmacaKur() {
  const { el, ic } = Y;
  const st = { tur: null, soru: null, sonuc: null, yukle: false, model: S.model, sayac: 0 };
  const cipler = TURLER.map(([k, ad]) => el('button', { type: 'button', class: 'st-cip my-cip', 'data-k': String(k), text: ad, 'aria-pressed': String(k === st.tur), onclick: () => { st.tur = k; cipler.forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.k === String(k)))); yeni(); } }));
  const skor = el('p', { class: 'my-skor', 'aria-live': 'polite' });
  const seg = modelSegment(st.model, (k) => { st.model = S.model = k; });
  const soruYer = el('div', { class: 'my-soru-kart' });
  const girdi = el('input', { type: 'text', class: 'my-girdi', 'aria-label': 'Cevabın', placeholder: 'Cevabın', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', enterkeyhint: 'send' });
  const cevapla = el('button', { type: 'submit', class: 'st-dugme st-ana-dugme', text: 'Cevapla' });
  const form = el('form', { class: 'my-form-satir', onsubmit: (o) => { o.preventDefault(); gonder(); } }, girdi, cevapla);
  const sonucYer = el('div', { class: 'my-sonuc-yer' });
  const kok = el('section', { class: 'my-bolum my-bul', 'aria-label': 'Bulmaca' },
    el('div', { class: 'my-sira-ust' }, el('div', { class: 'my-cipler', role: 'group', 'aria-label': 'Bulmaca türü' }, cipler), skor),
    el('div', { class: 'my-alan my-alan-yatay' }, el('p', { class: 'my-etiket', text: 'Seninle yarışan model' }), seg.kok),
    soruYer, form, sonucYer);
  const skorYaz = () => { skor.replaceChildren(el('span', { text: 'Skor ' }), el('strong', { text: `Sen ${S.skor.sen} – Kaan ${S.skor.kaan}` })); };
  function soruYaz() {
    soruYer.replaceChildren();
    if (st.yukle) { soruYer.append(iskelet(18), iskelet(44)); soruYer.setAttribute('aria-busy', 'true'); return; }
    soruYer.removeAttribute('aria-busy');
    if (st.hata) { soruYer.append(hataKutu(st.hata, yeni)); return; }
    if (!st.soru) return;
    soruYer.append(el('p', { class: 'my-etiket', text: st.soru.tur_adi }), el('p', { class: 'my-soru', text: st.soru.soru }));
  }
  async function yeni() {
    const n = ++st.sayac; st.yukle = true; st.hata = null; st.soru = st.sonuc = null; sonucYer.replaceChildren(); girdi.value = '';
    cevapla.disabled = girdi.disabled = true; soruYaz();
    try { const s = await post('/bulmaca', st.tur ? { tur: st.tur } : {}); if (n !== st.sayac) return; st.soru = s; }
    catch (e) { if (n !== st.sayac) return; st.hata = hataYaz(e, 'Bulmaca gelmedi.'); }
    st.yukle = false; soruYaz(); girdi.disabled = !st.soru; cevapla.disabled = !st.soru;
    if (st.soru && !matchMedia('(pointer: coarse)').matches) girdi.focus({ preventScroll: true });
  }
  async function gonder() {
    const c = girdi.value.trim(); if (!c || !st.soru || st.bekle) return;
    st.bekle = true; cevapla.disabled = girdi.disabled = true; cevapla.textContent = 'Kaan da cevaplıyor…';
    sonucYer.replaceChildren(el('div', { class: 'my-sonuc-iki' }, iskelet(96), iskelet(96)));
    try {
      const soru = st.soru, s = await post(`/bulmaca/${soru.id}/cevap`, { cevap: c, model: st.model });
      S.skor.sen += s.sen.dogru ? 1 : 0; S.skor.kaan += s.kaan.dogru ? 1 : 0; skorYaz();
      if (soru === st.soru) sonucCiz(s);   // cevap sürerken yeni soruya geçildiyse eski sonucu gösterme
    } catch (e) {
      sonucYer.replaceChildren(); girdi.disabled = false; cevapla.disabled = false;
      if (e instanceof Y.ApiHata && e.durum === 409) { Y.toast('Bu bulmacayı zaten cevapladın.'); yeni(); }
      else sonucYer.append(hataKutu(hataYaz(e, 'Cevap gönderilemedi.'), null));
    }
    st.bekle = false; cevapla.textContent = 'Cevapla';
  }
  function isaret(dogru) {
    return el('span', { class: 'my-isaret ' + (dogru ? 'my-dogru' : 'my-yanlis') }, ic(dogru ? 'onay' : 'kapat'), dogru ? 'Doğru' : 'Yanlış');
  }
  function sonucCiz(s) {
    const sutun = (baslik, dogru, cevap, ham) => el('div', { class: 'my-sonuc-k ' + (dogru ? 'my-s-dogru' : 'my-s-yanlis') },
      el('p', { class: 'my-etiket', text: baslik }), isaret(dogru),
      el('p', { class: 'my-sonuc-cevap' }, ham ? 'Cevabı: ' : 'Cevabın: ', el('span', { class: ham ? 'my-ham' : 'my-cevap-m', text: cevap || '—' })));
    sonucYer.replaceChildren(el('div', { class: 'my-sonuc-iki st-gir' }, sutun('Sen', s.sen.dogru, s.sen.cevap, false), sutun(etiketi(s.kaan.model), s.kaan.dogru, s.kaan.cevap, true)),
      el('p', { class: 'my-dogru-cevap' }, 'Doğru cevap: ', el('strong', { text: s.dogru_cevap })),
      el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Sıradaki', onclick: yeni }));
    sonucYer.scrollIntoView({ block: 'nearest', behavior: Y.azaltilmis() ? 'auto' : 'smooth' });
  }
  skorYaz(); cipler[4].setAttribute('aria-pressed', 'true');
  return { kok, ac: () => { if (!st.soru && !st.yukle && !st.hata) yeni(); } };
}

/* ======================= KİM DAHA İYİ? ======================= */
function korKur() {
  const { el } = Y;
  const st = { faz: 'bos', k: null, oy: null };
  const MAX = 500;
  const ta = el('textarea', { class: 'my-ta', rows: 3, maxlength: MAX, 'aria-label': 'İstemin', placeholder: 'İki modele de aynı şeyi sor. Örnek: Bir kedinin bahçedeki gününü anlat.' });
  const sayac = el('span', { class: 'my-sayac', 'aria-live': 'off', text: `0/${MAX}` });
  const sor = el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'İki modele sor', disabled: true, onclick: gonder });
  const yer = el('div', { class: 'my-kor-yer' });
  const kok = el('section', { class: 'my-bolum my-kor', 'aria-label': 'Kim daha iyi?' },
    el('div', { class: 'my-alan' }, ta, el('div', { class: 'my-kor-alt' }, sayac, sor)),
    el('p', { class: 'st-not my-gizli-not', text: 'İstem ve cevaplar saklanmaz, yalnız oy sayılır.' }), yer);
  ta.addEventListener('input', () => { sayac.textContent = `${ta.value.length}/${MAX}`; sayac.classList.toggle('my-sinir', ta.value.length >= MAX - 20); sor.disabled = !ta.value.trim() || st.faz === 'bekle'; });
  function kart(harf, cevap) {
    const acil = el('div', { class: 'my-acil' }, el('div', { class: 'my-acil-ic' }));
    const k = el('article', { class: 'my-cevap-kart', 'aria-label': `${harf} cevabı` },
      el('div', { class: 'my-cevap-ust' }, el('span', { class: 'my-harf', 'aria-hidden': 'true', text: harf }), acil),
      cevap == null ? el('div', { class: 'my-cevap-iskelet' }, iskelet(14), iskelet(14), iskelet(14)) : el('p', { class: 'my-cevap-metin', text: cevap }));
    return k;
  }
  function yerYaz() {
    yer.replaceChildren();
    if (st.faz === 'bos') return;
    if (st.faz === 'hata') { yer.append(hataKutu(st.hata, gonder)); return; }
    if (st.faz === 'bekle') { yer.append(el('p', { class: 'st-durum', role: 'status' }, el('span', { class: 'st-nokta', 'aria-hidden': 'true' }), 'İki model de cevap yazıyor…'), el('div', { class: 'my-cevap-cift' }, kart('A', null), kart('B', null))); return; }
    st.kartlar = [kart('A', st.k.a.cevap), kart('B', st.k.b.cevap)];
    yer.append(el('div', { class: 'my-cevap-cift st-gir' }, st.kartlar), el('div', { class: 'my-oy-yer' }));
    oyYaz();
  }
  function oyYaz() {
    const y = yer.querySelector('.my-oy-yer'); y.replaceChildren();
    if (st.faz === 'oy') {
      y.append(el('p', { class: 'my-etiket', text: 'Hangisi daha iyi?' }), el('div', { class: 'my-oy-dizi' }, [['a', 'A daha iyi'], ['esit', 'Berabere'], ['b', 'B daha iyi']].map(([k, ad]) => el('button', { type: 'button', class: 'st-dugme my-oy', text: ad, onclick: () => oyVer(k) }))));
    } else if (st.faz === 'bitti') {
      y.append(el('button', { type: 'button', class: 'st-dugme st-tonal', text: 'Yeni karşılaştırma', onclick: () => { st.faz = 'bos'; ta.value = ''; ta.dispatchEvent(new Event('input')); yerYaz(); ta.focus({ preventScroll: true }); } }));
    }
  }
  async function gonder() {
    const istem = ta.value.trim(); if (!istem || st.faz === 'bekle') return;
    st.faz = 'bekle'; sor.disabled = true; yerYaz();
    try { st.k = await post('/kor', { istem }); st.faz = 'oy'; }
    catch (e) { st.faz = 'hata'; st.hata = hataYaz(e, 'Cevaplar gelmedi.'); }
    sor.disabled = !ta.value.trim(); yerYaz();
  }
  async function oyVer(secim) {
    for (const d of yer.querySelectorAll('.my-oy')) d.disabled = true;
    try {
      const s = await post(`/kor/${st.k.id}/oy`, { secim }); st.faz = 'bitti';
      oyYaz();
      [['a', s.a_etiket], ['b', s.b_etiket]].forEach(([k, e], i) => {
        const kt = st.kartlar[i], ic = kt.querySelector('.my-acil-ic');
        ic.append(el('span', { class: 'my-model', text: e })); if (secim === k) ic.append(el('span', { class: 'my-secildi', text: 'Seçtiğin' }));
        kt.classList.toggle('my-kazanan', secim === k);
        requestAnimationFrame(() => requestAnimationFrame(() => kt.classList.add('my-acildi')));
      });
      if (secim === 'esit') yer.querySelector('.my-oy-yer').prepend(el('p', { class: 'my-berabere', text: 'Berabere dedin.' }));
    } catch (e) {
      if (e instanceof Y.ApiHata && e.durum === 409) { Y.toast('Bu karşılaştırmaya zaten oy verdin.'); st.faz = 'bitti'; oyYaz(); }
      else { Y.toast(hataYaz(e, 'Oy sayılmadı.')); for (const d of yer.querySelectorAll('.my-oy')) d.disabled = false; }
    }
  }
  return { kok, ac() {} };
}

/* ======================= SKOR TABLOSU ======================= */
const yuzde = (d, t) => (t ? Math.round((d / t) * 100) : 0);
function skorKur() {
  const { el } = Y;
  const kok = el('section', { class: 'my-bolum my-skor-bolum', 'aria-label': 'Skor tablosu' });
  let n = 0;
  const cubuk = (oran, ad) => el('span', { class: 'my-cubuk', role: 'img', 'aria-label': `${ad}: yüzde ${Math.round(oran * 100)}` }, el('span', { class: 'my-cubuk-dolu', style: `--d:${oran}` }));
  const stat = (ad, d) => el('div', { class: 'my-stat' }, el('span', { class: 'my-stat-d', text: String(d) }), el('span', { class: 'my-stat-a', text: ad }));
  const kart = (baslik, ...c) => el('section', { class: 'my-skor-kart st-gir' }, el('h2', { class: 'my-baslik', text: baslik }), ...c);
  function ciz(o) {
    kok.replaceChildren();
    if (o.modeller && o.modeller.length) MODELLER.splice(0, MODELLER.length, ...o.modeller);
    o = { ...o, modeller: MODELLER };
    const satr = o.satranc || {}, bul = o.bulmaca || { insan: { dogru: 0, toplam: 0 }, modeller: {}, turler: {} }, kor = o.kor || {}, ben = o.ben || {};
    const bos = !Object.values(satr).some((x) => x.oyun) && !(bul.insan && bul.insan.toplam) && !Object.values(kor).some((x) => x.toplam);
    const kartlar = [];
    if (bos) kok.append(el('div', { class: 'my-bos st-gir' }, el('p', { class: 'my-bos-b', text: 'Henüz oyun yok. İlk hamleyi sen yap.' }), el('p', { class: 'st-not', text: 'Skorlar herkesin oyunlarından oluşur. Bir oyun bitince burada görünür.' }),
      el('button', { type: 'button', class: 'st-dugme st-ana-dugme', text: 'Satranca git', onclick: () => S.git && S.git('satranc') })));
    else {
      kartlar.push(kart('Satranç', ...o.modeller.map((md) => {
        const x = satr[md.ad]; if (!x || !x.oyun) return el('div', { class: 'my-model-satir' }, el('p', { class: 'my-model-ad', text: md.etiket }), el('p', { class: 'st-not', text: 'Bu modelle henüz oyun yok.' }));
        return el('div', { class: 'my-model-satir' }, el('p', { class: 'my-model-ad', text: md.etiket }),
          el('div', { class: 'my-stat-dizi', style: '--n:4' }, stat('oyun', x.oyun), stat('Kaan kazandı', x.kaan_kazandi), stat('insan kazandı', x.insan_kazandi), stat('berabere', x.berabere)),
          el('div', { class: 'my-oran' }, el('span', { class: 'my-oran-a', text: 'Geçerli hamle oranı' }), el('strong', { text: `%${Math.round(x.gecerli_hamle_orani * 100)}` })), cubuk(x.gecerli_hamle_orani, md.etiket + ' geçerli hamle oranı'));
      })));
      const satirlar = [['İnsanlar', bul.insan.dogru, bul.insan.toplam], ...o.modeller.map((md) => [md.etiket, (bul.modeller[md.ad] || { dogru: 0 }).dogru, (bul.modeller[md.ad] || { toplam: 0 }).toplam])];
      const turAnahtar = Object.keys(bul.turler || {});
      kartlar.push(kart('Bulmaca', ...satirlar.map(([ad, d, t]) => el('div', { class: 'my-model-satir' }, el('div', { class: 'my-oran' }, el('span', { class: 'my-model-ad', text: ad }), el('span', { class: 'my-oran-d' }, el('strong', { text: `%${yuzde(d, t)}` }), el('span', { class: 'st-not', text: ` doğru (${d}/${t})` }))), cubuk(t ? d / t : 0, ad + ' doğru oranı'))),
        turAnahtar.length ? el('div', { class: 'my-tablo-kap' }, el('table', { class: 'my-tablo' }, el('caption', { text: 'Türe göre doğru cevap' }),
          el('thead', {}, el('tr', {}, el('th', { scope: 'col', text: 'Tür' }), el('th', { scope: 'col', text: 'İnsan' }), el('th', { scope: 'col', text: 'Modeller' }))),
          el('tbody', {}, turAnahtar.map((t) => el('tr', {}, el('th', { scope: 'row', text: TUR_AD[t] || t }), [bul.turler[t].insan, bul.turler[t].kaan].map((v) => el('td', { text: v ? `${v[0]}/${v[1]}` : '—' }))))))) : null));
      kartlar.push(kart('Kim daha iyi?', ...o.modeller.map((md) => {
        const x = kor[md.ad]; if (!x || !x.toplam) return el('div', { class: 'my-model-satir' }, el('p', { class: 'my-model-ad', text: md.etiket }), el('p', { class: 'st-not', text: 'Henüz oy yok.' }));
        return el('div', { class: 'my-model-satir' }, el('div', { class: 'my-oran' }, el('span', { class: 'my-model-ad', text: md.etiket }), el('span', { class: 'my-oran-d' }, el('strong', { text: `%${yuzde(x.galibiyet, x.toplam)}` }), el('span', { class: 'st-not', text: ` galibiyet (${x.galibiyet}/${x.toplam}, ${x.esit} berabere)` }))), cubuk(x.galibiyet / x.toplam, md.etiket + ' galibiyet oranı'));
      })));
      kok.append(el('div', { class: 'my-skor-izgara' }, kartlar));
    }
    kok.append(el('div', { class: 'my-ben st-gir' }, el('h2', { class: 'my-baslik', text: 'Senin skorun' }),
      el('div', { class: 'my-stat-dizi', style: '--n:3' }, stat('satranç oyunu', ben.satranc_oyun || 0), stat(`bulmaca doğru (${ben.bulmaca_toplam || 0} denemede)`, ben.bulmaca_dogru || 0), stat('kör oy', ben.kor_oy || 0))));
  }
  async function yukle() {
    const k = ++n; kok.replaceChildren(el('div', { class: 'my-skor-izgara', 'aria-busy': 'true', 'aria-label': 'Skorlar yükleniyor' }, iskelet(160), iskelet(160), iskelet(160)));
    try { const o = await m('/ozet'); if (k === n) ciz(o); }
    catch (e) { if (k === n) kok.replaceChildren(hataKutu(hataYaz(e, 'Skor tablosu açılamadı.'), yukle)); }
  }
  return { kok, ac: yukle };
}

/* ======================= KABUK ======================= */
export function meydanKur(kapsayici, yardimci) {
  Y = yardimci; const { el } = Y;
  const bolumler = { satranc: satrancKur(), bulmaca: bulmacaKur(), kor: korKur(), skor: skorKur() };
  const seg = segment('Meydan bölümleri', BOLUMLER, S.bolum, (k) => ac(k));
  function ac(k) {
    S.bolum = k; seg.sec(k);
    for (const [ad, b] of Object.entries(bolumler)) {
      const goster = ad === k; if (b.kok.hidden === !goster) continue;
      b.kok.hidden = !goster; if (goster) { b.kok.classList.remove('st-gir'); void b.kok.offsetWidth; b.kok.classList.add('st-gir'); b.ac(); }
    }
  }
  S.git = ac;
  const kok = el('div', { class: 'my' }, el('div', { class: 'my-ic' },
    el('header', { class: 'my-ust' }, el('h2', { class: 'my-ad', text: 'Kaan\'ı meydanda dene' }),
      el('p', { class: 'my-ozet', text: 'Satranç oyna, Kaan\'la aynı bulmacayı çöz, iki modelin cevabını adını bilmeden karşılaştır.' })),
    seg.kok, ...Object.values(bolumler).map((b) => { b.kok.hidden = true; return b.kok; })));
  kapsayici.append(kok);
  requestAnimationFrame(() => ac(S.bolum));
}
