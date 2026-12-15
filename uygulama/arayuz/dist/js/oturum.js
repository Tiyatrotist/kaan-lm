// Beta oturumu: davet koduyla giriş ekranı, kalan mesaj hakkı göstergesi, ayarlardaki hesap kartı.
// Sunucu tarafı: products/kapi/kapi.py (oturum çerezi HttpOnly; bu kod çerezi göremez, yalnızca /v1/ben sonucunu kullanır).
import { geriyleKapat } from './geri.js?v=20261207174954';
import * as api from './api.js?v=20261207174954';
import { GOOGLE_ISTEMCI, GOOGLE_DONUS } from './sabitler.js?v=20261207174954';
import { el, kaanYazisi, azHareket } from './gorunum.js?v=20261207174954';
import { kullanimVer, kullanimSil, kullanimVar, dolduYap } from './kullanim.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
let bilgi = null; // /v1/ben cevabı ya da null (girişsiz / bilinmiyor)
let girisGerekli = false;
const dinleyenler = new Set();

export const oturumBilgisi = () => bilgi;
export const oturumAbone = (fn) => dinleyenler.add(fn);
const yay = () => { if (bilgi) kullanimVer(bilgi.kullanim); else kullanimSil(); kotaYaz(); hesapYaz(); dinleyenler.forEach((fn) => fn(bilgi)); };

const saatBicimi = (iso) => {
  try { return new Date(iso).toLocaleString('tr-TR', { weekday: 'long', hour: '2-digit', minute: '2-digit' }); } catch { return ''; }
};

/** /v1/ben'i okur. Girişsizse giriş ekranını açar. Ağ hatasında sessiz kalır (kapalı şeridi zaten uyarır). */
export async function oturumYukle() {
  try {
    bilgi = await api.ben();
    girisGerekli = false;
    if (!girisBagla) girisGizle();   // "Hesabını bağla" açıkken arka plandaki tazeleme ekranı kapatmasın
    if (bilgi.yas?.gerekli) { if ($('yas').hidden) yasGoster(); } else if (!yasGonullu) yasGizle();
  } catch (h) {
    if (h?.kod === 'giris_gerekli') { bilgi = null; girisGerekli = true; girisGoster(); }
  }
  yay();
  return bilgi;
}

/** Bir sohbet hatası oturumla ilgiliyse uygun ekranı açar. Dönüş: işlendi mi. */
export function oturumHatasiniIsle(hata) {
  if (hata?.kod === 'giris_gerekli') { bilgi = null; girisGerekli = true; girisGoster(); yay(); return true; }
  if (hata?.kod === 'yas_dogrulama') { oturumYukle(); return true; }
  if (hata?.kod === 'kota_doldu' && bilgi) { bilgi = { ...bilgi, token_kalan: 0, tahmini_cevap: 0, kullanim: dolduYap(bilgi.kullanim, hata.ayrinti?.tur, hata.ayrinti?.yenilenme) }; yay(); return true; }
  return false;
}

// ---------------------------------------------------------------- Kalan hak göstergesi (yazı alanının altında)
// Hak, Kaan'ın Türkçe tokenizer'ıyla sayılan TOKEN'dır (yazdığın yeni mesaj + Kaan'ın cevabı). Kullanıcıya token yerine
// anlaşılır bir tahmin gösterilir ("≈ 38 cevap"); kesin sayı ipucunda ve Ayarlar → Hesap'ta.
const sayi = (n) => Number(n || 0).toLocaleString('tr-TR');

function kotaYaz() {
  halkaYaz();
  // Alttaki yazı yalnızca hak dolunca görünür (önemli bilgi); diğer zamanlarda gönder düğmesinin yanındaki halka yeterli
  const k = $('kota');
  if (!k) return;
  if (kullanimVar()) return;   // yeni kapı: alttaki satırı kullanim.js yönetir
  if (!bilgi || bilgi.token_toplam == null || bilgi.token_kalan > 0) { k.hidden = true; return; }
  k.hidden = false;
  k.textContent = `Bugünkü hakkın doldu · ${saatBicimi(bilgi.yenilenme)} yenilenir`;
  k.setAttribute('data-az', '');
}

