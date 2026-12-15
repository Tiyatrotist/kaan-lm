// Yönetici paneli: rızayla paylaşılan soru-cevap çiftlerini puanlama, ideal cevap yazma ve sürüm bazlı doğruluk özeti.
// Veri yalnızca kapıdan gelir (products/kapi/geri_bildirim.py); kullanıcı ve model metni yalnızca düz metin basılır.
import { kullanicilarYukle } from './kullanicilar.js?v=20261207174954';
import { basvurularYukle } from './basvurular.js?v=20261207174954';
import { geriyleKapat } from '../js/geri.js?v=20261207174954';
import * as api from '../js/api.js?v=20261207174954';
import { el, simge, kaanYazisi, azHareket } from '../js/gorunum.js?v=20261207174954';

const $ = (id) => document.getElementById(id);

const DOGRULUK = [
  { deger: 0, ad: 'Yanlış', sinif: 'yanlis' },
  { deger: 1, ad: 'Kısmen', sinif: 'kismen' },
  { deger: 2, ad: 'Doğru', sinif: 'dogru' },
  { deger: 9, ad: 'Değerlendirilemez', sinif: 'belirsiz' },
];
const ETIKET_ADLARI = {
  uydurma: 'Uydurma', alakasiz: 'Alakasız', tekrar: 'Tekrar', anlamsiz: 'Anlamsız', kimlik_hatasi: 'Kimlik hatası',
  dilbilgisi: 'Dil bilgisi', guvensiz: 'Güvensiz', cok_uzun: 'Çok uzun', kaynak_yok_ama_cevapladi: 'Kaynak yokken cevapladı',
};
const TUR_ADLARI = { model: 'Model', kaynak_cumlesi: 'Kaynak cümlesi', kural: 'Kural', sozluk: 'Sözlük', metin: 'Metin', '-': 'Kaynaksız' };
const turAdi = (t) => TUR_ADLARI[t || '-'] || t;
const DURUM_ADLARI = { yeni: 'Bekliyor', degerlendirildi: 'Değerlendirildi', atlandi: 'Atlandı' };

const durum = { kayitlar: [], secili: null, toplam: 0, etiketler: Object.keys(ETIKET_ADLARI), yukleniyor: false };

const tarih = (iso) => {
  try { return new Date(iso).toLocaleString('tr-TR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch { return iso; }
};
const yuzde = (x) => (x == null ? '—' : `%${Math.round(x * 100).toLocaleString('tr-TR')}`);

/** Kaydı yazan kullanıcı: Kullanıcılar sekmesindeki kimlikle aynı (tıklayınca kopyalanır). Hesap silindiyse yalnızca özet. */
function kisiEtiketi(k) {
  if (!k.kullanici_id) return el('span', { class: 'y-kisi', title: 'Hesabı silinmiş kullanıcı (yalnızca özet)' }, `silinmiş hesap · ${k.kullanici_ozeti}`);
  const c = el('button', { type: 'button', class: 'y-kisi y-kisi-dugme', title: 'Kimliği kopyala' }, `${k.kullanici_ad || 'Adsız'} · ${k.kullanici_id}`);
  c.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(k.kullanici_id); const e = c.textContent; c.textContent = 'kopyalandı'; setTimeout(() => { c.textContent = e; }, 1200); } catch { /* pano izni yoksa sessiz */ }
  });
  return c;
}

function durumYaz(metin) {
  const d = $('y_durum');
  d.hidden = !metin;
  d.textContent = metin || '';
}

// ---------------------------------------------------------------- Giriş denetimi

async function erisimDenetle() {
  try {
    const ben = await api.ben();
    if (ben.kullanici?.rol !== 'yonetici') {
      durumYaz('');
      $('y_durum').hidden = false;
      $('y_durum').replaceChildren('Bu sayfa yalnızca yöneticiler içindir. ', el('a', { href: '/' }, 'Sohbete dön'));
      return false;
    }
    return true;
  } catch (h) {
    $('y_durum').replaceChildren(h?.kod === 'giris_gerekli' ? 'Önce davet koduyla giriş yapmalısın. ' : (h?.message || 'Bağlantı kurulamadı. '),
      el('a', { href: '/' }, 'Kaan’a git'));
    return false;
  }
}

