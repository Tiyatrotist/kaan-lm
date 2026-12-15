// Giriş noktası: modülleri bağlar — depo, kenar çubuğu, sohbet, sağlık durumu, tema, ayarlar, açılış katmanı.
import { geriyleKapat } from './geri.js?v=20261207174954';
import * as depo from './depo.js?v=20261207174954';
import * as sohbet from './sohbet.js?v=20261207174954';
import { el, kaanYazisi, rastgeleTohum, azHareket } from './gorunum.js?v=20261207174954';
import { menuAc } from './menu.js?v=20261207174954';
import { disaAktar } from './disaaktar.js?v=20261207174954';
import { temaBaslat, temaDegistir, etkinTema } from './tema.js?v=20261207174954';
import { sagligiBaslat } from './durum.js?v=20261207174954';
import { modelBilgisi } from './api.js?v=20261207174954';
import { kaynakBaslat, kaynakDestegi } from './kaynak.js?v=20261207174954';
import { belgeBaslat, belgeDestegi, belgeBirak } from './belge.js?v=20261207174954';
import { geriBildirimBaslat, geriBildirimModel } from './geri_bildirim.js?v=20261207174954';
import { kenarBaslat, listeCiz, isaretciGuncelle, aramaGoster } from './kenar.js?v=20261207174954';
import { ayarlarBaslat, modelBilgisiYaz, ayarlariAc, bolumdeAc } from './ayarlar.js?v=20261207174954';
import { premiumBaslat } from './premium.js?v=20261207174954';
import { eforBaslat } from './efor.js?v=20261207174954';
import { YENI_SOHBET_BASLIGI } from './sabitler.js?v=20261207174954';
import { oturumBaslat, oturumYukle, oturumBilgisi } from './oturum.js?v=20261207174954';
import { tanismaBaslat } from './tanisma.js?v=20261207174954';
import { sesliBaslat, sesliGelen, sesliAc, sesliAcikMi, sesliOturumdaAcikti } from './sesli_sohbet.js?v=20261207174954';
import { yeniliklerBaslat } from './yenilikler.js?v=20261207174954';
import { kullaniciAdiBaslat } from './kullanici_adi.js?v=20261207174954';
import { sesBaslat, sustur, mikrofonBaslat, sesliGelenSoru } from './ses.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
const uyg = $('uygulama');
const dar = window.matchMedia('(max-width: 859px)');

let sagDurum = 'kontrol';
let model = null;

// ------------------------------------------------------------ Başlangıç

depo.yukle();
temaBaslat();
$('marka_yazi').append(kaanYazisi({ canli: false }));
// Açılıştaki logo ile ana ekrandaki logo AYNI taş (aynı tohum): açılış bitince logo, ana ekrandaki yerine süzülür
const ortakTohum = rastgeleTohum();
const acilisYazisi = kaanYazisi({ durum: 'bekle', giris: false, kayma: true, tohum: ortakTohum });
$('acilis_isaret').append(acilisYazisi);
// HTML'deki düz logo harfleri CSS ile yükselirken taşlı logo görünmesin: ikisi farklı anda konumlansa kaymış iki "Kaan" görünür
// (önbellekten hızlı açılışta taş hazır olur ama harfler hâlâ yükselir). Yükseliş bitince taş, aynı geometrinin üstünde yerinde belirir.
{
  const isaretKutusu = $('acilis_isaret');
  const bitti = () => isaretKutusu.setAttribute('data-yedek-bitti', '');
  const animler = [...isaretKutusu.querySelectorAll('.yedek-harf')].flatMap((h) => (h.getAnimations ? h.getAnimations() : []));
  if (animler.length) Promise.all(animler.map((a) => a.finished.catch(() => {}))).then(bitti); else bitti();
  setTimeout(bitti, 2000); // güvenlik: animasyon olayı gelmezse
}
$('bos_yazi').append(kaanYazisi({ durum: 'gir', kayma: true, tohum: ortakTohum }));

// ------------------------------------------------------------ Kenar çubuğu / çekmece