// ---------------------------------------------------------------- Hak halkası (gönder düğmesinin yanında)
let oncekiOran = null;
function halkaYaz() {
  const kap = $('hak');
  if (!kap) return;
  if (!bilgi || bilgi.token_toplam == null || kullanimVar()) { kap.hidden = true; return; }   // yeni kapıda çubuklar var
  kap.hidden = false;
  const kullanilan = Math.max(0, bilgi.token_toplam - bilgi.token_kalan);
  const doluluk = bilgi.token_toplam ? Math.min(1, kullanilan / bilgi.token_toplam) : 1;
  const kalanOran = 1 - doluluk;
  const yuzdeKullanilan = Math.round(doluluk * 100);
  const yuzdeYazi = doluluk > 0 && yuzdeKullanilan < 1 ? '%<1' : `%${yuzdeKullanilan.toLocaleString('tr-TR')}`;
  $('hak_dolu').style.strokeDasharray = `${Math.max(doluluk * 100, doluluk > 0 ? 1.5 : 0)} 100`;
  kap.toggleAttribute('data-yari', doluluk >= 0.5);   // halka hakkın yarısı bitince görünür (boşken dönen çarka benziyordu)
  kap.toggleAttribute('data-az', kalanOran <= 0.1);
  kap.toggleAttribute('data-bitti', bilgi.token_kalan <= 0);
  const durum = bilgi.token_kalan > 0 ? `≈ ${sayi(bilgi.tahmini_cevap)} cevap kaldı` : 'hak doldu';
  $('hak_dugme').setAttribute('aria-label', `Günlük kullanım: ${yuzdeYazi.replace('%', 'yüzde ')}, ${durum}. Ayrıntı için seç.`);
  // Hak değişince halka bir kez nabız atar (cevap bitince kullanım görünür olsun)
  if (oncekiOran !== null && Math.abs(oncekiOran - doluluk) > 0.0005) {
    kap.classList.remove('degisti'); void kap.offsetWidth; kap.classList.add('degisti');
  }
  oncekiOran = doluluk;

  const satir = (ad, deger, ek) => el('div', { class: 'hak-satir' }, el('dt', {}, ad), el('dd', {}, deger, ek ? el('small', {}, ek) : null));
  $('hak_ayrinti').replaceChildren(
    el('div', { class: 'hak-ust' },
      el('strong', {}, 'Bugünkü kullanım'),
      el('span', { class: 'hak-yuzde' }, yuzdeYazi)),
    el('div', { class: 'hak-cubuk', 'aria-hidden': 'true' }, el('i', { style: `transform:scaleX(${doluluk})` })),
    el('dl', {},
      satir('Harcanan', `${sayi(kullanilan)} token`, ` · ${sayi(bilgi.mesaj_bugun)} mesaj`),
      satir('Kalan', `${sayi(bilgi.token_kalan)} token`, bilgi.token_kalan > 0 ? ` · ≈ ${sayi(bilgi.tahmini_cevap)} cevap` : ''),
      satir('Günlük hak', `${sayi(bilgi.token_toplam)} token`),
      satir('Yenilenme', saatBicimi(bilgi.yenilenme))),
    el('p', { class: 'hak-not' }, 'Yazdığın yeni mesaj ve Kaan’ın cevabı, Kaan’ın Türkçe tokenizer’ıyla sayılır. Kısa sorular az, uzun cevaplar çok harcar.'));
}

function halkaBaslat() {
  const kap = $('hak');
  const dugme = $('hak_dugme');
  if (!kap || !dugme) return;
  const ac = (a) => { kap.toggleAttribute('data-acik', a); dugme.setAttribute('aria-expanded', String(a)); };
  dugme.addEventListener('click', (o) => { o.stopPropagation(); ac(!kap.hasAttribute('data-acik')); });
  document.addEventListener('click', (o) => { if (!kap.contains(o.target)) ac(false); });
  kap.addEventListener('keydown', (o) => { if (o.key === 'Escape' && kap.hasAttribute('data-acik')) { o.stopPropagation(); ac(false); dugme.focus(); } });
  kap.addEventListener('mouseleave', () => { if (document.activeElement !== dugme) ac(false); });
}

// ---------------------------------------------------------------- Ayarlardaki hesap kartı
function hesapYaz() {
  const kart = $('hesap_karti');
  if (!kart) return;
  kart.hidden = !bilgi;
  $('profil_kart').hidden = !bilgi;
  if (!bilgi) return;
  const ad = (bilgi.kullanici?.ad || '').trim();
  $('hesap_ad').textContent = ad || 'Davetli kullanıcı';
  $('profil_harf').textContent = ad ? ad[0].toLocaleUpperCase('tr-TR') : 'K';
  const kadi = bilgi.kullanici?.kullanici_adi;
  $('profil_kadi').textContent = kadi ? `@${kadi}` : 'Kullanıcı adı seç';
  $('profil_kadi').toggleAttribute('data-bos', !kadi);
  $('hesap_kadi_deger').textContent = kadi ? `@${kadi}` : 'Seç';
  $('hesap_kota_cubuk').parentElement.hidden = $('hesap_kota').hidden = kullanimVar();
  if (bilgi.token_toplam == null || kullanimVar()) { $('hesap_kota').textContent = ''; $('hesap_kota_cubuk').style.transform = 'scaleX(0)'; }
  else {
    const kalanOran = bilgi.token_toplam ? Math.max(0, bilgi.token_kalan) / bilgi.token_toplam : 0;
    $('hesap_kota_cubuk').style.transform = `scaleX(${kalanOran})`;
    $('hesap_kota').textContent = bilgi.token_kalan > 0
      ? `Bugün ≈ ${sayi(bilgi.tahmini_cevap)} cevap hakkın var · ${sayi(bilgi.token_kalan)} / ${sayi(bilgi.token_toplam)} token`
      : `Bugünkü hakkın doldu · ${saatBicimi(bilgi.yenilenme)} yenilenir`;
  }
  const tur = bilgi.giris?.tur;
  $('hesap_giris').textContent = tur === 'google' ? 'Google hesabınla giriş yapıyorsun.' : tur === 'eposta' ? 'E-posta ve şifrenle giriş yapıyorsun.' : 'Davet koduyla giriş yapıyorsun.';
  $('hesap_bagla').hidden = !!tur;
  const dogru = !!bilgi.yas?.dogrulandi;
  $('hesap_yas_metin').textContent = dogru ? 'Yaş: 18+ doğrulandı' : 'Yaş: doğrulanmadı.';
  $('hesap_yas').toggleAttribute('data-dogrulandi', dogru);
  $('hesap_yas_dogrula').hidden = dogru;
}