// ---------------------------------------------------------------- Liste

function suzgec() {
  const d = document.querySelector('input[name="durum"]:checked')?.value || 'yeni';
  return { durum: d, surum: $('suz_surum').value, tur: $('suz_tur').value };
}

function secenekleriDoldur(sec) {
  for (const [id, liste, adla] of [['suz_surum', sec.surumler, (x) => x], ['suz_tur', sec.turler, turAdi]]) {
    const s = $(id);
    const onceki = s.value;
    s.replaceChildren(el('option', { value: '' }, 'Hepsi'), ...liste.map((x) => el('option', { value: x }, adla(x))));
    if (liste.includes(onceki)) s.value = onceki;
  }
  durum.etiketler = sec.etiketler?.length ? sec.etiketler : durum.etiketler;
}

async function listeYukle({ ekle = false } = {}) {
  if (durum.yukleniyor) return;
  durum.yukleniyor = true;
  const s = suzgec();
  const sorgu = { durum: s.durum, sinir: 30 };
  if (s.surum) sorgu.surum = s.surum;
  if (s.tur) sorgu.tur = s.tur;
  if (ekle && durum.kayitlar.length) sorgu.once = durum.kayitlar.at(-1).id;
  try {
    const y = await api.yonetimListe(sorgu);
    secenekleriDoldur(y.secenekler);
    durum.kayitlar = ekle ? [...durum.kayitlar, ...y.kayitlar] : y.kayitlar;
    durum.toplam = y.toplam;
    listeCiz();
    if (!ekle) sec(durum.kayitlar[0]?.id ?? null, { odak: false });
  } catch (h) {
    $('y_liste').replaceChildren(el('li', { class: 'y-bos' }, h?.message || 'Liste alınamadı.'));
  } finally {
    durum.yukleniyor = false;
  }
}

function listeOgesi(k) {
  const puan = k.kullanici_puani === 1 ? simge('begen') : k.kullanici_puani === -1 ? simge('begenme') : null;
  const soru = el('span', { class: 'y-oge-soru' });
  soru.textContent = k.soru;
  const d = el('button', {
    type: 'button', class: 'y-oge', 'aria-current': durum.secili === k.id ? 'true' : null, veri: { id: String(k.id) },
    onclick: () => sec(k.id),
  },
  soru,
  el('span', { class: 'y-oge-alt' },
    el('span', { class: 'y-cip' }, k.model_surum || '?'),
    el('span', { class: 'y-cip silik' }, turAdi(k.tur)),
    puan ? el('span', { class: `y-puan ${k.kullanici_puani > 0 ? 'iyi' : 'kotu'}`, title: k.kullanici_puani > 0 ? 'Kullanıcı beğendi' : 'Kullanıcı beğenmedi' }, puan) : null,
    k.otomatik?.dongu ? el('span', { class: 'y-cip y-uyari', title: 'Çekirdeğin ölçüsüne göre cevap döngüye girmiş' }, 'döngü') : null,
    k.senaryo_kategori ? el('span', { class: 'y-cip silik', title: 'Kaan-Konuşma-Test senaryo adayı' }, 'senaryo') : null,
    k.durum !== 'yeni' ? el('span', { class: `y-nokta ${k.durum === 'degerlendirildi' ? (DOGRULUK.find((x) => x.deger === k.dogruluk)?.sinif || '') : 'atlandi'}`, title: DURUM_ADLARI[k.durum] }) : null,
    el('span', { class: 'y-oge-zaman' }, tarih(k.zaman))));
  return el('li', {}, d);
}

function listeCiz() {
  const ul = $('y_liste');
  if (!durum.kayitlar.length) {
    const s = suzgec();
    ul.replaceChildren(el('li', { class: 'y-bos' }, s.durum === 'yeni' ? 'Bekleyen kayıt yok. Hepsi değerlendirilmiş.' : 'Bu süzgeçte kayıt yok.'));
  } else {
    ul.replaceChildren(...durum.kayitlar.map(listeOgesi));
  }
  $('y_sayi').textContent = `${durum.toplam.toLocaleString('tr-TR')} kayıt`;
  $('y_daha').hidden = durum.kayitlar.length >= durum.toplam;
}

