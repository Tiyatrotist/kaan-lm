// Yönetici paneli → Kullanıcılar: kullanım (token), rıza, paylaşım, Kaan'ın o kullanıcıya doğruluğu, kullanıcının 👍/👎
// güvenilirliği; günlük hak, askıya alma, rol, silme; davet oluşturma/iptal. Yetki sunucuda denetlenir (products/kapi/yonetim.py).
import * as api from '../js/api.js?v=20261207174954';
import { el, simge } from '../js/gorunum.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const sayi = (n) => Number(n || 0).toLocaleString('tr-TR');
const yuzde = (x) => (x == null ? '—' : `%${Math.round(x * 100).toLocaleString('tr-TR')}`);
const zaman = (sn) => {
  if (!sn) return 'hiç';
  const fark = Date.now() / 1000 - sn;
  if (fark < 120) return 'şimdi';
  if (fark < 3600) return `${Math.round(fark / 60)} dk önce`;
  if (fark < 86400) return `${Math.round(fark / 3600)} sa önce`;
  return new Date(sn * 1000).toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' });
};
const gunAdi = (g) => new Date(`${g}T12:00:00`).toLocaleDateString('tr-TR', { weekday: 'short' });

let veri = null;

function ileti(metin, hata = false) {
  const p = $('k_ileti');
  if (!p) return;
  p.textContent = metin;
  p.className = `y-ileti${hata ? ' hata' : ''}`;
}

async function islem(fn, basari) {
  try { await fn(); if (basari) ileti(basari); await kullanicilarYukle({ sessiz: true }); } catch (h) { ileti(h?.message || 'İşlem yapılamadı.', true); }
}

/** İki adımlı tehlikeli düğme: ilk basışta "Emin misin?", 3 sn içinde ikinci basışta uygular. */
function ikiAdim(metin, onay, eylem, sinif = 'metin-dugme tehlike') {
  const d = el('button', { type: 'button', class: sinif }, metin);
  let zaman = 0;
  d.addEventListener('click', () => {
    if (!d.hasAttribute('data-onay')) {
      d.setAttribute('data-onay', '');
      d.textContent = onay;
      zaman = setTimeout(() => { d.removeAttribute('data-onay'); d.textContent = metin; }, 3200);
      return;
    }
    clearTimeout(zaman);
    eylem();
  });
  return d;
}

function seritCubuk(son7) {
  const enCok = Math.max(1, ...son7.map((g) => g.token));
  return el('div', { class: 'k-serit', role: 'img', 'aria-label': `Son 7 gün token: ${son7.map((g) => `${gunAdi(g.gun)} ${g.token}`).join(', ')}` },
    son7.map((g, i) => el('span', { class: 'k-serit-gun', title: `${gunAdi(g.gun)}: ${sayi(g.token)} token, ${g.mesaj} mesaj` },
      el('i', { style: `height:${Math.max(2, (g.token / enCok) * 100)}%;--sira:${i}` }),
      el('small', {}, gunAdi(g.gun).slice(0, 2)))));
}

/** Kullanıcı kimliği: aynı adlı hesapları ayırmak için; tıklayınca panoya kopyalanır. */
function kimlikCipi(id) {
  const c = el('button', { type: 'button', class: 'y-cip silik k-kimlik', title: 'Kimliği kopyala' }, id);
  c.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(id); c.textContent = 'kopyalandı'; setTimeout(() => { c.textContent = id; }, 1200); } catch { /* pano izni yoksa sessiz */ }
  });
  return c;
}

