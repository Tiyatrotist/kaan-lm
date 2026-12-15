// Kaan API istemcisi: /v1/saglik, /v1/model, /v1/sohbet (akışlı). Başka yere istek atılmaz.
import { API_TABANI } from './sabitler.js?v=20261207174954';

export class ApiHatasi extends Error {
  constructor(kod, mesaj, durum = 0) {
    super(mesaj);
    this.kod = kod;
    this.durum = durum;
  }
}

async function hataOku(yanit) {
  try {
    const g = await yanit.json();
    if (g?.hata) { const e = new ApiHatasi(g.hata.kod, g.hata.mesaj, yanit.status); e.ayrinti = g.hata; return e; } // ayrinti: kota_doldu'da tur + yenilenme
  } catch { /* gövde JSON değil */ }
  return new ApiHatasi('sunucu_hatasi', 'Beklenmeyen bir sorun oluştu. Biraz sonra tekrar deneyin.', yanit.status);
}

async function getir(yol, sinyal) {
  const yanit = await fetch(`${API_TABANI}${yol}`, { cache: 'no-store', signal: sinyal });
  if (!yanit.ok) throw await hataOku(yanit);
  return yanit.json();
}

export const saglik = (sinyal) => getir('/saglik', sinyal);
export const modelBilgisi = (sinyal) => getir('/model', sinyal);

// ---- Beta kapısı (products/kapi): oturum ve kota
export const ben = (sinyal) => getir('/ben', sinyal);