// ---------------------------------------------------------------- Ayrıntı ve puanlama formu

function sec(id, { odak = true } = {}) {
  durum.secili = id;
  document.querySelectorAll('.y-oge').forEach((d) => {
    if (d.dataset.id === String(id)) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current');
  });
  const k = durum.kayitlar.find((x) => x.id === id);
  ayrintiCiz(k || null);
  // Telefonda ayrıntı listenin altında kaybolmasın: sağdan kayan tam ekran sayfa, "‹ Liste" / Android geri tuşu ile döner
  if (k && matchMedia('(max-width: 899px)').matches) {
    $('y_ayrinti').prepend(el('button', { type: 'button', class: 'metin-dugme y-ayrinti-geri', onclick: ayrintiKapat }, simge('geri'), 'Liste'));
    if (odak && !document.body.hasAttribute('data-ayrinti')) {
      document.body.setAttribute('data-ayrinti', '');
      ayrintiGeri = geriyleKapat(() => { ayrintiGeri = null; ayrintiKapat(); });
      $('y_ayrinti').scrollTop = 0;
    }
  }
}
let ayrintiGeri = null;
function ayrintiKapat() {
  ayrintiGeri?.bitir();
  ayrintiGeri = null;
  document.body.removeAttribute('data-ayrinti');
  document.querySelector(`.y-oge[data-id="${durum.secili}"]`)?.focus({ preventScroll: false });
}

function metinBlok(sinif, metin) {
  const p = el('div', { class: sinif });
  p.textContent = metin;
  return p;
}

function radyoGrubu(ad, secenekler, secili, etiket) {
  return el('div', { class: `y-radyo ${ad}`, role: 'radiogroup', 'aria-label': etiket },
    secenekler.map((o) => el('label', { class: o.sinif || '' },
      el('input', { type: 'radio', name: ad, value: String(o.deger), checked: secili === o.deger }),
      el('span', {}, o.ad))));
}

const KATEGORI_ADLARI = {
  selamlasma: 'Selamlaşma', duygu: 'Duygu', gunluk: 'Günlük', espri: 'Espri', vedalasma: 'Vedalaşma', anlamsiz: 'Anlamsız',
  tekrar_eden: 'Tekrar eden', kimlik: 'Kimlik', cok_tur: 'Çok tur', bilmeme: 'Bilmeme',
};

/** Kaan-Konuşma-Test'e senaryo adayı: gerçek konuşma test kümesine önerilir (yalnızca ölçüm; eğitime girmez). */
function senaryoAlani(k) {
  const sec = el('select', { id: 'f_senaryo' },
    el('option', { value: '' }, 'Aday değil'),
    ...Object.entries(KATEGORI_ADLARI).map(([v, a]) => el('option', { value: v }, a)));
  sec.value = k.senaryo_kategori || '';
  const not = el('input', { id: 'f_senaryo_not', type: 'text', maxlength: '300', placeholder: 'Beklenen: iyi bir cevap nasıl olmalı? (bir cümle)' });
  not.value = k.senaryo_notu || '';
  const tazele = () => { not.hidden = !sec.value; };
  sec.addEventListener('change', tazele);
  tazele();
  return el('div', { class: 'y-alan y-senaryo' },
    el('label', { for: 'f_senaryo' }, 'Konuşma testine senaryo adayı', el('small', {}, ' gerçek konuşma test kümesine önerilir; eğitime girmez')),
    el('div', { class: 'y-senaryo-satir' }, el('span', { class: 'y-secim' }, sec), not));
}