// ---------------------------------------------------------------- Hesabımı sil (yeniden kimlik kanıtı: şifre / Google / onay)
/** Silindikten sonra bu cihazdaki her şey (sohbetler, tercihler) temizlenir ve baştan açılır. */
export function hesapSilindi() {
  try { localStorage.clear(); sessionStorage.clear(); } catch { /* sorun değil */ }
  history.replaceState(null, '', '/#silindi');
  location.reload();   // yalnız # değişirse sayfa yenilenmez
}
function hesapSilKur() {
  const ac = $('hesap_sil_ac');
  const form = $('hesap_sil');
  if (!ac || !form) return;
  const ileti = (m) => { $('hesap_sil_ileti').textContent = m || ''; $('hesap_sil_ileti').hidden = !m; };
  ac.addEventListener('click', () => {
    const acik = form.hidden;
    form.hidden = !acik;
    ac.setAttribute('aria-expanded', String(acik));
    ileti('');
    const tur = bilgi?.giris?.tur;
    $('hesap_sil_alanlar').hidden = tur !== 'eposta';
    $('hesap_sil_dugme').textContent = tur === 'google' ? 'Google ile doğrula ve sil' : 'Hesabımı kalıcı olarak sil';
    if (acik) (tur === 'eposta' ? $('hesap_sil_eposta') : $('hesap_sil_dugme')).focus({ preventScroll: false });
  });
  const sil = () => {
    const tur = bilgi?.giris?.tur;
    if (tur === 'google') { googleBasla('sil'); return; }
    const govde = tur === 'eposta' ? { eposta: $('hesap_sil_eposta').value.trim(), parola: $('hesap_sil_parola').value } : { onay: true };
    if (tur === 'eposta' && (!govde.eposta || !govde.parola)) { ileti('E-postanı ve şifreni yaz.'); return; }
    dugmeyleYap($('hesap_sil_dugme'), async () => {
      try { await api.hesabiSil(govde); hesapSilindi(); } catch (h) { ileti(h?.message || 'Silinemedi. Biraz sonra yeniden dene.'); }
    });
  };
  $('hesap_sil_dugme').addEventListener('click', sil);
  form.addEventListener('keydown', (o) => { if (o.key === 'Enter' && o.target.tagName === 'INPUT') { o.preventDefault(); sil(); } });
}

// ---------------------------------------------------------------- Oturum açık cihazlar (kod = hesap anahtarı, en çok 3 cihaz)
const gunAd = (sn) => {
  const fark = Date.now() / 1000 - sn;
  if (fark < 3600) return 'şimdi';
  if (fark < 86400) return 'bugün';
  if (fark < 2 * 86400) return 'dün';
  return new Date(sn * 1000).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long' });
};
async function cihazlariYukle() {
  const kutu = $('cihaz_kutu');
  if (!kutu || !bilgi) return;
  let v;
  try { v = await api.cihazlar(); } catch { kutu.hidden = true; return; }
  kutu.hidden = false;
  $('cihaz_listesi').replaceChildren(...v.cihazlar.map((c) => {
    const sag = c.bu_cihaz ? el('span', { class: 'cihaz-bu' }, 'Bu cihaz') : el('button', { type: 'button', class: 'metin-dugme' }, 'Çıkış yaptır');
    if (!c.bu_cihaz) {
      sag.addEventListener('click', async () => {
        sag.disabled = true;
        try { await api.cihazCikar(c.id); } catch { /* listeyi yine de tazele */ }
        cihazlariYukle();
      });
    }
    return el('li', { class: 'cihaz' }, el('span', { class: 'cihaz-ad' }, el('strong', {}, c.cihaz), el('small', {}, `son kullanım: ${gunAd(c.son_kullanim)}`)), sag);
  }));
  $('cihaz_ipucu').textContent = v.kodla_giris
    ? `Davet kodun hesabının anahtarıdır: aynı kodla en çok ${v.sinir} cihazda oturum açık kalabilir (${v.cihazlar.length}/${v.sinir}). Daha fazlasında en uzun süredir kullanılmayan cihazın oturumu kapanır. Kodunu kimseyle paylaşma.`
    : 'Bu hesap bir grup davetiyle açıldı; başka cihazdan girmek için yöneticiden kişisel kod iste.';
}

// ---------------------------------------------------------------- Giriş ekranı (products/kapi/kimlik.py)
// Google (tam sayfa yönlendirme, dönüş /giris/google), e-posta + şifre (sunucu Firebase'e iletir), beta için davet kodu.
// Oturum açıkken aynı ekran "Hesabını bağla" olur: giriş başarılı olunca sunucu bu hesabı Google/e-postaya bağlar.
let logoKuruldu = false;
let girisBagla = false;
let sonGiris = { eposta: '', parola: '' };   // doğrulama postası adımı için; yalnız bellekte, giriş bitince silinir
const girisMod = () => document.querySelector('input[name="giris_mod"]:checked')?.value || 'giris';
const rastgele = () => [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, '0')).join('');