function kullaniciKarti(k, i) {
  const hak = k.hak;
  const oran = hak.token_toplam ? Math.min(1, hak.token_kullanilan / hak.token_toplam) : 0;
  const giris = { google: 'Google', eposta: 'e-posta' }[k.giris] || 'davet kodu';
  const riza = k.riza.onaylandi
    ? [el('span', { class: `y-cip ${k.riza.degerlendirme ? 'izinli' : 'silik'}` }, k.riza.degerlendirme ? 'paylaşım açık' : 'paylaşım kapalı'),
      el('span', { class: `y-cip ${k.riza.egitim ? 'izinli' : 'silik'}` }, k.riza.egitim ? 'eğitim açık' : 'eğitim kapalı')]
    : [el('span', { class: 'y-cip silik', title: 'İlk giriş penceresinde henüz "Devam et" demedi; hiçbir şey saklanmıyor' }, 'izin onayı bekliyor')];
  riza.unshift(el('span', { class: 'y-cip silik', title: 'Giriş yolu' }, giris));

  const hakGirdi = el('input', { type: 'number', min: '0', max: '1000000', step: '500', class: 'k-hak-girdi', 'aria-label': `${k.ad || k.id} günlük token hakkı`, placeholder: `varsayılan ${sayi(veri.varsayilan_token)}` });
  if (k.ozel_hak) hakGirdi.value = String(hak.token_toplam);
  const hakKaydet = el('button', { type: 'button', class: 'metin-dugme' }, 'Kaydet');
  hakKaydet.addEventListener('click', () => {
    const v = hakGirdi.value.trim();
    islem(() => api.yonetimKullaniciGuncelle(k.id, { token_gunluk: v === '' ? null : Math.round(Number(v)) }), `${k.ad || 'Kullanıcı'}: günlük hak güncellendi.`);
  });

  const eylemler = el('div', { class: 'k-eylemler' },
    el('label', { class: 'k-hak' }, el('span', {}, 'Günlük hak'), hakGirdi, el('span', { class: 'k-birim' }, 'token'), hakKaydet),
    k.ben ? el('span', { class: 'y-ipucu' }, 'Bu sensin') : [
      el('button', { type: 'button', class: 'metin-dugme', onclick: () => islem(() => api.yonetimKullaniciGuncelle(k.id, { durum: k.durum === 'etkin' ? 'askida' : 'etkin' }), k.durum === 'etkin' ? 'Askıya alındı; oturumu kapatıldı.' : 'Etkinleştirildi.') },
        k.durum === 'etkin' ? 'Askıya al' : 'Etkinleştir'),
      el('button', { type: 'button', class: 'metin-dugme', onclick: () => islem(() => api.yonetimKullaniciGuncelle(k.id, { rol: k.rol === 'yonetici' ? 'kullanici' : 'yonetici' }), 'Rol değişti.') },
        k.rol === 'yonetici' ? 'Yöneticiliği kaldır' : 'Yönetici yap'),
      ikiAdim('Hesabı sil', 'Emin misin? Tekrar bas', () => islem(() => api.yonetimKullaniciSil(k.id), 'Hesap ve paylaştıkları silindi.')),
    ]);

  return el('article', { class: `k-kart${k.durum !== 'etkin' ? ' askida' : ''}`, style: `--sira:${i}` },
    el('header', { class: 'k-ust' },
      el('div', {},
        el('h3', {}, k.ad || 'Adsız', kimlikCipi(k.id), k.rol === 'yonetici' ? el('span', { class: 'y-cip' }, 'yönetici') : null,
          k.durum !== 'etkin' ? el('span', { class: 'y-cip y-uyari' }, 'askıda') : null,
          el('span', { class: `y-cip ${k.cihaz ? '' : 'silik'}`, title: k.kodla_giris ? 'Kişisel kod: aynı kodla en çok 3 cihaz' : 'Grup davetiyle açılmış: kodla yeni cihaz eklenemez' },
            k.kodla_giris ? `${k.cihaz}/3 cihaz` : `${k.cihaz} cihaz · grup kodu`)),
        el('p', { class: 'k-alt' }, `son görülme ${zaman(k.son_gorulme)} · ${sayi(k.toplam_mesaj)} mesaj · ${sayi(k.toplam_token)} token toplam`)),
      el('div', { class: 'k-riza' }, riza)),
    el('div', { class: 'k-govde' },
      el('div', { class: 'k-bugun' },
        el('p', { class: 'k-etiket' }, 'Bugün'),
        el('p', { class: 'k-buyuk' }, sayi(hak.token_kullanilan), el('small', {}, ` / ${sayi(hak.token_toplam)} token`)),
        el('div', { class: `k-cubuk${oran >= 0.9 ? ' dolu' : ''}`, role: 'img', 'aria-label': `Bugünkü hakkın %${Math.round(oran * 100)}'i kullanıldı` }, el('i', { style: `transform:scaleX(${oran})` })),
        el('p', { class: 'k-alt' }, `${hak.mesaj_bugun} mesaj`)),
      el('div', { class: 'k-hafta' }, el('p', { class: 'k-etiket' }, 'Son 7 gün'), seritCubuk(k.son7)),
      el('dl', { class: 'k-sayilar' },
        ...[
          ['Paylaşım', `${sayi(k.paylasim)} (${sayi(k.degerlendirilen)} puanlı)`, null],
          ['👍 / 👎', `${k.begeni} / ${k.begenmeme}`, null],
          ['Kaan’ın doğruluğu', yuzde(k.kaan_dogruluk), 'Bu kullanıcının sorularına Kaan’ın verdiği cevapların yönetici puanına göre doğruluğu'],
          ['Puan güvenilirliği', k.puan_uyumu == null ? '—' : `${yuzde(k.puan_uyumu)} (${k.puan_ornek})`, 'Kullanıcının 👍/👎’ı yöneticinin doğruluk puanıyla ne kadar örtüşüyor'],
        ].map(([a, b, ip]) => el('div', { title: ip || null }, el('dt', {}, a), el('dd', {}, b))))),
    eylemler);
}