function ayrintiCiz(k) {
  const kutu = $('y_ayrinti');
  if (!k) { kutu.replaceChildren(el('p', { class: 'y-bos' }, 'Soldan bir kayıt seç.')); return; }
  const ayar = k.ayar || {};
  const kunye = el('div', { class: 'y-kunye' },
    el('span', {}, `#${k.id}`), el('span', {}, tarih(k.zaman)),
    el('span', { class: 'y-cip' }, k.model_surum || 'sürüm ?'),
    el('span', { class: 'y-cip silik' }, turAdi(k.tur)),
    ayar.kaynakli ? el('span', { class: 'y-cip silik' }, 'kaynaklı') : null,
    typeof ayar.sicaklik === 'number' ? el('span', { class: 'y-cip silik' }, `sıcaklık ${ayar.sicaklik.toLocaleString('tr-TR')}`) : null,
    el('span', { class: `y-cip ${k.egitim_izni ? 'izinli' : 'silik'}` }, k.egitim_izni ? 'eğitime açık' : 'yalnız ölçüm'),
    k.kullanici_puani ? el('span', { class: `y-puan ${k.kullanici_puani > 0 ? 'iyi' : 'kotu'}` }, simge(k.kullanici_puani > 0 ? 'begen' : 'begenme'), k.kullanici_puani > 0 ? 'beğendi' : 'beğenmedi') : null,
    kisiEtiketi(k));
  const oto = k.otomatik || {};
  const otomatik = oto.tekrar_3gram != null ? el('p', { class: 'y-otomatik', title: 'Çekirdeğin Kaan-Konuşma-Test ölçüleriyle otomatik hesaplandı' },
    el('span', { class: `y-cip ${oto.dongu ? 'y-uyari' : 'silik'}` }, oto.dongu ? 'döngü var' : 'döngü yok'),
    el('span', { class: `y-cip ${oto.tekrar_3gram >= 0.2 ? 'y-uyari' : 'silik'}` }, `3'lü tekrar %${Math.round(oto.tekrar_3gram * 100)}`),
    el('span', { class: 'y-otomatik-not' }, 'otomatik ölçü (Kaan-Konuşma-Test ile aynı)')) : null;

  // Bağlam: sorudan önceki mesajlar (son mesaj soru olduğundan çıkarılır)
  const onceki = (k.baglam || []).slice(0, -1);
  const baglam = onceki.length ? el('details', { class: 'y-baglam' },
    el('summary', {}, `Önceki mesajlar (${onceki.length})`),
    ...onceki.map((m) => metinBlok(`y-mesaj ${m.rol === 'kullanici' ? 'kullanici' : 'asistan'}`, m.icerik))) : null;

  const kaynaklar = (k.kaynaklar || []).length ? el('p', { class: 'y-kaynaklar' }, simge('kitap'),
    ...k.kaynaklar.map((x) => el('span', { class: 'y-cip silik' }, `${x.baslik}${x.kaynak ? ` · ${x.kaynak}` : ''}`))) : null;

  // Form
  const ideal = el('textarea', { id: 'f_ideal', rows: '4', maxlength: '4000', placeholder: 'Kaan burada ne demeliydi? Doğru, doğal, kısa bir cevap yaz.' });
  ideal.value = k.ideal_cevap || '';
  const notu = el('input', { id: 'f_not', type: 'text', maxlength: '1000', placeholder: 'İsteğe bağlı kısa not' });
  notu.value = k.not || '';
  const boyutla = () => { ideal.style.height = 'auto'; ideal.style.height = `${Math.min(ideal.scrollHeight + 2, 420)}px`; };
  ideal.addEventListener('input', boyutla);
  const etiketler = el('div', { class: 'y-etiketler', role: 'group', 'aria-label': 'Hata etiketleri' },
    durum.etiketler.map((e) => el('button', {
      type: 'button', class: 'y-etiket', 'aria-pressed': String((k.hata_etiketleri || []).includes(e)), veri: { etiket: e },
      onclick: (o) => { const d = o.currentTarget; d.setAttribute('aria-pressed', String(d.getAttribute('aria-pressed') !== 'true')); },
    }, ETIKET_ADLARI[e] || e)));
  const ileti = el('p', { class: 'y-ileti', role: 'status' });

  const kopyala = el('button', { type: 'button', class: 'metin-dugme kucuk-metin', onclick: () => { ideal.value = k.cevap; boyutla(); ideal.focus(); } },
    simge('kopyala'), el('span', {}, 'Kaan’ın cevabından başla'));

  const form = el('form', { class: 'y-form', onsubmit: (o) => { o.preventDefault(); kaydet(k, 'degerlendirildi'); } },
    el('fieldset', {}, el('legend', {}, 'Doğruluk'), radyoGrubu('dogruluk', DOGRULUK, k.dogruluk, 'Doğruluk')),
    el('fieldset', {}, el('legend', {}, 'Doğallık', el('small', {}, ' 1 = çok yapay, 5 = insan gibi')),
      radyoGrubu('dogallik', [1, 2, 3, 4, 5].map((n) => ({ deger: n, ad: String(n) })), k.dogallik, 'Doğallık')),
    el('fieldset', {}, el('legend', {}, 'Hata etiketleri'), etiketler),
    el('div', { class: 'y-alan' },
      el('div', { class: 'y-alan-ust' }, el('label', { for: 'f_ideal' }, 'İdeal cevap', el('small', {}, ' en değerli alan')), kopyala),
      ideal),
    el('div', { class: 'y-alan' }, el('label', { for: 'f_not' }, 'Not'), notu),
    senaryoAlani(k),
    el('div', { class: 'y-eylemler' },
      el('button', { type: 'submit', class: 'metin-dugme birincil' }, simge('tik'), el('span', {}, 'Kaydet ve sonraki')),
      el('button', { type: 'button', class: 'metin-dugme', onclick: () => kaydet(k, 'atlandi') }, 'Atla'),
      k.durum !== 'yeni' ? el('button', { type: 'button', class: 'metin-dugme', onclick: () => kaydet(k, 'yeni') }, simge('yenile'), el('span', {}, 'Bekleyene al')) : null,
      el('span', { class: 'y-ipucu' }, 'Ctrl + Enter: kaydet')),
    ileti);
  form.addEventListener('keydown', (o) => { if (o.key === 'Enter' && (o.ctrlKey || o.metaKey)) { o.preventDefault(); form.requestSubmit(); } });

  kutu.replaceChildren(...[
    kunye,
    baglam,
    el('p', { class: 'y-etiket-baslik' }, 'Soru'),
    metinBlok('y-soru', k.soru),
    el('p', { class: 'y-etiket-baslik' }, 'Kaan’ın cevabı'),
    metinBlok(`y-cevap${k.tur === 'metin' ? ' korunur' : ''}`, k.cevap),
    otomatik,
    kaynaklar,
    k.degerlendiren ? el('p', { class: 'y-kim' }, `${DURUM_ADLARI[k.durum]} · ${k.degerlendiren} · ${tarih(k.degerlendirme_zamani)}`) : null,
    form].filter(Boolean)); // replaceChildren null'u "null" yazısı olarak basar
  kutu.classList.remove('gir'); void kutu.offsetWidth; kutu.classList.add('gir');
  requestAnimationFrame(boyutla);
}

