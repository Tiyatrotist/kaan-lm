// Yönetici paneli → Başvurular: doğrulanmış başvuruları onayla (tek kullanımlık davet kodu e-postayla gider) ya da reddet.
// Kontenjan: etkin hesap + kullanılmamış başvuru daveti; dolunca sunucu onayı reddeder. Toplu onay sırayla tek tek gider.
// Sunucu: products/kapi/basvuru.py. Ad, e-posta ve not başvurandan gelir: yalnızca textContent ile yazılır.
import * as api from '../js/api.js?v=20261207174954';
import { el } from '../js/gorunum.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const secili = new Set(); // seçilen bekleyen başvuru kimlikleri (yeniden çizimde korunur)
let topluSuruyor = false;
const zaman = (sn) => {
  if (!sn) return '';
  const fark = Date.now() / 1000 - sn;
  if (fark < 120) return 'şimdi';
  if (fark < 3600) return `${Math.round(fark / 60)} dk önce`;
  if (fark < 86400) return `${Math.round(fark / 3600)} sa önce`;
  return new Date(sn * 1000).toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' });
};
const DURUM = {
  bekliyor: ['onay bekliyor', 'y-cip'],
  dogrulanmadi: ['e-posta doğrulanmadı', 'y-cip silik'],
  onaylandi: ['onaylandı', 'y-cip izinli'],
  reddedildi: ['reddedildi', 'y-cip y-uyari'],
};

function ileti(metin, hata = false) {
  const p = $('b_ileti_y');
  if (!p) return;
  p.textContent = metin;
  p.className = `y-ileti${hata ? ' hata' : ''}`;
}

async function islem(dugme, fn, basari) {
  dugme.disabled = true;
  try { await fn(); await basvurularYukle({ sessiz: true }); ileti(basari); } catch (h) { ileti(h?.message || 'İşlem yapılamadı.', true); dugme.disabled = false; }
}

function kart(b, i) {
  const [etiket, sinif] = DURUM[b.durum] || [b.durum, 'y-cip silik'];
  const kim = b.ad || b.eposta;
  const eylemler = [];
  if (b.durum === 'bekliyor' || b.durum === 'reddedildi') {
    const dolu = sonVeri && sonVeri.kontenjan.dolu >= sonVeri.kontenjan.sinir;
    const onay = el('button', { type: 'button', class: 'metin-dugme birincil', disabled: dolu || null, title: dolu ? 'Kontenjan dolu: önce kontenjanı artır.' : null }, 'Onayla ve davet gönder');
    onay.addEventListener('click', () => islem(onay, () => api.yonetimBasvuruKarar(b.id, 'onayla'), `${kim}: davet kodu e-postayla gönderildi.`));
    eylemler.push(onay);
  }
  if (b.durum === 'bekliyor') {
    const red = el('button', { type: 'button', class: 'metin-dugme' }, 'Reddet');
    red.addEventListener('click', () => islem(red, () => api.yonetimBasvuruKarar(b.id, 'reddet', false), `${kim}: reddedildi (posta gönderilmedi).`));
    const redBildir = el('button', { type: 'button', class: 'metin-dugme' }, 'Reddet ve bildir');
    redBildir.addEventListener('click', () => islem(redBildir, () => api.yonetimBasvuruKarar(b.id, 'reddet', true), `${kim}: reddedildi, nazik bir posta gönderildi.`));
    eylemler.push(red, redBildir);
  }
  const sil = el('button', { type: 'button', class: 'metin-dugme tehlike' }, 'Sil');
  sil.addEventListener('click', () => {
    if (!sil.hasAttribute('data-onay')) { sil.setAttribute('data-onay', ''); sil.textContent = 'Emin misin?'; setTimeout(() => { sil.removeAttribute('data-onay'); sil.textContent = 'Sil'; }, 3200); return; }
    islem(sil, () => api.yonetimBasvuruSil(b.id), 'Başvuru silindi.');
  });
  eylemler.push(sil);

  const davet = b.durum === 'onaylandi'
    ? el('span', { class: `y-cip ${b.davet_kullanildi ? 'izinli' : 'silik'}` }, b.davet_kullanildi ? 'davetle giriş yaptı' : 'davet henüz kullanılmadı')
    : null;
  let sec = null;
  if (b.durum === 'bekliyor') {
    sec = el('input', { type: 'checkbox', class: 'b-sec', 'aria-label': `${kim} başvurusunu seç` });
    sec.checked = secili.has(b.id);
    sec.addEventListener('change', () => { if (sec.checked) secili.add(b.id); else secili.delete(b.id); topluTazele(); });
  }
  return el('article', { class: 'k-kart b-kart', style: `--sira:${i}` },
    el('header', { class: 'k-ust' },
      sec,
      el('div', { class: 'b-kim' },
        el('h3', {}, b.ad || 'Adsız', el('span', { class: sinif }, etiket), davet),
        el('p', { class: 'b-eposta' }, b.eposta)),
      el('span', { class: 'y-ipucu', title: new Date(b.olusturma * 1000).toLocaleString('tr-TR') }, zaman(b.olusturma))),
    b.neden ? el('p', { class: 'b-neden' }, b.neden) : el('p', { class: 'b-neden silik' }, 'Not yazmamış.'),
    el('div', { class: 'k-eylemler' }, eylemler));
}

