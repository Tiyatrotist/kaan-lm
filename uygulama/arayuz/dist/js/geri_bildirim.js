// Geri bildirim (products/GERI_BILDIRIM_SOZLESMESI.md): hesap ayarlarındaki iki rıza anahtarı, cevap altındaki
// 👍/👎 ve "Paylaş", "Paylaştıklarım" listesi. Çiftler yalnızca KAPIYA gider (model API'si içerik saklamaz).
// İzinler varsayılan AÇIK gelir (kullanıcı kararı, 2026-10-15) ama ilk girişte bilgilendirme penceresi gösterilir; kullanıcı
// "Devam et" diyene kadar (riza.onaylandi) hiçbir şey gönderilmez. Sonra izin (a) açıksa biten her cevap otomatik paylaşılır;
// kapalıysa yalnızca kullanıcının tek tek onayladığı cevaplar (acik_onay) gider.
import * as api from './api.js?v=20261207174954';
import * as depo from './depo.js?v=20261207174954';
import { el, simge } from './gorunum.js?v=20261207174954';
import { menuAc } from './menu.js?v=20261207174954';
import { oturumBilgisi, oturumAbone, oturumYukle } from './oturum.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
let model = null;
let zipla = null; // az önce tıklanan düğme (yeniden çizimde bir kez sıçrar): `${mesajId}:${tür}`

export const geriBildirimModel = (m) => { model = m; };
const riza = () => oturumBilgisi()?.riza || { degerlendirme: false, egitim: false, onaylandi: false };
const otomatikMi = () => riza().onaylandi && riza().degerlendirme; // onaysız varsayılan hiçbir şey göndermez
const girisli = () => !!oturumBilgisi();

// ---------------------------------------------------------------- Üretim anı: cevabın künyesi

/** Üretim başlarken çağrılır: hangi model/ayarla üretildiği cevapla birlikte saklanır (paylaşımda gerekir). */
export function kunyeYaz(m, ayar) {
  m.surum = model?.surum || undefined;
  const a = {};
  for (const k of ['sicaklik', 'top_k', 'top_p', 'tekrar_cezasi', 'en_fazla_token']) if (typeof ayar[k] === 'number') a[k] = ayar[k];
  if (a.sicaklik === undefined && typeof model?.onerilen?.sicaklik === 'number') a.sicaklik = model.onerilen.sicaklik; // gönderilmedi: model önerisi
  a.kaynakli = !!ayar.kaynakli;
  if (typeof model?.ozellikler?.tekrar_yasagi === 'number') a.tekrar_yasagi = model.ozellikler.tekrar_yasagi;
  m.ayar = a;
}

/** Cevaptan önceki en çok 6 mesaj (hatalılar ve boşlar hariç), soru ve kayıt gövdesi. */
function kayitHazirla(sohbet, m, puan, acikOnay) {
  const i = sohbet.mesajlar.indexOf(m);
  const once = sohbet.mesajlar.slice(0, Math.max(0, i)).filter((x) => x.icerik && x.durum !== 'hata');
  const soru = [...once].reverse().find((x) => x.rol === 'kullanici');
  if (!soru || !m.icerik) return null;
  return {
    istemci_id: m.id,
    acik_onay: acikOnay || undefined,
    model_surum: m.surum || model?.surum, // eski cevaplarda künye yoksa şu anki model (aynı gün içinde yeterince doğru)
    ayar: m.ayar || {},
    baglam: once.slice(-6).map((x) => ({ rol: x.rol, icerik: x.icerik.slice(0, 2000) })),
    soru: soru.icerik,
    cevap: m.icerik,
    tur: m.tur,
    kaynaklar: (m.kaynaklar || []).map((k) => ({ baslik: k.baslik, kaynak: k.kaynak })),
    kullanici_puani: puan || null,
  };
}

async function gonder(sohbet, m, { puan = m.puan || 0, acikOnay = false } = {}) {
  const kayit = kayitHazirla(sohbet, m, puan, acikOnay);
  if (!kayit) return false;
  const y = await api.paylas(kayit);
  m.paylasim = y.id;
  m.puan = y.kullanici_puani || 0;
  depo.kaydetGec();
  return true;
}

/** Cevap bittiğinde: rıza (a) açıksa otomatik paylaş. Hata olursa sessiz kalır (sohbeti bozmaz). */
export function cevapBitti(sohbet, m, tazele) {
  if (!girisli() || !otomatikMi() || m.paylasim) return;
  gonder(sohbet, m).then(() => { tazele?.(); oturumYukle(); }, () => {});
}