function kenarAcikMi() {
  return dar.matches ? uyg.dataset.cekmece === 'acik' : uyg.dataset.kenar !== 'kapali';
}
let cekmeceGeri = null;   // açık çekmece Android geri tuşuyla kapanır (geri.js)
function kenarAyarla(ac, odak = true) {
  if (dar.matches) {
    uyg.dataset.cekmece = ac ? 'acik' : 'kapali';
    cekmeceGeri?.bitir();
    cekmeceGeri = ac ? geriyleKapat(() => { cekmeceGeri = null; kenarAyarla(false); }) : null;
  }
  else {
    uyg.dataset.kenar = ac ? 'acik' : 'kapali';
    try { localStorage.setItem('kaan.kenar', ac ? 'acik' : 'kapali'); } catch { /* sorun değil */ }
  }
  $('kenar').inert = !ac;
  $('kenar_ac').setAttribute('aria-expanded', String(ac));
  $('kenar_ac').setAttribute('aria-label', ac ? 'Sohbet listesini kapat' : 'Sohbet listesini aç');
  if (odak && dar.matches) (ac ? $('yeni_sohbet') : $('kenar_ac')).focus({ preventScroll: true });
  setTimeout(isaretciGuncelle, 520);
}
function kenarKur() {
  let tercihAcik = true;
  try { tercihAcik = localStorage.getItem('kaan.kenar') !== 'kapali'; } catch { /* açık */ }
  uyg.dataset.cekmece = 'kapali';
  if (dar.matches) { uyg.dataset.kenar = 'acik'; kenarAyarla(false, false); } else kenarAyarla(tercihAcik, false);
}
$('kenar_ac').addEventListener('click', () => kenarAyarla(!kenarAcikMi()));

// Çekmece parmağı izler (skill kaan-tasarim §2b-1): sohbet alanında sağa kaydırınca açılır, çekmecede ya da perdede sola
// kaydırınca kapanır; bırakınca o anki yerinden ve hızıyla tamamlanır. Sol kenar Android'in "geri" hareketine bırakılır (24 px).
function cekmeceSurukle() {
  const kenar = $('kenar');
  const perde = $('kenar_perde');
  let s = null;
  const genislik = () => kenar.getBoundingClientRect().width || 300;
  const yatayKayan = (h) => h.closest('input[type="range"], .kaynak-liste, .oneriler, textarea, dialog');
  document.addEventListener('touchstart', (o) => {
    if (!dar.matches || o.touches.length !== 1 || document.querySelector('dialog[open]') || $('yas')?.hidden === false) return;
    const t = o.touches[0];
    const acik = uyg.dataset.cekmece === 'acik';
    if (!acik && (t.clientX < 24 || yatayKayan(o.target))) return;
    if (acik && !(kenar.contains(o.target) || o.target === perde)) return;
    s = { x: t.clientX, y: t.clientY, t: performance.now(), acik, karar: null, dx: 0 };
  }, { passive: true });
  document.addEventListener('touchmove', (o) => {
    if (!s) return;
    const t = o.touches[0];
    const dx = t.clientX - s.x;
    const dy = t.clientY - s.y;
    if (s.karar === null) {
      if (Math.abs(dx) < 10 && Math.abs(dy) < 10) return;
      s.karar = Math.abs(dx) > Math.abs(dy) * 1.2 && (s.acik ? dx < 0 : dx > 0);
      if (!s.karar) { s = null; return; }
      kenar.style.transition = perde.style.transition = 'none';
      perde.style.visibility = 'visible';
    }
    o.preventDefault();
    const w = genislik();
    s.dx = dx;
    const konum = Math.min(0, Math.max(-w, (s.acik ? 0 : -w) + dx));   // -w kapalı, 0 açık
    kenar.style.transform = `translateX(${konum}px)`;
    perde.style.opacity = String(1 + konum / w);
  }, { passive: false });
  const birak = () => {
    if (!s?.karar) { s = null; return; }
    const w = genislik();
    const hiz = s.dx / Math.max(1, performance.now() - s.t);   // px/ms; + sağa
    const konum = Math.min(0, Math.max(-w, (s.acik ? 0 : -w) + s.dx));
    const ac = Math.abs(hiz) > 0.45 ? hiz > 0 : konum > -w / 2;
    const kalan = Math.abs((ac ? 0 : -w) - konum);
    const sure = Math.round(Math.min(340, Math.max(180, kalan / Math.max(Math.abs(hiz), 1.1))));
    kenar.style.transition = `transform ${sure}ms cubic-bezier(.2,.8,.2,1)`;
    perde.style.transition = `opacity ${sure}ms linear`;
    kenar.style.transform = ac ? 'translateX(0)' : 'translateX(-104%)';
    perde.style.opacity = ac ? '1' : '0';
    s = null;
    setTimeout(() => {
      kenar.style.transition = kenar.style.transform = perde.style.transition = perde.style.opacity = perde.style.visibility = '';
      kenarAyarla(ac, false);
    }, sure);
  };
  document.addEventListener('touchend', birak);
  document.addEventListener('touchcancel', birak);
}
cekmeceSurukle();
$('kenar_perde').addEventListener('click', () => kenarAyarla(false));
$('cekmece_kapat').addEventListener('click', () => kenarAyarla(false));
dar.addEventListener('change', kenarKur);
document.addEventListener('keydown', (o) => {
  if (o.key === 'Escape' && dar.matches && uyg.dataset.cekmece === 'acik') kenarAyarla(false);
});