function kontenjanBolumu(k, bekleyen) {
  const bos = Math.max(0, k.sinir - k.dolu);
  const oran = Math.min(1, k.dolu / Math.max(1, k.sinir));
  const girdi = el('input', { type: 'number', min: '1', max: '10000', step: '1', value: String(k.sinir), 'aria-label': 'Beta kontenjanı (kişi)' });
  const kaydet = el('button', { type: 'button', class: 'metin-dugme' }, 'Kaydet');
  kaydet.addEventListener('click', () => islem(kaydet, () => api.yonetimBasvuruKontenjan(Math.round(Number(girdi.value))), 'Kontenjan güncellendi.'));
  return el('section', { class: 'b-kontenjan', 'aria-label': 'Beta kontenjanı' },
    el('div', { class: 'b-k-ust' },
      el('strong', {}, `${k.dolu} / ${k.sinir} kişi`),
      el('span', { class: 'y-ipucu' }, `${k.etkin} etkin hesap + ${k.acik_davet} kullanılmamış davet · bugün ${k.bugun_onay} onay`),
      el('span', { class: `y-cip ${bos ? 'izinli' : 'y-uyari'}` }, bos ? `${bos} boş yer` : 'kontenjan dolu')),
    el('div', { class: 'b-cubuk', role: 'img', 'aria-label': `Doluluk yüzde ${Math.round(oran * 100)}` },
      el('i', { style: `--oran:${oran}`, 'data-dolu': bos ? null : '' })),
    el('label', { class: 'k-hak' }, el('span', {}, 'Kontenjan'), girdi, el('span', { class: 'k-birim' }, 'kişi'), kaydet),
    bekleyen > bos && bos >= 0 && bekleyen
      ? el('p', { class: 'y-ipucu' }, `${bekleyen} kişi bekliyor, ${bos} boş yer var: hepsini almak için kontenjanı artır.`)
      : null);
}

let sonVeri = null;

function topluTazele() {
  const cubuk = $('b_toplu');
  if (!cubuk || !sonVeri) return;
  const bekleyenler = sonVeri.basvurular.filter((b) => b.durum === 'bekliyor');
  for (const id of [...secili]) if (!bekleyenler.some((b) => b.id === id)) secili.delete(id);
  const bos = Math.max(0, sonVeri.kontenjan.sinir - sonVeri.kontenjan.dolu);
  const tumu = cubuk.querySelector('.b-tumu');
  tumu.checked = bekleyenler.length > 0 && secili.size === bekleyenler.length;
  tumu.indeterminate = secili.size > 0 && secili.size < bekleyenler.length;
  const onay = cubuk.querySelector('.b-toplu-onay');
  onay.textContent = topluSuruyor ? onay.textContent : `Seçilenleri onayla (${secili.size})`;
  onay.disabled = topluSuruyor || !secili.size;
  cubuk.querySelector('.b-toplu-not').textContent = secili.size > bos ? `Seçilen ${secili.size} kişi, boş yer ${bos}: fazlası kontenjana takılır.` : '';
}