// ---------------------------------------------------------------- Cevap altı: 👍 / 👎 / Paylaş

function bildir(dugme, metin) {
  dugme.setAttribute('aria-label', metin);
  dugme.title = metin;
}

/** Rıza kapalıyken tek cevap için onay menüsü: ne gönderileceğini açıkça söyler. */
function onayMenusu(tetik, sohbet, m, puan, tazele) {
  const ad = puan > 0 ? 'Beğendin' : puan < 0 ? 'Beğenmedin' : 'Bu cevabı paylaş';
  menuAc({
    tetik, yon: 'yukari', hizala: 'sol', ad: 'Değerlendirme için paylaş',
    ogeler: [
      { bilgi: { ad, not: 'Soru, cevap ve önceki birkaç mesaj Kaan ekibine gider; doğruluğu puanlanır. İstediğin zaman Ayarlar → Hesap’tan silebilirsin. Kişisel bilgi paylaşma.' } },
      { ayrac: true },
      { ad: 'Yalnızca bu cevabı gönder', simge: 'paylas', odak: false,
        eylem: () => gonder(sohbet, m, { puan, acikOnay: true }).then(tazele, (h) => hataGoster(tetik, h)) },
      { ad: 'Hep paylaş', aciklama: 'Ayarlardaki izni açar; sonraki cevaplar da gider', simge: 'tik', odak: false,
        eylem: async () => {
          try {
            await api.rizaKaydet(true, riza().onaylandi ? riza().egitim : false);
            await oturumYukle();
            await gonder(sohbet, m, { puan });
            tazele();
          } catch (h) { hataGoster(tetik, h); }
        } },
    ],
  });
}

function hataGoster(dugme, h) {
  bildir(dugme, h?.message || 'Gönderilemedi');
  dugme.setAttribute('data-hata', '');
  setTimeout(() => dugme.removeAttribute('data-hata'), 2400);
}

/** Biten cevabın altındaki 👍 / 👎 düğmeleri. tazele: altKisim yeniden çizilsin. Girişsizse boş dizi. */
export function degerlendirmeDugmeleri(sohbet, m, tazele) {
  if (!girisli() || !m.icerik || m.durum === 'hata') return [];
  const puanla = (deger) => async (o) => {
    const d = o.currentTarget;
    const yeni = m.puan === deger ? 0 : deger;           // aynı simgeye ikinci tık: puanı geri al
    zipla = yeni ? `${m.id}:${yeni}` : null;
    if (!m.paylasim && !otomatikMi()) { onayMenusu(d, sohbet, m, yeni, tazele); return; }
    const eski = m.puan || 0;
    m.puan = yeni; tazele();                              // iyimser: hemen göster
    try { await gonder(sohbet, m, { puan: yeni }); } catch (h) { m.puan = eski; tazele(); hataGoster(d, h); }
  };
  const begen = el('button', {
    type: 'button', class: 'simge-dugme kucuk puan-dugme', 'aria-pressed': String(m.puan === 1),
    'aria-label': m.puan === 1 ? 'Beğendin (geri al)' : 'İyi cevap', title: m.puan === 1 ? 'Beğendin' : 'İyi cevap', onclick: puanla(1),
  }, simge('begen'));
  const begenme = el('button', {
    type: 'button', class: 'simge-dugme kucuk puan-dugme', 'aria-pressed': String(m.puan === -1),
    'aria-label': m.puan === -1 ? 'Beğenmedin (geri al)' : 'Kötü cevap', title: m.puan === -1 ? 'Beğenmedin' : 'Kötü cevap', onclick: puanla(-1),
  }, simge('begenme'));
  if (zipla === `${m.id}:1`) begen.classList.add('zipla');
  if (zipla === `${m.id}:-1`) begenme.classList.add('zipla');
  if (zipla?.startsWith(`${m.id}:`)) setTimeout(() => { zipla = null; }, 700);
  return [begen, begenme];
}