function girisIleti(m, tur = 'hata') {
  const i = $('giris_ileti');
  i.textContent = m || '';
  i.hidden = !m;
  i.dataset.tur = tur;
}
function girisSalla() {
  const kart = $('giris_kart');
  kart.classList.remove('salla'); void kart.offsetWidth; kart.classList.add('salla');
}
let adimGeri = null;   // Android geri tuşu: alt adımdan (e-posta / davet / şifre) ana giriş adımına
function adimGoster(ad) {
  adimGeri?.bitir();
  adimGeri = ad !== 'ana' ? geriyleKapat(() => { adimGeri = null; adimGoster('ana'); }) : null;
  const kart = $('giris_kart');
  kart.dataset.adim = ad;
  kart.querySelectorAll('.giris-adim').forEach((a) => { a.hidden = a.dataset.adim !== ad; });
  $('giris_geri').hidden = ad === 'ana';
  $('giris_davet_ac').hidden = ad !== 'ana' || girisBagla;
  girisIleti('');
  if (ad === 'davet') setTimeout(() => $('giris_kod').focus(), 60);
}
function modYaz() {
  const kayit = girisMod() === 'kayit';
  $('giris_eposta_dugme').textContent = kayit ? 'Hesap oluştur' : 'Giriş yap';
  $('giris_parola').autocomplete = kayit ? 'new-password' : 'current-password';
  $('giris_parola_ipucu').hidden = !kayit;
  $('giris_sifre_unuttum').hidden = kayit;
}
let sifreKodu = null;   // şifre yenileme bağlantısından gelen tek kullanımlık kod (yalnız bellekte)
let bekleyenIleti = null;   // giriş ekranı açılınca gösterilecek bilgi ([metin, tür])
function girisGoster({ bagla = false } = {}) {
  const g = $('giris');
  if (!g) return;
  girisBagla = bagla;
  $('giris_kart').toggleAttribute('data-bagla', bagla);
  $('giris_baslik').textContent = bagla ? 'Hesabını bağla' : 'Kaan’a hoş geldin';
  $('giris_aciklama').textContent = bagla
    ? 'Davet kodun yerine Google ya da e-postayla girebilmek için hesabını bağla. Sohbetlerin, hakların ve ayarların aynı kalır.'
    : 'Devam etmek için giriş yap ya da hesap oluştur.';
  $('giris_vazgec').hidden = !bagla;
  adimGoster('ana');
  modYaz();
  if (sifreKodu) {
    $('giris_baslik').textContent = 'Şifreni yenile';
    $('giris_aciklama').textContent = 'Kaan hesabın için yeni bir şifre belirle.';
    adimGoster('sifre');
    setTimeout(() => $('giris_yeni_parola').focus(), 300);
  }
  if (bekleyenIleti) { girisIleti(...bekleyenIleti); bekleyenIleti = null; }
  if (!g.hidden) return;
  if (!logoKuruldu) { $('giris_logo').append(kaanYazisi({ durum: 'gir', kayma: true })); logoKuruldu = true; }
  g.hidden = false;
  $('uygulama').inert = true;
}
function girisGizle() {
  adimGeri?.bitir();
  adimGeri = null;
  const g = $('giris');
  if (!g || g.hidden) return;
  g.classList.add('kapaniyor');
  setTimeout(() => { g.hidden = true; g.classList.remove('kapaniyor'); $('uygulama').inert = !$('yas').hidden; }, azHareket() ? 0 : 420);
}

async function girisTamam() {
  $('giris_parola').value = '';
  sonGiris = { eposta: '', parola: '' };
  girisBagla = false;
  await oturumYukle();
  girisGizle();
}

async function dugmeyleYap(dugme, is) {
  dugme.disabled = true;
  dugme.setAttribute('aria-busy', 'true');
  try { await is(); } finally { dugme.disabled = false; dugme.removeAttribute('aria-busy'); }
}

function postaAdimi(eposta, parola) {
  sonGiris = { eposta, parola };
  $('giris_posta_adres').textContent = eposta;
  adimGoster('posta');
}

async function epostaGonder(o) {
  o.preventDefault();
  const eposta = $('giris_eposta').value.trim();
  const parola = $('giris_parola').value;
  const yeni = girisMod() === 'kayit';
  if (!eposta) { girisIleti('E-posta adresini yaz.'); $('giris_eposta').focus(); return; }
  if (!parola) { girisIleti('Şifreni yaz.'); $('giris_parola').focus(); return; }
  if (yeni && parola.length < 8) { girisIleti('Şifre en az 8 karakter olmalı.'); $('giris_parola').focus(); return; }
  girisIleti('');
  await dugmeyleYap($('giris_eposta_dugme'), async () => {
    try {
      const c = await api.epostaIleGir(eposta, parola, yeni);
      if (c.dogrulama) { postaAdimi(eposta, parola); return; }
      await girisTamam();
    } catch (h) {
      if (h?.kod === 'eposta_dogrulanmadi') { postaAdimi(eposta, parola); girisIleti(h.message, 'bilgi'); return; }
      if (h?.kod === 'eposta_kayitli') { document.querySelector('input[name="giris_mod"][value="giris"]').checked = true; modYaz(); }
      girisIleti(h?.message || 'Giriş yapılamadı.');
      girisSalla();
    }
  });
}