async function gonderJson(yol, govde) {
  let yanit;
  try {
    yanit = await fetch(`${API_TABANI}${yol}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde || {}), cache: 'no-store',
    });
  } catch {
    throw new ApiHatasi('baglanti_koptu', 'Kaan\u2019a ulaşılamıyor. Biraz sonra tekrar deneyin.');
  }
  if (!yanit.ok) throw await hataOku(yanit);
  return yanit.json();
}
export const davetleGir = (kod) => gonderJson('/oturum/davet', { kod });
// Hesapla giriş (products/kapi/kimlik.py): şifre yalnız kendi sunucumuza gider, sunucu Firebase'e iletir
export const epostaIleGir = (eposta, parola, yeni = false) => gonderJson('/oturum/eposta', { eposta, parola, yeni });
export const dogrulamaYeniden = (eposta, parola) => gonderJson('/oturum/eposta/dogrulama', { eposta, parola });
export const sifreSifirla = (eposta) => gonderJson('/oturum/sifre', { eposta });
export const googleIleGir = (idToken) => gonderJson('/oturum/google', { id_token: idToken });
export const cikisYap = () => gonderJson('/oturum/cikis', {});
export const hesabiSil = (govde) => gonderJson('/oturum/sil', govde);
export const sifreYenile = (kod, parola) => gonderJson('/oturum/sifre/yeni', { kod, parola });
export const epostaOnayla = (jeton) => gonderJson('/oturum/eposta/onayla', { jeton });
export const cihazlar = () => istek('/oturum/cihazlar');
export const kullaniciAdiUygun = (ad) => istek(`/oturum/kullanici-adi?${new URLSearchParams({ ad })}`);
export const kullaniciAdiKaydet = (ad) => istek('/oturum/kullanici-adi', { yontem: 'POST', govde: { ad } });
export const cihazCikar = (id) => istek(`/oturum/cihaz/${encodeURIComponent(id)}`, { yontem: 'DELETE' });

// ---- Geri bildirim (products/GERI_BILDIRIM_SOZLESMESI.md): yalnızca kapıya gider, model API'sine değil
async function istek(yol, { yontem = 'GET', govde, sinyal } = {}) {
  let yanit;
  try {
    yanit = await fetch(`${API_TABANI}${yol}`, {
      method: yontem, cache: 'no-store', signal: sinyal,
      ...(govde !== undefined ? { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde) } : {}),
    });
  } catch {
    throw new ApiHatasi('baglanti_koptu', 'Kaan\u2019a ulaşılamıyor. Biraz sonra tekrar deneyin.');
  }
  if (!yanit.ok) throw await hataOku(yanit);
  return yanit.json();
}
// ---- Belge (products/BELGE_SOZLESMESI.md): metin tarayıcıda çıkarılır, parça parça gönderilir; dosyanın kendisi gitmez
export const belgeAc = (ad, metin, sinyal) => istek('/belge', { yontem: 'POST', govde: { ad, metin }, sinyal });
export const belgeEkle = (id, metin, sinyal) => istek(`/belge/${encodeURIComponent(id)}/ekle`, { yontem: 'POST', govde: { metin }, sinyal });
export const belgeHazir = (id, sinyal) => istek(`/belge/${encodeURIComponent(id)}/hazir`, { yontem: 'POST', govde: {}, sinyal });
export const belgeSil = (id, hizli = false) => hizli
  ? fetch(`${API_TABANI}/belge/${encodeURIComponent(id)}`, { method: 'DELETE', keepalive: true }).catch(() => {}) // sayfa kapanırken
  : istek(`/belge/${encodeURIComponent(id)}`, { yontem: 'DELETE' });
// ---- Abonelik planları (products/PREMIUM_SOZLESMESI.md): abonelik durumu, Dürüm Endeksi menüsü, Play jetonu doğrulama
export const abonelikDurum = () => istek('/abonelik/durum');
export const modeller = () => istek('/abonelik/modeller');
export const durumEndeksi = () => istek('/abonelik/durum-endeksi');
export const testSatinAl = (plan) => istek('/abonelik/test-satin-al', { yontem: 'POST', govde: { plan } });
export const playDogrula = (urunId, jeton) => istek('/abonelik/dogrula', { yontem: 'POST', govde: { urun_id: urunId, jeton } });
export const rizaKaydet = (degerlendirme, egitim) => istek('/riza', { yontem: 'POST', govde: { degerlendirme, egitim } });
export const paylas = (kayit) => istek('/paylas', { yontem: 'POST', govde: kayit });
export const paylasimlarim = () => istek('/paylas');
export const paylasimSil = (id) => istek(`/paylas/${encodeURIComponent(id)}`, { yontem: 'DELETE' });
export const paylasimlariSil = () => istek('/paylas', { yontem: 'DELETE' });
export const yonetimListe = (sorgu) => istek(`/yonetim/liste?${new URLSearchParams(sorgu)}`);
export const yonetimDegerlendir = (id, govde) => istek(`/yonetim/degerlendir/${encodeURIComponent(id)}`, { yontem: 'POST', govde });
export const yonetimOzet = () => istek('/yonetim/ozet');
export const yonetimOlcumler = () => istek('/yonetim/olcumler');
export const yonetimKullanicilar = () => istek('/yonetim/kullanicilar');
export const yonetimKullaniciGuncelle = (id, govde) => istek(`/yonetim/kullanici/${encodeURIComponent(id)}`, { yontem: 'POST', govde });
export const yonetimKullaniciSil = (id) => istek(`/yonetim/kullanici/${encodeURIComponent(id)}`, { yontem: 'DELETE' });
export const yonetimDavet = (govde) => istek('/yonetim/davet', { yontem: 'POST', govde });
export const yonetimDavetIptal = (ozet) => istek(`/yonetim/davet/${encodeURIComponent(ozet)}`, { yontem: 'DELETE' });
export const yonetimAyar = (govde) => istek('/yonetim/ayar', { yontem: 'POST', govde });
// Beta başvurusu (products/kapi/basvuru.py)
export const basvur = (govde) => istek('/basvuru', { yontem: 'POST', govde });
export const basvuruDurum = () => istek('/basvuru/durum');
export const basvuruDogrula = (jeton) => istek('/basvuru/dogrula', { yontem: 'POST', govde: { jeton } });
export const yonetimBasvurular = () => istek('/yonetim/basvurular');
export const yonetimBasvuruKarar = (id, karar, bildir = false) => istek(`/yonetim/basvuru/${encodeURIComponent(id)}`, { yontem: 'POST', govde: { karar, bildir } });
export const yonetimBasvuruKontenjan = (kontenjan) => istek('/yonetim/basvuru-kontenjan', { yontem: 'POST', govde: { kontenjan } });
export const yonetimBasvuruSil = (id) => istek(`/yonetim/basvuru/${encodeURIComponent(id)}`, { yontem: 'DELETE' });
// Yaş doğrulaması (products/kapi/yas.py): kareler yalnızca kapıya gider, sunucuda anlık işlenir ve saklanmaz
export const yasBaslat = () => istek('/yas/baslat', { yontem: 'POST', govde: { riza: true } });
export async function yasKare(oturum, kare) {
  let yanit;
  try {
    yanit = await fetch(`${API_TABANI}/yas/kare?o=${encodeURIComponent(oturum)}`, { method: 'POST', cache: 'no-store', headers: { 'Content-Type': 'image/jpeg' }, body: kare });
  } catch {
    throw new ApiHatasi('baglanti_koptu', 'Bağlantı koptu. Yeniden dene.');
  }
  if (!yanit.ok) throw await hataOku(yanit);
  return yanit.json();
}

/**
 * Akışlı sohbet. Olayları sırayla üretir: [{kaynaklar}] [{sira:N}… {sira:0}] {parca:"..."} ... {bitti:true, token_sayisi, sure_ms, bitis_nedeni}.
 * Akış içindeki {hata:{...}} olayı ApiHatasi olarak fırlatılır. Ağ kopması 'baglanti_koptu' olur.
 */
export async function* sohbetAkisi({ mesajlar, ayar, sinyal }) {
  let yanit;
  try {
    yanit = await fetch(`${API_TABANI}/sohbet`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ mesajlar, ...ayar, akis: true }),
      signal: sinyal,
    });
  } catch (h) {
    if (h?.name === 'AbortError') throw h;
    throw new ApiHatasi('baglanti_koptu', 'Kaan’a ulaşılamıyor. Kaan kapalı olabilir; birazdan tekrar deneyin.');
  }
  if (!yanit.ok) throw await hataOku(yanit);
  if (!yanit.body) throw new ApiHatasi('baglanti_koptu', 'Tarayıcı akışlı cevabı desteklemiyor.');
  if (yanit.headers.get('X-Kapi-Kirpildi') === '1') yield { kirpildi: true }; // kalan hak azdı: cevap kısaltıldı

  const okuyucu = yanit.body.getReader();
  const cozucu = new TextDecoder('utf-8');
  let tampon = '';
  try {
    for (;;) {
      let sonuc;
      try {
        sonuc = await okuyucu.read();
      } catch (h) {
        if (h?.name === 'AbortError') throw h;
        throw new ApiHatasi('baglanti_koptu', 'Bağlantı koptu.');
      }
      if (sonuc.done) break;
      tampon += cozucu.decode(sonuc.value, { stream: true }).replace(/\r\n/g, '\n');
      let i;
      while ((i = tampon.indexOf('\n\n')) >= 0) {
        const blok = tampon.slice(0, i);
        tampon = tampon.slice(i + 2);
        const veri = blok.split('\n').filter((s) => s.startsWith('data:')).map((s) => s.slice(5).replace(/^ /, '')).join('\n');
        if (!veri) continue;
        let olay;
        try { olay = JSON.parse(veri); } catch { continue; }
        if (olay.hata) throw new ApiHatasi(olay.hata.kod || 'uretim_hatasi', olay.hata.mesaj || 'Cevap üretilirken bir sorun oluştu.', 200);
        yield olay;
        if (olay.bitti) return;
      }
    }
  } finally {
    okuyucu.cancel().catch(() => {});
  }
}

// ---- Köprü (products/kapi/kopru.py): uygulamanın Dinle ekranı ↔ bu sayfa; sayfa yeniden yüklenmeden söz/cevap taşınır
export const kopruAc = () => istek('/kopru', { yontem: 'POST', govde: {} });
export const kopruYaz = (b, tur, metin = '') => istek(`/kopru/${encodeURIComponent(b)}/uygulama`, { yontem: 'POST', govde: { tur, metin } });
export const kopruOku = (b) => istek(`/kopru/${encodeURIComponent(b)}/site`);
