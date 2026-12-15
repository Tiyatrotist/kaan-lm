// Beta başvuru sayfası: form → doğrulama postası; ?dogrula=JETON ile gelinirse adresi doğrular.
// Sunucu: products/kapi/basvuru.py. Kullanıcı girdileri yalnızca textContent ile yazılır.
import * as api from '../js/api.js?v=20261207174954';
import { kaanYazisi } from '../js/gorunum.js?v=20261207174954';

const $ = (id) => document.getElementById(id);

function sonucGoster({ baslik, metin, hata = false, bekle = false, yeniden = false }) {
  $('b_form_bolum').hidden = true;
  const s = $('b_sonuc');
  s.hidden = false;
  s.toggleAttribute('data-hata', hata);
  s.toggleAttribute('data-bekle', bekle);
  $('b_sonuc_baslik').textContent = baslik;
  $('b_sonuc_metin').textContent = metin;
  $('b_yeniden').hidden = !yeniden;
}

function iletiYaz(metin) {
  const p = $('b_ileti');
  p.textContent = metin;
  p.hidden = !metin;
}

async function gonder(e) {
  e.preventDefault();
  iletiYaz('');
  const eposta = $('b_eposta').value.trim();
  if (!eposta || !$('b_eposta').checkValidity()) { iletiYaz('Geçerli bir e-posta adresi yaz.'); $('b_eposta').focus(); return; }
  if (!$('b_riza').checked) { iletiYaz('Devam etmek için onay kutusunu işaretle.'); $('b_riza').focus(); return; }
  const d = $('b_dugme');
  d.disabled = true;
  d.textContent = 'Gönderiliyor…';
  try {
    await api.basvur({
      ad: $('b_ad').value.trim(), eposta, neden: $('b_neden').value.trim(), riza: true, web_sitesi: $('b_web').value,
    });
    sonucGoster({
      baslik: 'E-postanı kontrol et',
      metin: `${eposta} adresine bir doğrulama bağlantısı gönderdik. Bağlantıya tıklayınca başvurun bize ulaşır. Birkaç dakika içinde gelmezse spam klasörüne bak.`,
    });
  } catch (h) {
    iletiYaz(h?.message || 'Bir sorun oluştu. Biraz sonra tekrar dene.');
    d.disabled = false;
    d.textContent = 'Başvur';
  }
}

async function dogrula(jeton) {
  history.replaceState(null, '', '/basvuru/'); // jeton adres çubuğunda/geçmişte kalmasın
  sonucGoster({ baslik: 'Adresin doğrulanıyor…', metin: 'Bir saniye.', bekle: true });
  try {
    const c = await api.basvuruDogrula(jeton);
    if (c.durum === 'onaylandi') {
      sonucGoster({ baslik: 'Başvurun zaten onaylandı', metin: 'Davet kodun e-postana gönderildi. Postadaki “Kaan’ı aç” düğmesiyle giriş yapabilirsin.' });
    } else {
      sonucGoster({ baslik: 'Başvurun alındı', metin: 'Adresin doğrulandı. Başvurunu okuyup kontenjan açıldıkça davet kodunu e-postana göndereceğiz. Teşekkürler!' });
    }
  } catch (h) {
    sonucGoster({ baslik: 'Bağlantı çalışmadı', metin: h?.message || 'Bağlantı geçersiz ya da süresi dolmuş.', hata: true, yeniden: true });
  }
}

$('b_logo').append(kaanYazisi({ durum: 'gir', kayma: false }));
$('b_form').addEventListener('submit', gonder);
const jeton = new URLSearchParams(location.search).get('dogrula');
if (jeton) dogrula(jeton);
else {
  // Herkese açık kayıt varken başvuru formu yerine doğrudan kayda yönlendir (eski bağlantılar için)
  api.basvuruDurum().then((d) => {
    if (!d?.acik_kayit) return;
    sonucGoster({ baslik: 'Artık başvuru gerekmiyor', metin: 'Kaan herkese açık. Google ya da e-postayla hemen hesap oluşturabilirsin.' });
    $('b_kayit').hidden = false;
  }).catch(() => { /* form kalır */ });
}