function googleBasla(amac) {
  const durum = rastgele();
  try { sessionStorage.setItem('kaan.google', JSON.stringify({ durum, bagla: girisBagla, sil: amac === 'sil' })); } catch { /* dönüşte doğrulanamaz, kullanıcı yeniden dener */ }
  const p = new URLSearchParams({
    client_id: GOOGLE_ISTEMCI, redirect_uri: GOOGLE_DONUS, response_type: 'id_token', scope: 'openid email profile',
    nonce: rastgele(), state: durum, prompt: 'select_account',
  });
  location.href = `https://accounts.google.com/o/oauth2/v2/auth?${p}`;
}

function girisBaslat() {
  $('giris_google').addEventListener('click', () => googleBasla());
  $('giris_eposta_form').addEventListener('submit', epostaGonder);
  document.querySelectorAll('input[name="giris_mod"]').forEach((r) => r.addEventListener('change', () => { modYaz(); girisIleti(''); }));
  $('giris_parola_goster').addEventListener('click', (o) => {
    const goster = $('giris_parola').type === 'password';
    $('giris_parola').type = goster ? 'text' : 'password';
    o.currentTarget.setAttribute('aria-pressed', String(goster));
    o.currentTarget.setAttribute('aria-label', goster ? 'Şifreyi gizle' : 'Şifreyi göster');
  });
  $('giris_sifre_unuttum').addEventListener('click', (o) => dugmeyleYap(o.currentTarget, async () => {
    const eposta = $('giris_eposta').value.trim();
    if (!eposta) { girisIleti('Önce e-posta adresini yaz.'); $('giris_eposta').focus(); return; }
    try { await api.sifreSifirla(eposta); girisIleti('Bu adres kayıtlıysa şifre sıfırlama bağlantısı gönderdik. Gelen kutuna bak.', 'bilgi'); } catch (h) { girisIleti(h?.message || 'Gönderilemedi.'); }
  }));
  $('giris_posta_tamam').addEventListener('click', (o) => dugmeyleYap(o.currentTarget, async () => {
    if (!sonGiris.parola) { adimGoster('ana'); return; }
    try { await api.epostaIleGir(sonGiris.eposta, sonGiris.parola); await girisTamam(); } catch (h) {
      girisIleti(h?.kod === 'eposta_dogrulanmadi' ? 'Henüz doğrulanmamış görünüyor. Postadaki bağlantıya dokundun mu? Gelmediyse yeniden gönder.' : (h?.message || 'Giriş yapılamadı.'));
      girisSalla();
    }
  }));
  $('giris_posta_yeniden').addEventListener('click', (o) => dugmeyleYap(o.currentTarget, async () => {
    if (!sonGiris.parola) { adimGoster('ana'); return; }
    try { const y = await api.dogrulamaYeniden(sonGiris.eposta, sonGiris.parola); girisIleti(y?.zaten ? 'Adresin zaten doğrulanmış; giriş yapabilirsin.' : 'Postayı yeniden gönderdik (alfabe@example.com). Gereksiz klasörüne de bak.', 'bilgi'); } catch (h) { girisIleti(h?.message || 'Gönderilemedi.'); }
  }));
  $('giris_davet_ac').addEventListener('click', () => adimGoster('davet'));
  $('giris_davetsiz')?.addEventListener('click', () => {
    adimGoster('ana');
    const r = document.querySelector('input[name="giris_mod"][value="kayit"]');
    if (r) { r.checked = true; modYaz(); }
  });
  $('giris_geri').addEventListener('click', () => adimGoster('ana'));
  $('giris_vazgec').addEventListener('click', () => { girisBagla = false; girisGizle(); });
  $('hesap_bagla')?.addEventListener('click', () => { document.getElementById('ayarlar')?.close(); girisGoster({ bagla: true }); });
  if (location.hash === '#bagli=google') history.replaceState(null, '', location.pathname + location.search);
  // Doğrulama postasındaki bağlantı: /#dogrula=JETON (kapı kendi postamızdan gönderir; jeton adreste/geçmişte kalmaz)
  if (location.hash.startsWith('#dogrula=')) {
    const jeton = decodeURIComponent(location.hash.slice(9));
    history.replaceState(null, '', location.pathname + location.search);
    api.epostaOnayla(jeton).then(
      () => { bekleyenIleti = ['E-postan doğrulandı. Şimdi giriş yapabilirsin.', 'bilgi']; },
      (h) => { bekleyenIleti = [h?.message || 'Bağlantı doğrulanamadı.', 'hata']; },
    ).finally(() => { if (!$('giris').hidden && bekleyenIleti) { girisIleti(...bekleyenIleti); bekleyenIleti = null; } });
  }
  // Şifre yenileme postasındaki bağlantı: /#sifre=KOD → giriş ekranında "yeni şifre" adımı
  if (location.hash.startsWith('#sifre=')) {
    sifreKodu = decodeURIComponent(location.hash.slice(7));
    history.replaceState(null, '', location.pathname + location.search);
  }
  $('giris_sifre_form').addEventListener('submit', (o) => {
    o.preventDefault();
    const parola = $('giris_yeni_parola').value;
    if (parola.length < 8) { girisIleti('Şifre en az 8 karakter olmalı.'); return; }
    dugmeyleYap($('giris_sifre_kaydet'), async () => {
      try {
        await api.sifreYenile(sifreKodu, parola);
        sifreKodu = null;
        $('giris_yeni_parola').value = '';
        girisGoster();
        girisIleti('Şifren yenilendi. Yeni şifrenle giriş yapabilirsin.', 'bilgi');
      } catch (h) { girisIleti(h?.message || 'Şifre kaydedilemedi.'); }
    });
  });
  if (location.hash === '#silindi') {
    history.replaceState(null, '', location.pathname + location.search);
    bekleyenIleti = ['Hesabın ve verilerin silindi. Görüşmek üzere.', 'bilgi'];
  }
}