// ------------------------------------------------------------ Başlık ve sohbet işlemleri

function ustTazele() {
  const s = depo.aktif();
  const baslik = s ? s.baslik : YENI_SOHBET_BASLIGI;
  const h = $('ust_baslik');
  if (h.textContent !== baslik) {
    h.textContent = baslik;
    h.classList.remove('degis');
    void h.offsetWidth;
    h.classList.add('degis');
  }
  document.title = s && s.mesajlar.length ? `${baslik} — Kaan` : 'Kaan';
  $('sohbet_menu').hidden = !s || s.mesajlar.length === 0;
}

function sohbetiGoster(s) {
  sustur(); // başka sohbete geçince okuma susar
  sohbet.goster(s);
  ustTazele();
}

function sohbetSec(id, gecmise = true) {
  if (depo.aktif()?.id !== id) {
    belgeBirak();
    depo.sec(id);
    sohbetiGoster(depo.aktif());
    if (gecmise) history.pushState({ sohbet: id }, '');   // geri tuşu bir önceki sohbete döner
  }
  if (dar.matches) kenarAyarla(false);
}
function yeniSohbet() {
  const once = depo.aktif()?.id;
  const s = depo.yeniSohbet();
  if (s.id !== once || !s.mesajlar.length) belgeBirak();
  sohbetiGoster(s);
  if (s.id !== once) history.pushState({ sohbet: s.id }, '');
  if (dar.matches) kenarAyarla(false, false);
  sohbet.yaziyaOdaklan();
}
function sohbetSil(id) {
  if (sohbet.uretilenSohbet() === id) sohbet.durdur();
  const aktifti = depo.aktif()?.id === id;
  if (aktifti) belgeBirak();
  depo.sil(id);
  if (aktifti) sohbetiGoster(depo.aktif());
}

depo.abone(() => { listeCiz(); ustTazele(); seritTazele(); });

// Başlıktaki tek ⋯ menüsü: sohbete ait her şey burada (sabitle, adlandır, indir, sil)
function baslikDuzenle() {
  const s = depo.aktif();
  if (!s) return;
  const h = $('ust_baslik');
  const girdi = el('input', { type: 'text', class: 'baslik-girdi', value: s.baslik, maxlength: '60', 'aria-label': 'Sohbet adı' });
  h.replaceWith(girdi);
  girdi.focus();
  girdi.select();
  let bitti = false;
  const bitir = (kaydet) => {
    if (bitti) return;
    bitti = true;
    girdi.replaceWith(h);
    if (kaydet) depo.yenidenAdlandir(s.id, girdi.value); else ustTazele();
  };
  girdi.addEventListener('keydown', (o) => {
    if (o.key === 'Enter') { o.preventDefault(); bitir(true); }
    if (o.key === 'Escape') { o.preventDefault(); o.stopPropagation(); bitir(false); }
  });
  girdi.addEventListener('blur', () => bitir(true));
}

$('sohbet_menu').addEventListener('click', (o) => {
  const s = depo.aktif();
  if (!s) return;
  menuAc({
    tetik: o.currentTarget, hizala: 'sag', ad: 'Sohbet menüsü',
    ogeler: [
      { ad: s.sabit ? 'Sabitlemeyi kaldır' : 'Sabitle', simge: 'igne', eylem: () => depo.sabitle(s.id) },
      { ad: 'Yeniden adlandır', simge: 'kalem', odak: false, eylem: baslikDuzenle },
      { ayrac: true },
      { ad: 'Markdown olarak indir', simge: 'indir', eylem: () => disaAktar(s, 'md') },
      { ad: 'JSON olarak indir', simge: 'indir', eylem: () => disaAktar(s, 'json') },
      { ayrac: true },
      { ad: 'Sohbeti sil', simge: 'sil', tehlike: true, odak: false, onay: 'Silmek için tekrar seç', eylem: () => sohbetSil(s.id) },
    ],
  });
});