function davetBolumu() {
  const not = el('input', { type: 'text', id: 'd_not', maxlength: '60', placeholder: 'Kime? (ör. abim, Ayşe)' });
  const kullanim = el('input', { type: 'number', id: 'd_kullanim', min: '1', max: '20', value: '1' });
  const hak = el('input', { type: 'number', id: 'd_hak', min: '100', max: '1000000', step: '500', placeholder: `varsayılan ${sayi(veri.varsayilan_token)}` });
  const yon = el('input', { type: 'checkbox', id: 'd_yonetici' });
  const kodlar = el('div', { class: 'd-kodlar', 'aria-live': 'polite' });
  const form = el('form', { class: 'd-form', onsubmit: async (o) => {
    o.preventDefault();
    try {
      const y = await api.yonetimDavet({
        adet: 1, kullanim: Math.max(1, Math.min(20, Number(kullanim.value) || 1)),
        token_gunluk: hak.value.trim() ? Math.round(Number(hak.value)) : null, notu: not.value.trim() || null, yonetici: yon.checked,
      });
      kodlar.replaceChildren(el('p', { class: 'd-uyari' }, 'Bu kod yalnızca şimdi görünür; kopyalayıp ilet. Veritabanında yalnızca özeti tutulur. Kişiye özel kod hesabın anahtarıdır: kişi kodu saklasın.'),
        ...y.kodlar.map((k) => {
          const kopya = el('button', { type: 'button', class: 'simge-dugme kucuk', 'aria-label': 'Kodu kopyala', title: 'Kopyala' }, simge('kopyala'));
          kopya.addEventListener('click', async () => { try { await navigator.clipboard.writeText(k); kopya.setAttribute('data-kopyalandi', ''); } catch { /* elle kopyalanır */ } });
          const bag = `${location.origin}/?davet=${encodeURIComponent(k)}`;
          const bagKopya = el('button', { type: 'button', class: 'metin-dugme' }, 'Davet bağlantısını kopyala');
          bagKopya.addEventListener('click', async () => { try { await navigator.clipboard.writeText(bag); bagKopya.textContent = 'Kopyalandı'; } catch { /* sessiz */ } });
          return el('div', { class: 'd-kod' }, el('code', {}, k), kopya, bagKopya);
        }));
      not.value = ''; hak.value = ''; yon.checked = false; kullanim.value = '1';
      await kullanicilarYukle({ sessiz: true, kodlariKoru: kodlar });
    } catch (h) { ileti(h?.message || 'Davet oluşturulamadı.', true); }
  } },
  el('label', {}, el('span', {}, 'Not'), not),
  el('label', { title: '1 = kişiye özel kod: hesabın anahtarı olur, aynı kodla 3 cihaza kadar girilir. 2 ve üstü = grup kodu: her giriş ayrı bir hesap açar.' }, el('span', {}, 'Kaç kişi'), kullanim),
  el('label', {}, el('span', {}, 'Günlük hak'), hak),
  el('label', { class: 'd-onay' }, yon, el('span', {}, 'Yönetici')),
  el('p', { class: 'y-ipucu d-not' }, 'Kaç kişi = 1: kişiye özel kod, hesabın anahtarıdır; aynı kodla 3 cihaza kadar giriş yapılır. 2 ve üstü: grup kodu, her giriş ayrı hesap açar.'),
  el('button', { type: 'submit', class: 'metin-dugme birincil' }, simge('arti'), el('span', {}, 'Davet oluştur')));

  const liste = el('ul', { class: 'd-liste' }, veri.davetler.map((d) => el('li', { class: d.kalan > 0 ? '' : 'bitti' },
    el('span', { class: 'd-ad' }, d.notu || 'Notsuz', d.rol === 'yonetici' ? el('span', { class: 'y-cip' }, 'yönetici') : null),
    el('span', { class: 'd-bilgi' }, `${d.kalan > 0 ? `${d.kalan} kişilik yer kaldı` : 'kullanıldı'} · ${d.token_gunluk ? `${sayi(d.token_gunluk)} token/gün` : 'varsayılan hak'} · ${new Date(d.olusturma * 1000).toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' })}`),
    d.kalan > 0 ? ikiAdim('İptal', 'Emin misin?', () => islem(() => api.yonetimDavetIptal(d.kod_ozet), 'Davet iptal edildi.'), 'metin-dugme tehlike kucuk-metin') : null)));

  return el('section', { class: 'y-surum d-bolum', 'aria-label': 'Davetler' },
    el('header', {}, el('h2', {}, 'Davetler')), form, kodlar, liste);
}