async function kaydet(k, yeniDurum) {
  const form = $('y_ayrinti').querySelector('form');
  const ileti = form.querySelector('.y-ileti');
  const secim = (ad) => { const v = form.querySelector(`input[name="${ad}"]:checked`)?.value; return v == null ? null : Number(v); };
  const govde = {
    durum: yeniDurum,
    dogruluk: secim('dogruluk'),
    dogallik: secim('dogallik'),
    hata_etiketleri: [...form.querySelectorAll('.y-etiket[aria-pressed="true"]')].map((d) => d.dataset.etiket),
    ideal_cevap: form.querySelector('#f_ideal').value.trim() || null,
    not: form.querySelector('#f_not').value.trim() || null,
    senaryo_kategori: form.querySelector('#f_senaryo').value || null,
    senaryo_notu: form.querySelector('#f_senaryo_not').value.trim() || null,
  };
  if (yeniDurum === 'degerlendirildi' && govde.dogruluk == null) {
    ileti.textContent = 'Önce doğruluğu seç.';
    ileti.className = 'y-ileti hata';
    form.querySelector('input[name="dogruluk"]')?.focus();
    return;
  }
  form.querySelectorAll('button').forEach((d) => { d.disabled = true; });
  try {
    const { kayit } = await api.yonetimDegerlendir(k.id, govde);
    const s = suzgec();
    const i = durum.kayitlar.findIndex((x) => x.id === k.id);
    const kalir = s.durum === 'hepsi' || s.durum === kayit.durum;
    if (kalir) {
      durum.kayitlar[i] = kayit;
      listeCiz();
      const sonraki = durum.kayitlar[i + 1];
      sec(sonraki ? sonraki.id : kayit.id);
    } else {
      // listeden çıkar (kısa bir kayma ile), sıradakini seç
      const oge = document.querySelector(`.y-oge[data-id="${k.id}"]`)?.parentElement;
      durum.kayitlar.splice(i, 1);
      durum.toplam = Math.max(0, durum.toplam - 1);
      const sonraki = durum.kayitlar[i] || durum.kayitlar[i - 1];
      const bitir = () => { listeCiz(); sec(sonraki ? sonraki.id : null); if (!durum.kayitlar.length && durum.toplam) listeYukle(); };
      if (oge && !azHareket()) { oge.classList.add('cik'); setTimeout(bitir, 260); } else bitir();
    }
  } catch (h) {
    ileti.textContent = h?.message || 'Kaydedilemedi.';
    ileti.className = 'y-ileti hata';
    form.querySelectorAll('button').forEach((d) => { d.disabled = false; });
  }
}