// ---------------------------------------------------------------- Yaş doğrulaması (products/kapi/yas.py)
// Süzgeç 18 altı ifadesi görünce sunucu "gerekli" der; doğrulanmamış herkes Ayarlar → Hesap'tan kendiliğinden de doğrulayabilir.
// Kullanıcı açık rıza verip kameraya bakar ve sunucunun istediği hareketleri yapar. Kareler küçük JPEG olarak sırayla gönderilir,
// sunucuda anlık işlenir ve saklanmaz. Görünüm: Face ID kaydı gibi 60 çizgilik halka; (adım + o adımdaki ilerleme) / adım sayısı
// kadar dolar, dönülecek taraftaki çizgiler parlar, daire başın döndüğü yöne hafifçe eğilir, her adımda halkadan dalga yayılır.
const YAS_ACIKLAMA = 'Kaan 18 yaşından büyükler için. Yazdıklarından küçük olabileceğini düşündük. Kameraya bakıp başını söylenen yöne çevirmen yeterli; yaklaşık 10 saniye sürer.';
const YAS_GONULLU = 'Kameraya bakıp başını söylenen yöne çevir; yaklaşık 10 saniye sürer. 18 yaşından büyük olduğun doğrulanırsa hesabına “18+” etiketi eklenir.';
const CIZGI = 60;
const HEDEF = { yukari: 0, sag: 15, sol: 45 };   // dönülecek yönün halkadaki yeri (çizgi sırası; 0 = tepe, saat yönünde)
const EGIM = { sol: [0, -1], sag: [0, 1], yukari: [1, 0] };   // [rotateX, rotateY] yönü
let yasAkis = null;      // açık kamera akışı
let yasCalisiyor = false;
let yasGonullu = false;  // Ayarlar'dan kendi isteğiyle açıldı (kapatılabilir)
const titret = (d) => { try { navigator.vibrate?.(d); } catch { /* desteklenmiyor */ } };
function yasIleti(m) { $('yas_ileti').textContent = m || ''; $('yas_ileti').hidden = !m; }
function halka(durum) { $('yas_halka').dataset.durum = durum; }
const cizgiler = () => $('yas_cizgiler').querySelectorAll('line');
function ilerlemeYaz(oran) {
  const n = Math.round(Math.max(0, Math.min(1, oran)) * CIZGI);
  cizgiler().forEach((l, i) => l.toggleAttribute('data-dolu', i < n));
}
function hedefYaz(yon) {
  const h = HEDEF[yon];
  cizgiler().forEach((l, i) => {
    const uzak = h === undefined ? CIZGI : Math.min(Math.abs(i - h), CIZGI - Math.abs(i - h));
    l.toggleAttribute('data-hedef', uzak <= 7);
  });
}
function egimYaz(yon, oran) {
  const [x, y] = EGIM[yon] || [0, 0];
  const o = Math.max(0, Math.min(1, oran || 0));
  $('yas_halka').style.setProperty('--egim-x', `${x * o * 14}deg`);
  $('yas_halka').style.setProperty('--egim-y', `${y * o * 18}deg`);
}
function dalga() {
  const h = $('yas_halka');
  h.removeAttribute('data-dalga'); void h.offsetWidth; h.setAttribute('data-dalga', '');
}
function adimlarYaz(n, simdi) {
  const ol = $('yas_adimlar');
  if (ol.childElementCount !== n) ol.replaceChildren(...Array.from({ length: n }, () => el('li', {})));
  [...ol.children].forEach((li, i) => { li.toggleAttribute('data-tamam', i < simdi); li.toggleAttribute('data-simdi', i === simdi); });
}
function cizgileriKur() {
  const svg = $('yas_cizgiler');
  if (svg.childElementCount) return;
  for (let i = 0; i < CIZGI; i += 1) {
    // Dikey çizgi döndürülmüş grupta: CSS scaleY her çizgiyi merkezden dışa doğru uzatır (tepeden başlar, saat yönünde dolar)
    const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    g.setAttribute('transform', `rotate(${(i * 360) / CIZGI} 100 100)`);
    const l = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    l.setAttribute('x1', '100'); l.setAttribute('y1', '1'); l.setAttribute('x2', '100'); l.setAttribute('y2', '8');
    l.style.setProperty('--i', String(i));
    g.append(l);
    svg.append(g);
  }
}
let komutSayac = 0;
function komutYaz(m) {
  const k = $('yas_komut');
  if (k.dataset.metin === m) return;
  k.dataset.metin = m;
  const n = ++komutSayac;
  if (azHareket()) { k.textContent = m; return; }
  k.setAttribute('data-degisiyor', '');
  setTimeout(() => { if (n !== komutSayac) return; k.textContent = m; k.removeAttribute('data-degisiyor'); }, 180);
}
function okYaz(yon) {
  const o = $('yas_ok');
  if (['sol', 'sag', 'yukari'].includes(yon)) o.dataset.yon = yon; else delete o.dataset.yon;
}
function kameraKapat() {
  yasCalisiyor = false;
  yasAkis?.getTracks().forEach((t) => t.stop());
  yasAkis = null;
  $('yas_video').srcObject = null;
  $('yas_halka').removeAttribute('data-kamera');
  $('yas_halka').removeAttribute('data-tarama');
}
function yasGoster() {
  kameraKapat();
  cizgileriKur();
  ilerlemeYaz(0);
  hedefYaz(null);
  egimYaz(null);
  halka('bekle');
  okYaz(null);
  komutYaz('');
  $('yas_adimlar').replaceChildren();
  $('yas_baslik').textContent = yasGonullu ? 'Yaşını doğrula' : 'Kısa bir yaş doğrulaması';
  $('yas_aciklama').textContent = yasGonullu ? YAS_GONULLU : YAS_ACIKLAMA;
  $('yas_aciklama').hidden = false;
  $('yas_giris').hidden = false;
  $('yas_basla').textContent = 'Kamerayı aç';
  $('yas_kapat').hidden = !yasGonullu;
  yasIleti('');
  if ($('yas').hidden) {   // açılış: çizgiler sırayla belirir (CSS yas-gir)
    $('yas').hidden = false;
    $('yas_halka').setAttribute('data-acilis', '');
    setTimeout(() => $('yas_halka').removeAttribute('data-acilis'), 1400);
  }
  $('uygulama').inert = true;
}
function yasGizle() {
  kameraKapat();
  if ($('yas').hidden) return;
  $('yas').hidden = true;
  $('uygulama').inert = !$('giris').hidden;
}
async function yasBaslat() {
  yasIleti('');
  if (!$('yas_riza').checked) { yasIleti('Devam etmek için onay anahtarını aç.'); $('yas_riza').focus(); return; }
  if (!navigator.mediaDevices?.getUserMedia) { yasIleti('Bu tarayıcı kamerayı desteklemiyor. Telefonundan ya da güncel bir tarayıcıdan dene.'); return; }
  const dugme = $('yas_basla');
  dugme.disabled = true;
  dugme.textContent = 'Hazırlanıyor…';
  let o;
  try {
    // Kamera önce: izin penceresi beklerken sunucudaki süre işlemesin
    yasAkis = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } }, audio: false });
    o = await api.yasBaslat();
  } catch (h) {
    kameraKapat();
    dugme.disabled = false;
    dugme.textContent = 'Kamerayı aç';
    yasIleti(h?.name === 'NotAllowedError' ? 'Kamera izni verilmedi. Tarayıcının adres çubuğundaki kamera simgesinden izin verip yeniden dene.'
      : h?.name === 'NotFoundError' ? 'Kamera bulunamadı. Kamerası olan bir cihazdan dene.'
        : h?.name === 'NotReadableError' ? 'Kamera başka bir uygulamada açık. O uygulamayı kapatıp yeniden dene.'
          : (h?.message || 'Başlatılamadı. Biraz sonra yeniden dene.'));
    return;
  }
  dugme.disabled = false;
  const video = $('yas_video');
  video.srcObject = yasAkis;
  try { await video.play(); } catch { /* autoplay: sessiz video genelde kendiliğinden başlar */ }
  await new Promise((r) => { if (video.readyState >= 2) r(); else video.addEventListener('loadeddata', r, { once: true }); });
  $('yas_giris').hidden = true;
  $('yas_aciklama').hidden = true;
  $('yas_halka').setAttribute('data-kamera', '');
  halka('yuzsuz');
  komutYaz(o.adimlar[0].metin);
  adimlarYaz(o.adimlar.length, 0);
  const tuval = document.createElement('canvas');
  let oncekiAdim = 0;
  yasCalisiyor = true;
  while (yasCalisiyor) {
    const bas = performance.now();
    const olcek = Math.min(1, 480 / (video.videoWidth || 480));
    tuval.width = Math.round((video.videoWidth || 480) * olcek);
    tuval.height = Math.round((video.videoHeight || 360) * olcek);
    tuval.getContext('2d').drawImage(video, 0, 0, tuval.width, tuval.height);
    const kare = await new Promise((r) => tuval.toBlob(r, 'image/jpeg', 0.8));
    if (!yasCalisiyor) break;
    let c;
    try { c = await api.yasKare(o.oturum, kare); } catch (h) { yasGoster(); yasIleti(h?.message || 'Bağlantı koptu. Yeniden dene.'); return; }
    if (!yasCalisiyor) break;
    if (c.bitti) { yasBitti(c, o); return; }
    if (c.adim > oncekiAdim) { titret(12); dalga(); oncekiAdim = c.adim; }
    const adim = o.adimlar[c.adim];
    halka(c.yuz ? 'yuz' : 'yuzsuz');
    $('yas_halka').toggleAttribute('data-tarama', c.yuz && adim?.kod === 'duz');
    ilerlemeYaz((c.adim + (c.oran || 0)) / o.adimlar.length);
    adimlarYaz(o.adimlar.length, c.adim);
    okYaz(c.yuz ? adim?.kod : null);
    hedefYaz(c.yuz ? adim?.kod : null);
    egimYaz(c.yuz ? adim?.kod : null, c.oran);
    komutYaz(c.ipucu || adim?.metin || '');
    await new Promise((r) => setTimeout(r, Math.max(0, 200 - (performance.now() - bas))));
  }
}
function yasBitti(c, o) {
  const basarili = c.sonuc === 'dogrulandi';
  kameraKapat();
  okYaz(null);
  hedefYaz(null);
  egimYaz(null);
  if (basarili) {
    ilerlemeYaz(1);
    adimlarYaz(o.adimlar.length, o.adimlar.length);
    halka('tamam');
    titret([10, 60, 24]);
    komutYaz('Doğrulandı');
    $('yas_baslik').textContent = 'Teşekkürler';
    $('yas_kapat').hidden = true;
    setTimeout(() => { yasGonullu = false; oturumYukle(); }, 2300);
    return;
  }
  ilerlemeYaz((c.adim ?? 0) / o.adimlar.length);
  halka('hata');
  titret([30, 40, 30]);
  komutYaz(c.ipucu === 'Süre doldu.' ? 'Süre doldu' : 'Doğrulanamadı');
  setTimeout(() => {
    yasGoster();
    yasIleti(c.ipucu === 'Süre doldu.' ? 'Hareketleri tamamlamadan süre doldu. Yüzün dairenin içindeyken başını biraz daha belirgin çevirerek yeniden dene.'
      : c.kalan_deneme > 0
        ? `Yüzünden 18 yaşından büyük olduğunu doğrulayamadık. Işığın iyi olduğu bir yerde, yüzün dairenin içini dolduracak şekilde yeniden dene (bugün ${c.kalan_deneme} hakkın kaldı).`
        : 'Yüzünden 18 yaşından büyük olduğunu doğrulayamadık ve bugünkü hakkın doldu. Yarın yeniden deneyebilirsin.');
    $('yas_basla').textContent = 'Yeniden dene';
  }, 1100);
}
/** Ayarlar → Hesap: doğrulanmamış kullanıcı kendi isteğiyle doğrulama açar */
export function yasGonulluAc() {
  document.getElementById('ayarlar')?.close();
  yasGonullu = true;
  yasGoster();
}
function yasEkraniBaslat() {
  $('yas_basla').addEventListener('click', yasBaslat);
  $('yas_kapat').addEventListener('click', () => { yasGonullu = false; yasGizle(); });
  $('hesap_yas_dogrula')?.addEventListener('click', yasGonulluAc);
  document.addEventListener('visibilitychange', () => { if (document.hidden && yasCalisiyor) { yasGoster(); yasIleti('Sekmeden çıkınca kamera kapandı. Yeniden başlat.'); } });
}

