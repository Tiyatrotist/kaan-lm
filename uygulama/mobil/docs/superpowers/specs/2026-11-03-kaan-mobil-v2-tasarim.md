# Kaan Android Uygulaması — Tasarım Belgesi (v2: site eşitliği)

Tarih: 2026-11-03 · Yazan: mobil oturumu (mimar) · Onaylayan: kurucu · Durum: **sohbette onaylandı (2026-11-03), yazılı hali incelemede**

v1 belgesi (`2026-11-01-kaan-mobil-tasarim.md`) geçerliliğini korur; bu belge yalnız eklenenleri ve değişenleri söyler.
Çelişki olursa bu belge kazanır.

## 1. Amaç ve başarı ölçütü
Sitedeki (`products/arayuz/dist/`) her kullanıcı işlevi ve yönetim paneli Android uygulamasında da olsun; görünüş sitenin
kimliğini (taş, harfler, yazı tipleri, hareket) taşısın; ayrıca mobile özgü "Kaan'a sor" eklensin.

v2 başarılı sayılır, eğer:
- Sitedeki bütün sohbet, ayar, hesap, geri bildirim, başvuru, yaş doğrulama ve yönetim işlevleri uygulamada aynı uçlarla çalışıyorsa,
- Taşlı logo ve K simgesi sitedekiyle aynı tohumdan aynı deseni veriyorsa (aynı algoritma),
- v1'in tüm davranışları (ses, okuma, alt panel, çevrimdışı, erişilebilirlik) bozulmadan kalıyorsa,
- Eski (v1) tek sohbet güncellemeden sonra kaybolmadan listede duruyorsa.

## 2. Verilen kararlar (kullanıcıyla, 2026-11-03)
| Konu | Karar | Neden |
|---|---|---|
| Kapsam | Sitedeki her kullanıcı işlevi + yönetim paneli | Kullanıcı kararı |
| Yaş doğrulama | **Uygulama içinde**, ön kamera, sitedeki adımlar | Tarayıcıda ayrı giriş 3 cihaz hakkından birini harcar |
| Davet bağlantısı | `https://kaan.tiyatrotist.com.tr/?davet=KOD` ve `/basvuru/?dogrula=JETON` **uygulamayı açar** (Android App Links) | Tek dokunuşla giriş; site tarafı `assetlinks.json` tasarım oturumunca konur |
| Mobil fikir | **"Kaan'a sor"**: başka uygulamada seçilen metin (`ACTION_PROCESS_TEXT`) ya da paylaşılan metin (`ACTION_SEND text/plain`) yazı alanına düşer; **onaysız gönderilmez** | Türkçe dil modeline doğal kullanım |
| Yönetim | Uygulamaya gelir (4 sekme) | Kullanıcı kararı |
| Yönetimde tehlikeli işler | Gerçek onay penceresi (iki kez basma değil) | Dokunmatikte kayma riski |
| Dışarıda kalan | Klavye kısayolları; aile (Alfabe) marka sitesi; model seçici (sitede de yok); "Her sohbetin kendi taşı" (önerildi, seçilmedi); açılış logosunun boş ekran logosuna uçuşu (yerine solma) | Mobilde karşılığı yok / seçilmedi / maliyet |

## 3. Mimari değişiklikler
- **Sunucu değişmez.** Kullanılan yeni uçlar §4'te. Tek dış iş: sitenin kökünde `/.well-known/assetlinks.json` (içeriği
  `docs/assetlinks.json`'da hazırlanır; tasarım oturumu koyar, BLUEPRINT §7'ye istek notu düşülür). Dosya konana kadar
  bağlantılar tarayıcıda açılır; uygulamanın geri kalanı etkilenmez.
- **Yeni bağımlılık yalnız CameraX** (`camera-core`, `camera-camera2`, `camera-lifecycle`, `camera-view`; aynı sürüm).
  Gezinme kütüphanesi eklenmez: ekran yığını `AnaEtkinlik`'te basit bir durumla tutulur.
- **Yeni izin yalnız `CAMERA`**; yalnız yaş doğrulama ekranında, rıza kutusu işaretlenip "Kamerayı aç"a basılınca istenir.
- **Yerel depo:** tek `sohbet.json` → çoklu sohbet arşivi `sohbetler.json` (aynı atomik yazma, `.bozuk` kenara alma).
  İlk açılışta eski dosya tek sohbet olarak arşive taşınır, sonra silinir.
- `:mantik` (saf Kotlin, JUnit) büyür: taş motoru, logo geometrisi, sohbet arşivi, dışa aktarma, cevap ayarı, geri bildirim yükü,
  yaş akışı, yönetim modelleri/yardımcıları. Android'e bağlı her şey `:app`'te.

