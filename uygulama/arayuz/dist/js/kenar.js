// Kenar çubuğu: sohbet listesi (gruplu, aranabilir), yeniden adlandırma, silme onayı, etkin işaretçi, yer değiştirme animasyonu.
import * as depo from './depo.js?v=20261207174954';
import { el, simge, azHareket } from './gorunum.js?v=20261207174954';
import { menuAc } from './menu.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const kap = $('sohbet_listesi');
const isaretci = $('etkin_isaretci');
const bosMetin = $('liste_bos');
const ara = $('sohbet_ara');
const aramaKap = $('arama_kap');

let aranan = '';
let duzenlenen = null; // yeniden adlandırılan sohbet kimliği
let aramaZorla = false; // Ctrl+K ile arama kutusu açıldı
let ilkCizim = true;
let gorulen = new Set();
let geri = { sec: () => {}, sil: () => {} };

function grupAdi(zaman) {
  const bugun = new Date();
  bugun.setHours(0, 0, 0, 0);
  const gun = 86400000;
  const fark = bugun.getTime() - zaman;
  if (zaman >= bugun.getTime()) return 'Bugün';
  if (fark <= gun) return 'Dün';
  if (fark <= 7 * gun) return 'Son 7 gün';
  return 'Daha eski';
}

function grupla(sohbetler) {
  const harita = new Map();
  const sabitler = sohbetler.filter((s) => s.sabit);
  if (sabitler.length) harita.set('Sabitlenenler', sabitler);
  for (const s of sohbetler.filter((x) => !x.sabit)) {
    const ad = grupAdi(s.guncelleme);
    if (!harita.has(ad)) harita.set(ad, []);
    harita.get(ad).push(s);
  }
  return harita;
}

function ogeOlustur(s, sira, yeniMi) {
  const etkin = depo.aktif()?.id === s.id;
  const li = el('li', { class: 'sohbet-ogesi', veri: { id: s.id } });
  if (etkin) li.setAttribute('data-etkin', '');
  if (yeniMi) { li.classList.add('gir'); li.style.setProperty('--sira', Math.min(sira, 10)); }

  if (duzenlenen === s.id) {
    const girdi = el('input', { type: 'text', class: 'yeniden-ad', value: s.baslik, maxlength: '60', 'aria-label': 'Sohbet adı' });
    const bitir = (kaydet) => {
      if (duzenlenen !== s.id) return;
      duzenlenen = null;
      if (kaydet) depo.yenidenAdlandir(s.id, girdi.value); else listeCiz();
    };
    girdi.addEventListener('keydown', (o) => {
      if (o.key === 'Enter') { o.preventDefault(); bitir(true); }
      if (o.key === 'Escape') { o.preventDefault(); o.stopPropagation(); bitir(false); }
    });
    girdi.addEventListener('blur', () => bitir(true));
    li.append(girdi);
    queueMicrotask(() => { girdi.focus(); girdi.select(); });
    return li;
  }

  li.append(
    el('button', { type: 'button', class: 'sohbet-ac', title: s.baslik, 'aria-current': etkin ? 'true' : null, onclick: () => geri.sec(s.id) },
      s.sabit ? simge('igne') : null, el('span', { class: 'sohbet-baslik' }, s.baslik)),
    el('button', {
      type: 'button', class: 'simge-dugme sohbet-daha', 'aria-label': `Sohbet seçenekleri: ${s.baslik}`, title: 'Seçenekler', 'aria-haspopup': 'menu', 'aria-expanded': 'false',
      onclick: (o) => sohbetMenusu(s, o.currentTarget, li),
    }, simge('daha')),
  );
  return li;
}