async function girisYap(kod) {
  const ileti = $('giris_ileti');
  const dugme = $('giris_dugme');
  ileti.hidden = true;
  dugme.disabled = true;
  try {
    await api.davetleGir(kod);
    await oturumYukle();
    return true;
  } catch (h) {
    ileti.textContent = h?.message || 'Giriş yapılamadı.';
    ileti.hidden = false;
    const kart = $('giris').querySelector('.giris-kart');
    kart.classList.remove('salla'); void kart.offsetWidth; kart.classList.add('salla');
    return false;
  } finally {
    dugme.disabled = false;
  }
}

export function oturumBaslat() {
  halkaBaslat();
  yasEkraniBaslat();
  girisBaslat();
  $('giris_form').addEventListener('submit', (o) => {
    o.preventDefault();
    const kod = $('giris_kod').value.trim();
    if (!kod) { $('giris_ileti').textContent = 'Davet kodunu yaz.'; $('giris_ileti').hidden = false; return; }
    girisYap(kod);
  });
  // Ayarlar açılınca cihaz listesini tazele (her cevaptan sonra değil: gereksiz istek olmasın)
  const ayarlarPenceresi = document.getElementById('ayarlar');
  if (ayarlarPenceresi) new MutationObserver(() => { if (ayarlarPenceresi.open) cihazlariYukle(); }).observe(ayarlarPenceresi, { attributes: true, attributeFilter: ['open'] });
  hesapSilKur();
  $('hesap_cikis')?.addEventListener('click', async () => {
    try { await api.cikisYap(); } catch { /* yine de yerelde çık */ }
    bilgi = null;
    document.getElementById('ayarlar')?.close();
    girisGerekli = true;
    girisGoster();
    yay();
  });
  // Davet bağlantısı: ?davet=KOD → otomatik giriş, sonra adresten kaldır
  const adres = new URL(location.href);
  const kod = adres.searchParams.get('davet');
  if (kod) {
    adres.searchParams.delete('davet');
    history.replaceState(null, '', adres.pathname + adres.search + adres.hash);
    api.davetleGir(kod).then(() => oturumYukle(), () => { oturumYukle().then(() => { $('giris_kod').value = kod; girisYap(kod); }); });
  } else {
    oturumYukle();
  }
}

export const girisGerekliMi = () => girisGerekli;