## 4. Sunucu sözleşmesi (eklenen kullanım)
Kaynak: `products/kapi/*.py`, `products/api/kaan_api.py`, `products/arayuz/dist/js/*.js`. Hata gövdesi her yerde `{"hata":{"kod","mesaj"}}`;
ekranda sunucunun Türkçe `mesaj`'ı gösterilir.

| Uç | Kullanım |
|---|---|
| `POST /v1/sohbet` | Artık sitedeki gibi: `mesajlar`, `akis:true`, sabit `top_k:50`, `top_p:0.95`, `tekrar_cezasi:1.15`, `en_fazla_token` (20–300, varsayılan 120), `sicaklik` yalnız kullanıcı sabitlediyse (0–1.5), `kaynakli:true` yalnız anahtar görünür ve açıksa. `model` gönderilmez |
| `GET /v1/model` | + `parametre_sayisi`, `baglam_uzunlugu`, `onerilen.sicaklik`, `ozellikler{kaynakli,niyet_yonlendirici,tekrar_yasagi}` |
| `GET /v1/saglik` | + `calisma_sn` (Model hakkında: açık kalma süresi) |
| `GET /v1/ben` | + `kullanici{id,ad,durum,rol}`, `riza{degerlendirme,egitim,onaylandi}`, `yas{durum,gerekli}`, `paylasim_sayisi` |
| `GET /v1/oturum/cihazlar`, `DELETE /v1/oturum/cihaz/{id}` | Cihaz listesi (en çok 3), "Çıkış yaptır" |
| `POST /v1/riza`, `POST/GET/DELETE /v1/paylas[/{id}]` | Geri bildirim (sözleşme: `products/GERI_BILDIRIM_SOZLESMESI.md`) |
| `POST /v1/basvuru`, `POST /v1/basvuru/dogrula` | Uygulama içi başvuru ve e-posta doğrulama |
| `POST /v1/yas/baslat`, `POST /v1/yas/kare?o=` | Yaş doğrulama (gövde `image/jpeg`) |
| `/v1/yonetim/*` | Yönetim paneli (yalnız `rol == "yonetici"`) |
| Yanıt başlığı `X-Kapi-Kirpildi: 1` | v1'deki gibi "hak azaldığı için kısa kesildi" notu |

## 5. Görsel kimlik (F1)
- **Yazı tipleri:** sitenin dosyaları TTF'ye çevrilip `res/font/`'a girer (SIL OFL, `LISANS.txt` eklenir). Arayüz "Red Hat Text"
  (400/500), başlıklar "Red Hat Display" (500/700), cevap metni "Noto Serif" (değişken, 400–700). Sistem yazı boyutu ölçeği korunur.
- **Taş motoru:** `tas.js`'in firuze paletiyle birebir aktarımı (mulberry32, FNV-1a, döşenebilir Perlin, Worley F2−F1, damar/pas/
  çukur/tane/kireç/ton katmanları). Aynı tohum + boyut → sitedekiyle aynı piksel (tolerans ±2/kanal). Doku arka planda üretilir,
  önbelleğe alınır; "nefes": ikinci doku `0.5 − 0.5·cos(t/3800 + faz)` saydamlıkla bindirilir. Animasyon kapalıysa durağan.
- **Logo:** sitedeki "Kaan" çokgen harfleri taş dokusuna maske; girişte harfler sırayla yükselir (110 ms aralık, 950 ms, geri-yay).
- **K simgesi:** her Kaan cevabının yanında, tohumu mesaj kimliğinden; durumlar bekle / düşün (1,6 sn) / yaz (0,8 sn) / hata
  (kollar açık + 0,5 sn sarsıntı, 1,4 sn sonra bekle). `dinleniyor` hatasında sarsıntı yok.
- **Açılış:** `giris` bilinene kadar taşlı logo + "Kaan hazırlanıyor…"; yapay bekletme yok.
- **Mürekkep kuruması:** yeni gelen cevap parçası vurgu renginden mürekkep rengine 1,15 sn'de geçer.
- **Dairesel tema geçişi:** tema değişince yeni tema, dokunulan noktadan büyüyen daire içinde açılır (700 ms, `ease-cikis`).

## 6. Çoklu sohbet (F2)
- Soldan açılan çekmece: "Yeni sohbet"; gruplar Sabitlenenler / Bugün / Dün / Son 7 gün / Daha eski (güncellemeye göre azalan);
  arama 6+ sohbette görünür (`tr-TR` küçük harf, başlıkta); satır menüsü Sabitle·Sabitlemeyi kaldır / Yeniden adlandır (≤60) / Sil (onay).