// ------------------------------------------------------------ Tema düğmesi

$('tema_dugme').addEventListener('click', (o) => {
  const k = o.currentTarget.getBoundingClientRect();
  temaDegistir(etkinTema() === 'koyu' ? 'acik' : 'koyu', { x: k.left + k.width / 2, y: k.top + k.height / 2 });
});

// ------------------------------------------------------------ Sağlık durumu, açılış katmanı, şerit

const DURUM_YAZISI = { kontrol: 'Bağlanıyor', yukleniyor: 'Hazırlanıyor', hazir: 'Hazır', mesgul: 'Meşgul', dinleniyor: 'Dinleniyor', kapali: 'Kapalı' };

function rozetTazele() {
  const yaziyor = sohbet.uretiyorMu();
  const durum = yaziyor ? 'mesgul' : sagDurum;
  const yazi = yaziyor ? 'Yazıyor' : DURUM_YAZISI[sagDurum];
  $('durum_rozet').dataset.durum = durum;
  $('durum_rozet').querySelector('.durum-nokta').dataset.durum = durum;
  $('durum_yazi').textContent = yazi;
  $('durum_rozet').title = yazi;
  const nokta = $('model_ozet').querySelector('.durum-nokta');
  nokta.dataset.durum = durum;
  $('model_ozet_metin').textContent = model && ['hazir', 'mesgul'].includes(sagDurum) ? `${model.ad} · ${model.surum}` : `Kaan · ${yazi.toLocaleLowerCase('tr-TR')}`;
}

function seritTazele() {
  const serit = $('serit');
  const yazi = $('serit_yazi');
  let metin = '';
  let dene = false;
  if (sagDurum === 'kapali') { metin = 'Kaan şu an kapalı. Birazdan kendiliğinden yeniden denenecek.'; dene = true; }
  else if (sagDurum === 'dinleniyor') metin = 'Kaan şu an dinleniyor (sunucu soğuyor). Birkaç dakika sonra yeniden cevap verecek; sohbetlerin yerinde duruyor.';
  else if (depo.kayitHatasi) metin = 'Tarayıcı depolaması dolu ya da kapalı; sohbetleriniz kaydedilemeyebilir.';
  if (metin) { yazi.textContent = metin; serit.setAttribute('data-acik', ''); } else serit.removeAttribute('data-acik');
  serit.dataset.tur = sagDurum === 'dinleniyor' ? 'bilgi' : '';
  $('serit_dene').hidden = !dene;
}
$('serit_dene').addEventListener('click', () => { $('serit_dene').disabled = true; saglik.yokla().finally(() => { $('serit_dene').disabled = false; }); });

let acilisUcusu = null;

/** Açılış katmanını kapatır: ana ekran boşsa logo olduğu yerden ana ekrandaki yerine uçar, değilse katman solar. */
function acilisiKapat() {
  const katman = $('acilis');
  const hedef = document.querySelector('#bos .kaan-yazi');
  const a = acilisYazisi.getBoundingClientRect();
  const b = hedef ? hedef.getBoundingClientRect() : null;
  const bitir = (ucuslu = false) => {
    katman.setAttribute('data-gizli', '');
    if (hedef) {
      // ana ekrandaki logo geçişsiz, ANINDA görünsün (yoksa uçan logo kaybolup ana logo sıfırdan belirir: kısa bir yanıp sönme)
      hedef.style.transition = 'none';
      hedef.style.opacity = '';
      void hedef.offsetWidth;
      hedef.style.transition = '';
    }
    if (ucuslu) setTimeout(() => katman.classList.remove('ucuyor'), 900); // solarken logo yerinde kalsın
    else katman.classList.remove('ucuyor');
    if (!dar.matches) sohbet.yaziyaOdaklan();
  };
  if (!hedef || $('bos').hidden || azHareket() || !a.width || !b.width) { bitir(); return; }
  hedef.style.transition = 'none'; // uçuş sürerken ana ekrandaki logo gizli; inince aynı taş yerini alır
  hedef.style.opacity = '0';
  katman.classList.add('ucuyor');
  acilisUcusu = acilisYazisi.animate(
    [{ transform: 'none' }, { transform: `translate(${b.left - a.left}px, ${b.top - a.top}px) scale(${b.width / a.width})` }],
    { duration: 1000, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)', fill: 'forwards' },
  );
  acilisUcusu.finished.then(() => bitir(true), () => bitir(false));
}