// ---------------------------------------------------------------- Özet

function cubuk(s) {
  const toplam = s.dogru + s.kismen + s.yanlis + s.degerlendirilemez;
  if (!toplam) return el('div', { class: 'y-cubuk y-cubuk-bos', 'aria-hidden': 'true' }); // 'bos' sınıfı uygulamadaki boş ekranla çakışır
  const parca = (n, sinif) => (n ? el('i', { class: sinif, style: `flex-grow:${n}` }) : null);
  return el('div', { class: 'y-cubuk', role: 'img', 'aria-label': `${s.dogru} doğru, ${s.kismen} kısmen, ${s.yanlis} yanlış, ${s.degerlendirilemez} değerlendirilemez` },
    parca(s.dogru, 'dogru'), parca(s.kismen, 'kismen'), parca(s.yanlis, 'yanlis'), parca(s.degerlendirilemez, 'belirsiz'));
}

// Çekirdeğin Kaan-Konuşma-Test ölçüleri (source/degerlendirme/konusma.py): ad, açıklama, hangi yön iyi
const OLCULER = [
  { ad: 'dongu_orani', baslik: 'Döngü', yon: 'az', yuzde: true, ipucu: 'Döngüye giren cevap oranı' },
  { ad: 'tekrar_3gram', baslik: '3’lü tekrar', yon: 'az', yuzde: true, ipucu: 'Cevap içinde tekrarlanan 3 sözcüklük öbekler' },
  { ad: 'distinct_2', baslik: 'Çeşitlilik', yon: 'cok', yuzde: true, ipucu: 'Benzersiz ikili öbek oranı (distinct-2)' },
  { ad: 'tekrar_eden_ayni_cevap', baslik: 'Aynı cevap', yon: 'az', yuzde: true, ipucu: 'Aynı mesaja birebir aynı cevap oranı' },
  { ad: 'ort_token', baslik: 'Ort. uzunluk', yon: null, yuzde: false, ipucu: 'Cevap başına ortalama sözcük' },
];
const olcuYaz = (o, v) => (v == null ? '—' : o.yuzde ? `%${(v * 100).toLocaleString('tr-TR', { maximumFractionDigits: 1 })}` : v.toLocaleString('tr-TR', { maximumFractionDigits: 1 }));