- Başlık: ilk kullanıcı mesajının ilk satırı, 38 karakter + "…"; varsayılan "Yeni sohbet"; elle ad verilince otomatik başlık ezmez.
  Boş bir sohbet varken "Yeni sohbet" yenisini açmaz, onu açar.
- Sohbet menüsü (üst çubuk ⋯): Sabitle, Yeniden adlandır, Markdown olarak paylaş, Dosyaya kaydet (Markdown / JSON), Sohbeti sil.
  Dosya biçimleri sitedeki `disaaktar.js` ile aynı; kaydetme Android belge seçicisiyle (izin gerekmez).
- Son soruyu düzenleme: yalnız son kullanıcı mesajı, üretim yokken; "Kaydet ve gönder" sonrasını siler, yeniden üretir.
- Ayarlar'daki "Sohbeti sil" → "Tüm sohbetleri sil" (iki adım).
- Üretim sürerken başka sohbete geçilirse üretim durdurulur (tek akış).

## 7. Cevap ayarları ve notlar (F3)
- Üst çubukta efor çipi ve Ayarlar "Cevap" bölümü: Hızlı (60) / Dengeli (120, önerilen) / Ayrıntılı (240) / Özel;
  Yaratıcılık (0–1,5, adım 0,05; dokunulmadıysa "0,70 · önerilen" ve gönderilmez); Cevap uzunluğu (20–300, adım 10, "120 parça");
  "Kaynaklarla cevapla" (yalnız `ozellikler.kaynakli && !niyet_yonlendirici`); "Varsayılana dön".
- Durum yazıları: "kaynaklar aranıyor…", "sıradaki sensin…", "sıradasın · N. sıra", "yazıyor…".
- Notlar: uzunlukta kesilme ("Cevap uzunluk sınırında kesildi. Ayarlardan cevap uzunluğunu artırabilirsiniz."), kaynaklı istenip kaynak
  gelmedi ("Bu cevapta kaynak kullanılmadı.", `tur=kural` hariç).
- `mesgul` / `hazir_degil`: bir kez kendiliğinden yeniden deneme, 4 sn geri sayım notuyla; ikinci kez olursa yalnız mesaj.
- Model hakkında: Ad, Sürüm, Boyut ("N milyon parametre"), Hafıza ("N parça"), Açık kalma süresi, uyarı + "Hafıza dolunca en eski
  mesajlar unutulur."