function acilisTazele() {
  const katman = $('acilis');
  const gerekli = sagDurum === 'kontrol' || sagDurum === 'yukleniyor';
  if (gerekli) {
    if (acilisUcusu) { acilisUcusu.cancel(); acilisUcusu = null; }
    $('acilis_yazi').textContent = sagDurum === 'yukleniyor' ? 'Kaan hazırlanıyor, model yükleniyor…' : 'Kaan hazırlanıyor…';
    katman.removeAttribute('data-gizli');
    return;
  }
  // Logonun yükselişi ve taşa dönüşmesi görünsün diye en az ~1,9 sn (sayfa açılışından) göster
  const kalan = Math.max(0, 2100 - performance.now()); // düz logo yükselişi (~1,45 sn) + taşın yerinde belirmesi
  setTimeout(() => {
    if (sagDurum === 'kontrol' || sagDurum === 'yukleniyor') return;
    acilisiKapat();
  }, kalan);
}

function modeliYukle() {
  modelBilgisi().then((m) => { model = m; rozetTazele(); modelBilgisiYaz(m, saglik.veri()); kaynakDestegi(m); if (m?.ozellikler?.belge === true) belgeDestegi(true); geriBildirimModel(m); }).catch(() => {});
}

const saglik = sagligiBaslat((durum, veri, onceki) => {
  sagDurum = durum;
  if (veri) belgeDestegi(veri.belge === true || model?.ozellikler?.belge === true); // belge ekleme yalnız sunucu bildirirse görünür
  rozetTazele();
  seritTazele();
  acilisTazele();
  $('giris_dinlenme').hidden = durum !== 'dinleniyor';
  if (['hazir', 'mesgul', 'dinleniyor'].includes(durum) && (onceki == null || onceki === 'kapali' || onceki === 'yukleniyor')) {
    modeliYukle();
    if (onceki === 'kapali' && !oturumBilgisi()) oturumYukle(); // sunucu geri gelince oturumu tazele
  }
  if (durum === 'kapali') modelBilgisiYaz(model, null);
});

sohbet.uretimAbone(() => { rozetTazele(); ustTazele(); });

// ------------------------------------------------------------ Klavye kısayolları

document.addEventListener('keydown', (o) => {
  const mod = o.ctrlKey || o.metaKey;
  const tus = o.key.toLowerCase();
  if (document.querySelector('dialog[open]')) return;
  if (mod && tus === 'k') {
    o.preventDefault();
    if (!kenarAcikMi()) kenarAyarla(true, false);
    setTimeout(() => aramaGoster().focus(), dar.matches ? 480 : 60);
  } else if (mod && tus === 'b') {
    o.preventDefault();
    kenarAyarla(!kenarAcikMi());
  } else if (mod && o.key === ',') {
    o.preventDefault();
    ayarlariAc();
  } else if (o.altKey && tus === 'n') {
    o.preventDefault();
    yeniSohbet();
  }
});

// ------------------------------------------------------------ Kurulum

// Brave/Chrome uygulama içinde (TWA) açılışta 100dvh'yi gezinme çubuğu dahil büyük hesaplayıp güncellemiyor: sayfanın altı
// çubuğun altında kalıyordu. Gerçek yükseklik --boy olarak verilir (CSS'te yedek 100dvh).
const boyAyarla = () => document.documentElement.style.setProperty('--boy', `${innerHeight}px`);
addEventListener('resize', boyAyarla);
boyAyarla();