/** Listedeki tek ⋯ menüsü: sabitle, yeniden adlandır, sil (ikinci seçimde uygulanır). */
function sohbetMenusu(s, tetik, li) {
  menuAc({
    tetik, hizala: 'sag', ad: `Sohbet seçenekleri: ${s.baslik}`,
    ogeler: [
      { ad: s.sabit ? 'Sabitlemeyi kaldır' : 'Sabitle', simge: 'igne', eylem: () => depo.sabitle(s.id) },
      { ad: 'Yeniden adlandır', simge: 'kalem', odak: false, eylem: () => { duzenlenen = s.id; listeCiz(); } },
      { ayrac: true },
      { ad: 'Sil', simge: 'sil', tehlike: true, odak: false, onay: 'Silmek için tekrar seç', eylem: () => silmeyiOnayla(s.id, li) },
    ],
  });
}

function silmeyiOnayla(id, li) {
  if (azHareket() || !li.isConnected) { geri.sil(id); return; }
  li.classList.add('cik');
  setTimeout(() => geri.sil(id), 380);
}

export function listeCiz() {
  // Yer değiştirme animasyonu için eski konumları kaydet
  const eskiKonum = new Map();
  kap.querySelectorAll('.sohbet-ogesi').forEach((li) => eskiKonum.set(li.dataset.id, li.getBoundingClientRect().top));

  const sorgu = aranan.toLocaleLowerCase('tr-TR');
  const sonuc = depo.liste().filter((s) => !sorgu || s.baslik.toLocaleLowerCase('tr-TR').includes(sorgu));
  [...kap.children].forEach((c) => { if (c !== isaretci) c.remove(); });

  let sira = 0;
  let grupSirasi = 0;
  const yeniGorulen = new Set();
  for (const [ad, oge] of grupla(sonuc)) {
    const etiketId = `grup-${grupSirasi++}`;
    kap.append(el('p', { class: 'grup-etiket', id: etiketId }, ad));
    const ul = el('ul', { 'aria-labelledby': etiketId });
    for (const s of oge) {
      yeniGorulen.add(s.id);
      ul.append(ogeOlustur(s, sira++, ilkCizim || !gorulen.has(s.id)));
    }
    kap.append(ul);
  }
  gorulen = yeniGorulen;
  ilkCizim = false;
  aramaKap.hidden = !(depo.liste().length >= 6 || aranan || aramaZorla);
  bosMetin.hidden = sonuc.length > 0;
  bosMetin.textContent = sorgu ? 'Eşleşen sohbet yok.' : 'Henüz sohbet yok.';

  // Sıralama değişen öğeler yumuşakça yer değiştirir
  if (!azHareket()) {
    kap.querySelectorAll('.sohbet-ogesi:not(.gir)').forEach((li) => {
      const eski = eskiKonum.get(li.dataset.id);
      if (eski == null) return;
      const fark = eski - li.getBoundingClientRect().top;
      if (Math.abs(fark) > 1) li.animate([{ transform: `translateY(${fark}px)` }, { transform: 'none' }], { duration: 450, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)' });
    });
  }
  isaretciGuncelle();
}

export function isaretciGuncelle() {
  const li = kap.querySelector('.sohbet-ogesi[data-etkin]');
  if (!li) { isaretci.removeAttribute('data-gorunur'); return; }
  const h = Math.max(12, li.offsetHeight - 16);
  isaretci.style.height = `${h}px`;
  isaretci.style.transform = `translateY(${li.offsetTop + 8}px)`;
  isaretci.setAttribute('data-gorunur', '');
}

/** Ctrl+K: arama kutusunu (gizliyse) gösterir ve döndürür. */
export function aramaGoster() {
  aramaZorla = true;
  listeCiz();
  return ara;
}

export function kenarBaslat({ sec, sil, yeni }) {
  geri = { sec, sil };
  $('yeni_sohbet').addEventListener('click', yeni);
  ara.addEventListener('input', () => { aranan = ara.value.trim(); listeCiz(); });
  ara.addEventListener('keydown', (o) => { if (o.key === 'Escape' && ara.value) { o.stopPropagation(); ara.value = ''; aranan = ''; listeCiz(); } });
  window.addEventListener('resize', isaretciGuncelle);
  // Yazı tipleri yüklenince satır yükseklikleri değişebilir
  document.fonts?.ready.then(isaretciGuncelle);
  listeCiz();
}