/** Bir sürüm için: test koşuları + gerçek kullanım aynı ölçülerle yan yana. */
function olcuTablosu(testler, gercek) {
  const sutunlar = [
    ...testler.map((t) => ({ ad: t.etiket, alt: `Konuşma-Test${t.kosu_sayisi > 1 ? ` · ${t.kosu_sayisi} koşu ort.` : ''}`, ozet: t.ozet })),
    ...(gercek?.ozet ? [{ ad: 'Gerçek kullanım', alt: `${gercek.cevap_sayisi} paylaşılan cevap`, ozet: gercek.ozet, gercek: true }] : []),
  ];
  if (!sutunlar.length) return el('p', { class: 'y-bos kucuk' }, 'Bu sürüm için konuşma ölçümü yok.');
  return el('div', { class: 'y-tablo-kap' }, el('table', { class: 'y-tablo y-olcu' },
    el('caption', { class: 'sr-only' }, 'Konuşma ölçüleri'),
    el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Ölçü'), ...sutunlar.map((c) => el('th', { scope: 'col', class: c.gercek ? 'gercek' : '' }, c.ad, el('small', {}, c.alt))))),
    el('tbody', {}, OLCULER.map((o) => el('tr', {},
      el('th', { scope: 'row', title: o.ipucu }, o.baslik, o.yon ? el('small', {}, o.yon === 'az' ? ' ↓ iyi' : ' ↑ iyi') : null),
      ...sutunlar.map((c) => el('td', { class: c.gercek ? 'gercek' : '' }, olcuYaz(o, c.ozet[o.ad]))))))));
}

async function ozetYukle() {
  const kutu = $('bolum_ozet');
  kutu.replaceChildren(el('p', { class: 'y-bos' }, 'Yükleniyor…'));
  let y, olc;
  try { [y, olc] = await Promise.all([api.yonetimOzet(), api.yonetimOlcumler().catch(() => null)]); } catch (h) { kutu.replaceChildren(el('p', { class: 'y-bos' }, h?.message || 'Özet alınamadı.')); return; }
  const testler = (olc?.test || []).filter((t) => t.birlesik);
  const tekKosular = (olc?.test || []).filter((t) => !t.birlesik);
  const gercekler = Object.fromEntries((olc?.gercek || []).map((g) => [g.surum, g]));
  const puanlar = Object.fromEntries(y.surumler.map((s) => [s.surum, s]));
  // sürüm sırası: yeni → eski (v0.3.2 > v0.3)
  const surumler = [...new Set([...Object.keys(puanlar), ...testler.map((t) => t.surum)])]
    .sort((a, b) => b.localeCompare(a, 'tr', { numeric: true }));
  if (!surumler.length) { kutu.replaceChildren(el('p', { class: 'y-bos' }, 'Henüz ölçüm ya da paylaşılan cevap yok.')); return; }

  const kartlar = surumler.map((surum, i) => {
    const s = puanlar[surum];
    return el('article', { class: 'y-surum', style: `--sira:${i}` },
      el('header', {},
        el('h2', {}, surum === '?' ? 'Sürümü bilinmeyen' : surum),
        s ? el('p', { class: 'y-oran' }, el('strong', {}, yuzde(s.oran)), el('span', {}, 'doğruluk')) : el('p', { class: 'y-oran' }, el('span', {}, 'kullanıcı puanı yok'))),
      s ? el('div', { class: 'y-alt-bolum' },
        el('h3', {}, 'Kullanıcı cevapları (yönetici puanı)'),
        cubuk(s),
        el('dl', { class: 'y-sayilar' },
          ...[['Değerlendirilen', `${s.degerlendirilen} / ${s.toplam}`], ['Bekleyen', s.bekleyen], ['Doğallık', s.dogallik_ort == null ? '—' : s.dogallik_ort.toLocaleString('tr-TR')],
            ['Kullanıcı', `👍 ${s.begeni} · 👎 ${s.begenmeme}`], ['İdeal cevap', s.ideal], ['Eğitime açık', s.egitim_izinli]]
            .map(([a, b]) => el('div', {}, el('dt', {}, a), el('dd', {}, String(b))))),
        s.turler.length > 1 || s.turler[0]?.tur !== '-' ? el('div', { class: 'y-tablo-kap' },
          el('table', { class: 'y-tablo' },
            el('caption', { class: 'sr-only' }, `${surum} tür bazında`),
            el('thead', {}, el('tr', {}, ['Tür', 'Kayıt', 'Doğru', 'Kısmen', 'Yanlış', 'Oran', 'Doğal.'].map((b) => el('th', { scope: 'col' }, b)))),
            el('tbody', {}, s.turler.map((t) => el('tr', {},
              el('th', { scope: 'row' }, turAdi(t.tur)), el('td', {}, String(t.toplam)), el('td', {}, String(t.dogru)),
              el('td', {}, String(t.kismen)), el('td', {}, String(t.yanlis)), el('td', {}, yuzde(t.oran)),
              el('td', {}, t.dogallik_ort == null ? '—' : t.dogallik_ort.toLocaleString('tr-TR'))))))) : null) : null,
      el('div', { class: 'y-alt-bolum' },
        el('h3', {}, 'Konuşma ölçüleri', el('small', {}, ' çekirdeğin Kaan-Konuşma-Test ölçüleri; gerçek kullanım aynı yöntemle')),
        olcuTablosu(testler.filter((t) => t.surum === surum), gercekler[surum])));
  });

  const enCok = Math.max(1, ...Object.values(y.etiketler));
  const etiketler = el('article', { class: 'y-surum y-etiket-ozet', style: `--sira:${kartlar.length}` },
    el('header', {}, el('h2', {}, 'Hata etiketleri')),
    el('ul', {}, Object.entries(y.etiketler).sort((a, b) => b[1] - a[1]).map(([e, n]) => el('li', {},
      el('span', {}, ETIKET_ADLARI[e] || e), el('span', { class: 'y-yatay' }, el('i', { style: `width:${(n / enCok) * 100}%` })), el('b', {}, String(n))))),
    el('a', { class: 'metin-dugme y-indir', href: '/v1/yonetim/senaryo-adaylari.csv', download: 'kaan-senaryo-adaylari.csv' },
      simge('indir'), el('span', {}, 'Senaryo adaylarını indir (CSV)')),
    el('p', { class: 'y-formul' }, 'Çekirdeğin senaryo şablonu biçiminde; Kaan-Konuşma-Test’e eklenebilir.'));

  const ayrinti = tekKosular.length ? el('details', { class: 'y-tek-kosular' },
    el('summary', {}, `Tek koşular (${tekKosular.length})`),
    olcuTablosu(tekKosular.map((t) => ({ ...t, etiket: t.etiket.replace(/^kaan-konusma-/, '') })), null)) : null;

  kutu.replaceChildren(...[
    el('div', { class: 'y-ozet-izgara' }, ...kartlar, etiketler),
    ayrinti,
    el('p', { class: 'y-formul' }, `Doğruluk = ${y.formul}.${olc?.olcu_modulu === false ? ' Çekirdeğin ölçü modülü okunamadı; konuşma ölçüleri gösterilemiyor.' : ''}`),
  ].filter(Boolean));
}