/** Cevabın ⋯ menüsündeki "Değerlendirme için paylaş" öğesi (az kullanılır; araç çubuğunda yer kaplamasın). tetik: ⋯ düğmesi. Girişsizse null. */
export function paylasimOgesi(sohbet, m, tazele, tetik) {
  if (!girisli() || !m.icerik || m.durum === 'hata') return null;
  if (!m.paylasim) {
    return { ad: 'Değerlendirme için paylaş', aciklama: 'Kaan ekibi doğruluğunu puanlar', simge: 'paylas', odak: false,
      eylem: () => {
        if (otomatikMi()) gonder(sohbet, m).then(tazele, (h) => hataGoster(tetik, h));
        else onayMenusu(tetik, sohbet, m, m.puan || 0, tazele);
      } };
  }
  return { ad: 'Değerlendirmeye paylaşıldı', aciklama: 'Ayrıntı ve geri alma', simge: 'paylasildi', odak: false,
    eylem: () => menuAc({
      tetik, yon: 'yukari', hizala: 'sag', ad: 'Paylaşım',
      ogeler: [
        { bilgi: { ad: 'Bu cevap paylaşıldı', not: riza().egitim ? 'Değerlendirme ve eğitim için kullanılabilir.' : 'Yalnızca değerlendirme için; eğitime girmez.' } },
        { ayrac: true },
        { ad: 'Paylaşımı geri al', aciklama: 'Kayıt sunucudan silinir', simge: 'sil', tehlike: true, odak: false,
          eylem: async () => {
            try { await api.paylasimSil(m.paylasim); delete m.paylasim; m.puan = 0; depo.kaydetGec(); tazele(); oturumYukle(); } catch (h) { hataGoster(tetik, h); }
          } },
      ],
    }) };
}

// ---------------------------------------------------------------- Ayarlar → Hesap: rıza anahtarları ve paylaştıklarım

function anahtarYaz(d, acik) {
  d.setAttribute('aria-checked', String(acik));
}

function hesapTazele() {
  const b = oturumBilgisi();
  const kutu = $('riza_kutu');
  if (!kutu) return;
  kutu.hidden = !b;
  if (!b) return;
  const r = riza();
  anahtarYaz($('riza_degerlendirme'), r.degerlendirme);
  anahtarYaz($('riza_egitim'), r.egitim);
  const n = b.paylasim_sayisi || 0;
  $('paylasim_ozet').textContent = `Paylaştıkların (${n.toLocaleString('tr-TR')})`;
  $('paylasimlar').hidden = !n;
  $('yonetim_bag').hidden = b.kullanici?.rol !== 'yonetici';
}

async function rizaDegistir(alan) {
  const r = { ...riza() };
  r[alan] = !r[alan];
  const d = $(alan === 'degerlendirme' ? 'riza_degerlendirme' : 'riza_egitim');
  anahtarYaz(d, r[alan]); // iyimser
  d.disabled = true;
  try {
    await api.rizaKaydet(r.degerlendirme, r.egitim);
    await oturumYukle();
  } catch (h) {
    anahtarYaz(d, !r[alan]);
    $('riza_ileti').textContent = h?.message || 'Kaydedilemedi.';
    $('riza_ileti').hidden = false;
  } finally {
    d.disabled = false;
  }
}