sohbet.sohbetBaslat();
yeniliklerBaslat();
kullaniciAdiBaslat();
sesliBaslat();
tanismaBaslat();   // oturumdan önce: ilk girişi (oturumAbone) kaçırmasın
oturumBaslat();
kenarBaslat({ sec: sohbetSec, sil: sohbetSil, yeni: yeniSohbet });
// Geri / ileri: geçmişteki sohbete dön (silinmişse olduğu yerde kalır). # ile gelen sorular (state yok) yok sayılır.
history.replaceState({ ...(history.state || {}), sohbet: depo.aktif()?.id }, '');
addEventListener('popstate', (o) => {
  const id = o.state?.sohbet;
  if (id && depo.liste().some((s) => s.id === id)) sohbetSec(id, false);
});
ayarlarBaslat({
  hepsiniSil: () => { sohbet.durdur(); depo.tumunuSil(); sohbetiGoster(depo.aktif()); },
});
premiumBaslat({ endeksiAc: () => bolumdeAc('ayar_durum') });
eforBaslat();
kaynakBaslat();
belgeBaslat();
sesBaslat();
geriBildirimBaslat();
kenarKur();
sohbetiGoster(depo.aktif());
rozetTazele();
seritTazele();

// Dışarıdan gelen soru: "Kaan'a sor" (paylaşım / metin seçme), uygulamanın "Dinle" ekranı, ana ekran "Yeni sohbet" kısayolu.
// İki yoldan gelir: ?soru=… (web paylaşım hedefi; sayfa yüklenir) ya da #soru=… (uygulama; yalnız # değiştiği için sayfa
// YENİDEN YÜKLENMEZ, hashchange ile gelir). Metin yazı kutusuna konur, GÖNDERİLMEZ (ayar "Konuşunca hemen gönder" hariç);
// adresten silinir ki yenileyince tekrar gelmesin.
function gelenSoru() {
  const adres = new URL(location.href);
  const p = new URLSearchParams(adres.hash.slice(1));
  for (const [a, d] of adres.searchParams) if (!p.has(a)) p.set(a, d);
  if (!['soru', 'metin', 'yeni', 'sesli'].some((a) => p.has(a))) return;
  const gelen = (p.get('soru') || p.get('metin') || '').trim();
  const yeni = p.has('yeni');
  const sesli = p.get('ses') === '1';   // konuşarak sorulan soru: aynı sohbette sürer
  const sesliMod = p.get('sesli') === '1';   // ana ekran bileşeninin taş düğmesi: sesli sohbet modunda sor
  const hemenGonder = p.get('gonder') === '1';   // bileşenin mikrofonu: kullanıcı açıkça sordu, yazı kutusunda bekletme
  ['soru', 'metin', 'baslik', 'yeni', 'ses', 'sesli', 'gonder'].forEach((a) => adres.searchParams.delete(a));
  history.replaceState(null, '', adres.pathname + adres.search);
  if (sesliMod) { if (yeni) yeniSohbet(); sesliAc(); if (gelen) sesliGelen(gelen); return; }
  if (sesli && !sesliAcikMi() && sesliOturumdaAcikti()) sesliAc();   // sayfa yeniden yüklendi (eski uygulama): sesli sohbet sürsün
  if (sesli && sesliGelen(gelen)) return;   // sesli sohbet modu açık: Dinle ekranından dönen söz hemen sorulur
  if (yeni || (gelen && !sesli)) yeniSohbet();
  if (!gelen) return;
  const kutu = document.getElementById('yazi_kutusu');
  kutu.value = gelen.slice(0, Number(kutu.maxLength) || 2000);
  kutu.dispatchEvent(new Event('input', { bubbles: true }));
  if (sesli && (hemenGonder || sesliGelenSoru())) document.getElementById('yazi_form').requestSubmit();   // bileşenden ya da "Konuşunca hemen gönder" açık
  else if (!sesli) kutu.focus();   // sesle gelende klavye açılıp ekranı kaplamasın; gönder düğmesi hazır
}
gelenSoru();
addEventListener('hashchange', gelenSoru);
mikrofonBaslat({
  dugme: document.getElementById('mikrofon'),
  kutu: document.getElementById('yazi_kutusu'),
  gonder: () => { document.getElementById('yazi_form').requestSubmit(); return true; },
});

// Ana ekrana eklenebilir uygulama: service worker yalnızca güvenli bağlamda (localhost / https) kaydolur
if ('serviceWorker' in navigator && window.isSecureContext) {
  navigator.serviceWorker.register('sw.js').catch(() => { /* kayıt olmazsa arayüz yine çalışır */ });
}