// ---------------------------------------------------------------- Sekmeler ve başlangıç

const SEKMELER = { degerlendir: 'bolum_degerlendir', kullanicilar: 'bolum_kullanicilar', ozet: 'bolum_ozet', basvurular: 'bolum_basvurular' };
function sekme(ad) {
  for (const [ad2, bolum] of Object.entries(SEKMELER)) {
    $(`sekme_${ad2}`).setAttribute('aria-pressed', String(ad2 === ad));
    $(bolum).hidden = ad2 !== ad;
  }
  if (ad === 'ozet') ozetYukle();
  if (ad === 'kullanicilar') kullanicilarYukle();
  if (ad === 'basvurular') basvurularYukle();
  history.replaceState(null, '', `#${ad}`);
}

async function baslat() {
  $('y_logo').append(kaanYazisi({ durum: 'gir', kayma: false }));
  if (!(await erisimDenetle())) return;
  durumYaz('');
  for (const ad of Object.keys(SEKMELER)) $(`sekme_${ad}`).addEventListener('click', () => sekme(ad));
  document.querySelectorAll('input[name="durum"]').forEach((r) => r.addEventListener('change', () => listeYukle()));
  $('suz_surum').addEventListener('change', () => listeYukle());
  $('suz_tur').addEventListener('change', () => listeYukle());
  $('y_daha').addEventListener('click', () => listeYukle({ ekle: true }));
  sekme(SEKMELER[location.hash.slice(1)] ? location.hash.slice(1) : 'degerlendir');
  listeYukle();
}

baslat();