async function listeYukle() {
  const ul = $('paylasim_listesi');
  ul.replaceChildren(el('li', { class: 'ipucu' }, 'Yükleniyor…'));
  try {
    const { kayitlar } = await api.paylasimlarim();
    ul.replaceChildren(...kayitlar.map((k) => {
      const soru = el('span', { class: 'paylasim-soru' });
      soru.textContent = k.soru;
      const tarih = new Date(k.zaman).toLocaleString('tr-TR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
      const sil = el('button', { type: 'button', class: 'simge-dugme kucuk', 'aria-label': `Sil: ${k.soru}`, title: 'Sil' }, simge('sil'));
      const li = el('li', { class: 'paylasim' },
        el('span', { class: 'paylasim-metin' }, soru,
          el('small', {}, `${tarih}${k.kullanici_puani === 1 ? ' · 👍' : k.kullanici_puani === -1 ? ' · 👎' : ''}${k.egitim_izni ? ' · eğitime açık' : ''}`)),
        sil);
      sil.addEventListener('click', async () => {
        sil.disabled = true;
        try {
          await api.paylasimSil(k.id);
          yereldenKaldir([k.istemci_id]);
          li.classList.add('cik');
          setTimeout(() => li.remove(), 300);
          oturumYukle();
        } catch { sil.disabled = false; }
      });
      return li;
    }));
  } catch (h) {
    ul.replaceChildren(el('li', { class: 'ipucu' }, h?.message || 'Liste alınamadı.'));
  }
}

/** Sunucuda silinen kayıtların cevaplarındaki "paylaşıldı" işaretini kaldırır. kimlikler null → hepsi. */
function yereldenKaldir(kimlikler) {
  for (const s of depo.liste()) {
    for (const m of s.mesajlar) {
      if (m.paylasim && (!kimlikler || kimlikler.includes(m.id))) { delete m.paylasim; m.puan = 0; }
    }
  }
  depo.kaydetGec();
  document.dispatchEvent(new CustomEvent('kaan-paylasim'));
}

// ---------------------------------------------------------------- İlk giriş: bilgilendirme penceresi (bir kez)

let pencereGosterildi = false;
function pencereGerekli() {
  const b = oturumBilgisi();
  return !!b && b.riza && !b.riza.onaylandi && !pencereGosterildi;
}
function pencereyiAc() {
  // açılış ekranı ve giriş ekranı kapanınca, başka pencere açık değilken
  const bekle = () => {
    if (!pencereGerekli()) return;
    const acilis = $('acilis');
    const hazir = (!acilis || acilis.hasAttribute('data-gizli')) && $('giris')?.hidden !== false && $('yas')?.hidden !== false && $('tanisma')?.hidden !== false && !document.querySelector('dialog[open]');
    if (!hazir) { setTimeout(bekle, 400); return; }
    pencereGosterildi = true;
    const p = $('riza_pencere');
    // Rıza kutuları boş gelir: açık rıza ancak kullanıcının kendi işaretiyle verilir. Tanışmada kendisi "ikisini de aç" dediyse
    // (kaan.katki) o seçimle dolu gelir ve "Devam et" ile onaylar.
    let katki = null;
    try { katki = localStorage.getItem('kaan.katki'); } catch { /* yok */ }
    anahtarYaz($('riza_p_degerlendirme'), katki === 'acik');
    anahtarYaz($('riza_p_egitim'), katki === 'acik');
    $('riza_p_tanisma').hidden = katki !== 'acik';
    setTimeout(() => { if (!p.open) p.showModal(); $('riza_p_devam').focus(); }, 700);
  };
  bekle();
}
function pencereyiKapat() {
  const p = $('riza_pencere');
  if (!p.open) return;
  p.classList.add('kapaniyor');
  setTimeout(() => { p.classList.remove('kapaniyor'); p.close(); }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 240);
}
function pencereBaslat() {
  const p = $('riza_pencere');
  if (!p) return;
  for (const id of ['riza_p_degerlendirme', 'riza_p_egitim']) {
    $(id).addEventListener('click', (o) => anahtarYaz(o.currentTarget, o.currentTarget.getAttribute('aria-checked') !== 'true'));
  }
  $('riza_p_form').addEventListener('submit', async (o) => {
    o.preventDefault();
    const d = $('riza_p_degerlendirme').getAttribute('aria-checked') === 'true';
    const e = $('riza_p_egitim').getAttribute('aria-checked') === 'true';
    const dugme = $('riza_p_devam');
    dugme.disabled = true;
    try {
      await api.rizaKaydet(d, e);
      try { localStorage.removeItem('kaan.katki'); } catch { /* sorun değil */ }
      await oturumYukle();
      pencereyiKapat();
    } catch (h) {
      $('riza_p_ileti').textContent = h?.message || 'Kaydedilemedi; biraz sonra tekrar dene.';
      $('riza_p_ileti').hidden = false;
    } finally {
      dugme.disabled = false;
    }
  });
  // Esc ile kapatılırsa hiçbir şey kaydedilmez ve paylaşılmaz; pencere bir sonraki açılışta yeniden gelir
  p.addEventListener('cancel', (o) => { o.preventDefault(); pencereyiKapat(); });
}

export function geriBildirimBaslat() {
  pencereBaslat();
  $('riza_degerlendirme')?.addEventListener('click', () => rizaDegistir('degerlendirme'));
  $('riza_egitim')?.addEventListener('click', () => rizaDegistir('egitim'));
  $('paylasimlar')?.addEventListener('toggle', (o) => { if (o.currentTarget.open) listeYukle(); });
  const hepsi = $('paylasim_hepsini_sil');
  let onay = 0;
  hepsi?.addEventListener('click', async () => {
    if (!hepsi.hasAttribute('data-onay')) { // iki adımlı
      hepsi.setAttribute('data-onay', '');
      hepsi.textContent = 'Emin misin? Tekrar bas';
      onay = setTimeout(() => { hepsi.removeAttribute('data-onay'); hepsi.textContent = 'Tümünü sil'; }, 3200);
      return;
    }
    clearTimeout(onay);
    hepsi.removeAttribute('data-onay');
    hepsi.textContent = 'Tümünü sil';
    try { await api.paylasimlariSil(); yereldenKaldir(null); $('paylasimlar').open = false; oturumYukle(); } catch { /* sessiz */ }
  });
  oturumAbone(() => { hesapTazele(); if (pencereGerekli()) pencereyiAc(); });
  hesapTazele();
}