function genelAyar() {
  const girdi = el('input', { type: 'number', min: '100', max: '1000000', step: '500', value: String(veri.varsayilan_token), 'aria-label': 'Varsayılan günlük token hakkı' });
  const kaydet = el('button', { type: 'button', class: 'metin-dugme' }, 'Kaydet');
  kaydet.addEventListener('click', () => islem(() => api.yonetimAyar({ varsayilan_token: Math.round(Number(girdi.value)) }), 'Varsayılan hak güncellendi.'));
  const kayit = el('input', { type: 'checkbox', role: 'switch', checked: veri.acik_kayit || null, 'aria-label': 'Herkese açık kayıt' });
  kayit.addEventListener('change', () => islem(() => api.yonetimAyar({ acik_kayit: kayit.checked }),
    kayit.checked ? 'Kayıt herkese açıldı.' : 'Kayıt kapatıldı: yeni kişiler yalnız davetle girebilir.'));
  return el('div', { class: 'k-genel' },
    el('label', { class: 'k-kayit' },
      el('span', {}, el('strong', {}, 'Herkese açık kayıt'),
        el('small', {}, `Bugün açılan yeni hesap: ${sayi(veri.yeni_hesap_bugun ?? 0)} / ${sayi(veri.yeni_hesap_gunluk ?? 300)}`)),
      kayit),
    el('label', { class: 'k-hak' }, el('span', {}, 'Varsayılan günlük hak'), girdi, el('span', { class: 'k-birim' }, `token (≈ ${sayi(Math.floor(veri.varsayilan_token / 140))} cevap)`), kaydet),
    el('span', { class: `y-cip ${veri.beta_acik ? 'izinli' : 'y-uyari'}` }, veri.beta_acik ? 'beta açık' : 'beta kapalı'),
    el('p', { class: 'y-ileti', id: 'k_ileti', role: 'status' }));
}

export async function kullanicilarYukle({ sessiz = false, kodlariKoru = null } = {}) {
  const kutu = $('bolum_kullanicilar');
  if (!sessiz) kutu.replaceChildren(el('p', { class: 'y-bos' }, 'Yükleniyor…'));
  const eskiIleti = $('k_ileti')?.textContent || '';
  const eskiSinif = $('k_ileti')?.className || '';
  try { veri = await api.yonetimKullanicilar(); } catch (h) { kutu.replaceChildren(el('p', { class: 'y-bos' }, h?.message || 'Kullanıcılar alınamadı.')); return; }
  const davet = davetBolumu();
  if (kodlariKoru) davet.querySelector('.d-kodlar').replaceWith(kodlariKoru);
  kutu.replaceChildren(
    genelAyar(),
    el('div', { class: 'k-izgara' },
      el('div', { class: 'k-liste' }, veri.kullanicilar.length ? veri.kullanicilar.map(kullaniciKarti) : el('p', { class: 'y-bos' }, 'Henüz kullanıcı yok.')),
      davet));
  if (sessiz && eskiIleti) { $('k_ileti').textContent = eskiIleti; $('k_ileti').className = eskiSinif; }
}