async function topluOnayla(dugme) {
  const sira = sonVeri.basvurular.filter((b) => secili.has(b.id));
  if (!sira.length) return;
  topluSuruyor = true;
  dugme.disabled = true;
  let tamam = 0;
  let hata = null;
  for (const b of sira) {
    dugme.textContent = `Gönderiliyor… ${tamam + 1}/${sira.length}`;
    try { await api.yonetimBasvuruKarar(b.id, 'onayla'); tamam += 1; secili.delete(b.id); } catch (h) { hata = `${b.ad || b.eposta}: ${h?.message || 'gönderilemedi'}`; break; }
  }
  topluSuruyor = false;
  await basvurularYukle({ sessiz: true });
  ileti(hata ? `${tamam} kişiye davet gönderildi; durdu → ${hata}` : `${tamam} kişiye davet kodu e-postayla gönderildi.`, !!hata);
}

function topluCubuk(bekleyenSayisi) {
  if (!bekleyenSayisi) return null;
  const tumu = el('input', { type: 'checkbox', class: 'b-tumu', 'aria-label': 'Bekleyen başvuruların tümünü seç' });
  tumu.addEventListener('change', () => {
    secili.clear();
    if (tumu.checked) sonVeri.basvurular.filter((b) => b.durum === 'bekliyor').forEach((b) => secili.add(b.id));
    document.querySelectorAll('.b-sec').forEach((k) => { k.checked = tumu.checked; });
    topluTazele();
  });
  const onay = el('button', { type: 'button', class: 'metin-dugme birincil b-toplu-onay' }, 'Seçilenleri onayla (0)');
  onay.addEventListener('click', () => topluOnayla(onay));
  return el('div', { class: 'b-toplu', id: 'b_toplu' },
    el('label', { class: 'b-toplu-sec' }, tumu, el('span', {}, `Bekleyenlerin tümü (${bekleyenSayisi})`)),
    onay,
    el('span', { class: 'y-ipucu b-toplu-not', role: 'status' }));
}

export async function basvurularYukle({ sessiz = false } = {}) {
  const kutu = $('bolum_basvurular');
  if (!sessiz) kutu.replaceChildren(el('p', { class: 'y-bos' }, 'Yükleniyor…'));
  let v;
  try { v = await api.yonetimBasvurular(); } catch (h) { kutu.replaceChildren(el('p', { class: 'y-bos' }, h?.message || 'Başvurular alınamadı.')); return; }
  sonVeri = v;
  const s = v.sayilar;
  const ust = el('div', { class: 'k-genel' },
    el('span', { class: 'y-cip' }, `${s.bekliyor} onay bekliyor`),
    el('span', { class: 'y-cip silik' }, `${s.dogrulanmadi} doğrulanmadı`),
    el('span', { class: 'y-cip izinli' }, `${s.onaylandi} onaylandı`),
    el('span', { class: 'y-cip silik' }, `${s.reddedildi} reddedildi`),
    el('span', { class: 'y-ipucu' }, `Bugün gönderilen posta: ${v.posta_bugun}/${v.posta_siniri}`),
    v.posta_hazir ? null : el('span', { class: 'y-cip y-uyari' }, 'e-posta gönderimi kapalı'),
    el('a', { class: 'metin-dugme', href: '/basvuru/', target: '_blank', rel: 'noopener' }, 'Başvuru sayfası'),
    el('p', { class: 'y-ileti', id: 'b_ileti_y', role: 'status' }));
  const eskiIleti = sessiz ? $('b_ileti_y')?.textContent : '';
  let acik = false;
  try { acik = !!(await api.basvuruDurum())?.acik_kayit; } catch { /* bilinmiyor */ }
  kutu.replaceChildren(...[ust,
    acik ? el('p', { class: 'b-acik-not' }, 'Kayıt herkese açık: başvuru formu yeni başvuru almıyor, /basvuru/ adresi "hesap oluştur"a yönlendiriyor. Aşağıdakiler eski başvurular.') : null,
    kontenjanBolumu(v.kontenjan, s.bekliyor),
    topluCubuk(s.bekliyor),
    v.basvurular.length
      ? el('div', { class: 'k-liste b-liste' }, v.basvurular.map(kart))
      : el('p', { class: 'y-bos' }, 'Henüz başvuru yok. Başvuru sayfası: /basvuru/'),
    el('p', { class: 'y-formul' }, 'Doğrulanmayan başvurular 48 saatte, karar verilenler 30 gün sonra kendiliğinden silinir. Onaylanan kişiye tek kullanımlık davet kodu e-postayla gider.')].filter(Boolean));
  if (eskiIleti) $('b_ileti_y').textContent = eskiIleti;
  topluTazele();
}