## 8. Hesap ve geri bildirim (F4)
- Ayarlar "Hesap": "Davetli: ad", günlük hak ayrıntısı (v1), cihazlar ("Bu cihaz", son kullanım, "Çıkış yaptır" onaylı), Çıkış.
- Rıza penceresi: hesapta `riza.onaylandi == false` ise girişten sonra bir kez; iki anahtar KAPALI başlar; "Devam et" →
  `POST /v1/riza`; pencere kapatılırsa hiçbir şey kaydedilmez ve bu cihazda o hesap için yeniden sorulmaz (Ayarlar'dan açılabilir).
  Kişisel veri (telefon, adres, kimlik no) paylaşmama uyarısı pencerede yazar.
- Her tamamlanmış Kaan cevabının altında 👍 / 👎 / Paylaş (yalnız girişliyken). `degerlendirme` açıksa biten cevap kendiliğinden paylaşılır;
  kapalıysa 👍/👎/Paylaş bir menü açar: "Yalnızca bu cevabı gönder" (`acik_onay:true`) / "Hep paylaş". Aynı ikona yeniden basmak puanı geri alır.
- Ayarlar "Geri bildirim": iki anahtar; "Paylaştıkların (n)" ekranı: liste, tek tek silme, "Tümünü sil" (onay).
- `yas_dogrulama` hesabında paylaşım düğmeleri gizlenir.

## 9. Giriş ve paylaşma (F5)
- Giriş ekranı: "Davetin yok mu? Beta'ya başvur" → uygulama içi başvuru formu (ad ≤40 isteğe bağlı, e-posta zorunlu ≤254,
  neden ≤400, rıza kutusu sitedeki metinle; `web_sitesi:""`). Başarı: "E-postanı kontrol et".
- App Links: `/?davet=KOD` → girişsizse kodla giriş; girişliyse "Zaten giriş yaptın" notu. `/basvuru/?dogrula=JETON` → doğrulama sonucu ekranı.
- "Kaan'a sor": seçilen/paylaşılan metin yeni sohbetin yazı alanına düşer (≤2000); giriş yoksa girişten sonra düşer; asla kendiliğinden gönderilmez.

## 10. Yaş doğrulama (F6)
- Giriş: `ben.yas.gerekli` ya da sohbette `yas_dogrulama` hatası → "Yaşını doğrula" düğmesi (v1'deki "Web'de doğrula"nın yerine).
- Ekran: "Kısa bir yaş doğrulaması", sitedeki rıza metni ve kutusu, "Kamerayı aç" → izin → ön kamera önizlemesi, 60 çizgili ilerleme halkası,
  adım komutu (sunucudan `adimlar[].metin`), `ipucu`. Kareler ~200 ms aralıkla, 480 px genişlik, JPEG kalite 80, yalnız bellekte;
  diske yazılmaz. 90 sn sınırı sunucuda. Sonuç: "dogrulandi" → `/ben` yenilenir, sohbet açılır; "basarisiz" → kalan deneme ile yeniden dene.
- Hatalar: `riza_gerekli`, `gecersiz_durum`, `deneme_bitti` (bugün hak kalmadı), `oturum_yok` (süre doldu), `gecersiz_kare` (yok sayılır, sürer).

## 11. Yönetim paneli (F7)
Yalnız `rol == "yonetici"`; Ayarlar'da "Yönetim paneli" satırı tam ekran açar. Veriler yalnız bellekte; diske yazılmaz.
- **Değerlendir:** Durum (Bekleyen/Değerlendirilen/Atlanan/Hepsi), Sürüm, Tür süzgeçleri; 30'arlık sayfa, "Daha fazla yükle"; kayıt ayrıntısı
  (soru, cevap, önceki mesajlar, otomatik ölçüler, kaynaklar, kullanıcı); form: Doğruluk (Yanlış/Kısmen/Doğru/Değerlendirilemez),
  Doğallık 1–5, hata etiketleri, ideal cevap ("Kaan'ın cevabından başla"), not, senaryo adayı + not; "Kaydet ve sonraki" / "Atla" / "Bekleyene al".
- **Kullanıcılar:** kartlar (hak, son 7 gün, rıza, paylaşım, doğruluk); günlük hak düzenleme; Askıya al/Etkinleştir, Yönetici yap/kaldır,
  Hesabı sil (hepsi onay penceresiyle; kendine uygulanamayanlar gizli). Davetler: oluştur (kaç kişi 1–20, günlük hak, not, yönetici),
  kod **yalnız bir kez** gösterilir + kopyala + "Davet bağlantısını kopyala"; liste ve iptal (onaylı). Varsayılan günlük hak.
- **Sürümler:** sürüm kartları (doğruluk %, yığılmış çubuk, istatistikler, tür tablosu, konuşma ölçüleri), hata etiketleri, formül;
  "Senaryo adaylarını kaydet (CSV)" belge seçicisiyle.
- **Başvurular:** sayaç çipleri, posta sayacı, kontenjan (görüntüle/değiştir), kartlar; Onayla ve davet gönder / Reddet / Reddet ve bildir;
  bekleyenleri toplu onay (sırayla, ilerlemeli, ilk hatada durur; onay penceresi); Sil (onaylı).

## 12. Gizlilik ve güvenlik (v1'e ek)
- Kamera kareleri yalnız `kaan.tiyatrotist.com.tr`'ye gider, cihazda saklanmaz; rıza kutusu işaretlenmeden kamera açılmaz.
- Geri bildirim yalnız rızayla ya da tek seferlik açık onayla gider; rıza öncesi hiçbir şey gönderilmez.
- Yönetim verileri (e-posta, ad, kullanıcı) diske, günlüğe, panoya kendiliğinden yazılmaz (pano yalnız "kopyala"ya basınca).
- Dışa aktarma ve CSV yalnız kullanıcının seçtiği yere, belge seçicisiyle.
- İzinler: `INTERNET`, `RECORD_AUDIO`, `CAMERA`. Analitik, çökme raporlayıcı yok.

## 13. Test
- `:mantik` JUnit: taş motoru (sitedeki `tas.js`'ten Node ile üretilmiş altın değerlere karşı), logo geometrisi ve K açıları, arşiv
  (gruplama, arama, başlık, taşıma), düzenleme, dışa aktarma biçimleri, cevap ayarı ve istek gövdesi, geri bildirim yükü, yaş akışı,
  yönetim yardımcıları.
- Derleme ve `:mantik:test` ajanlarca `~/bin/kaan-pc` ile kurucu'nın bilgisayarında koşturulur. Her aşama sonunda orkestratör tablette
  uzaktan dener (adb). Gerçek sunucuya yük testi yasak; yönetimde gerçek kayıtlar üzerinde yalnız okuma denenir, değiştiren işler
  sahte istemciyle denenir.

## 14. Geliştirme sırası
F1 Görsel kimlik → F2 Çoklu sohbet → F3 Cevap ayarları → F4 Hesap ve geri bildirim → F5 Giriş ve paylaşma → F6 Yaş doğrulama →
F7 Yönetim → F8 Son inceleme, sürüm 0.2.0, README/YAYIN.
