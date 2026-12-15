# Kaan Android Uygulaması — Tasarım Belgesi (v1)

Tarih: 2026-11-01 · Yazan: mobil oturumu (mimar) · Onaylayan: kurucu · Durum: **onaylandı (2026-11-01)**

## 1. Amaç ve başarı ölçütü
Davetli beta kullanıcıları Kaan'la Android telefonlarından yazarak ve **konuşarak** sohbet edebilsin; Kaan'ın cevabı istenirse
sesli okunsun. Etkileşim, ekranın altından yaylı mikro animasyonlarla açılan, Gemini mobil deneyimini andıran bir panelden yapılır.

v1 başarılı sayılır, eğer:
- Davet/kişisel kodla girilip gerçek Kaan'la akışlı yazışma yapılabiliyorsa,
- Konuşma **cihaz içinde** yazıya dökülüyor, uçak kipinde de çalışıyorsa,
- Cevap bitmeden cümle cümle sesli okuma başlıyorsa,
- Panel geçişleri akıcıysa ve sistemde animasyon kapalıyken anında geçiyorsa,
- `ARAYUZ_KURALLARI.md`'nin dil, dürüstlük, gizlilik ve API kuralları eksiksiz uygulanıyorsa.

## 2. Verilen kararlar (kullanıcıyla, 2026-11-01)
| Konu | Karar | Neden |
|---|---|---|
| Ses kapsamı | **Sesle yaz + sesli oku** (tam sesli "canlı" mod değil) | Yazılı sohbet merkezde; Kaan'ın 15–40 sn'lik cevap süresi tam sesli modda kötü hissettirir |
| Platform | **Android önce**, en düşük **Android 13 (API 33)**, APK ile dağıtım | iPhone ücretli hesap + Mac ister; API 33 cihaz içi Türkçe paket denetimi/indirmesi verir |
| Teknoloji | **Kotlin + Jetpack Compose** (Material 3) | Ses API'lerine doğrudan erişim, yaylı animasyonlar birinci sınıf |
| Konuşma tanıma | **Android cihaz içi tanıyıcı** (`createOnDeviceSpeechRecognizer`); bulut tanıyıcı **asla** | KVKK: yurt dışı aktarım açık rızayla yapılamaz (BLUEPRINT §3); ses telefondan çıkmaz |
| Sesli okuma | Android `TextToSpeech`, yalnız `isNetworkConnectionRequired == false` olan Türkçe sesler | Ağ sesi okunan metni dışarı gönderirdi |
| Gönderim | Konuşma bitince metin **yazı alanına düşer** (varsayılan); Ayarlar'da "Konuşunca hemen gönder" anahtarı | Yanlış tanınan soru hak yemesin |
| Kapsam | Giriş, tek akışlı sohbet, kaynak satırı, hak göstergesi, alt panel, ses | Geri bildirim, model seçici, çoklu sohbet v2 |
| Derleme | Kullanıcının bilgisayarında (Android Studio); **sunucuya JDK/Gradle/SDK kurulmaz** | Sunucu belleği Kaan API'sine ayrılmış |
| Geliştirme | Mobil oturumu planlar/gözden geçirir; kod **Sonnet alt ajanlarınca** yazılır (Opus yok) | Kullanıcı kararı |

## 3. Mimari
```
Telefon (Android 13+)                                    Ev sunucusu (v1'de DEĞİŞİKLİK YOK)
:app (Android, Compose)
  ekran/   Giris · Sohbet · Ayarlar (alt sayfa)
  panel/   AltPanel: hap ↔ dinleme ↔ yazma ↔ üretme
  ses/     Dinleyici (cihaz içi STT) · Okuyucu (TTS, tr-TR, çevrimdışı)
  ag/      KaanIstemci (OkHttp + kalıcı çerez) ─────────►  https://kaan.tiyatrotist.com.tr
           SahteKaanIstemci (yalnız debug)                   cloudflared → nginx → kapı → API
  depo/    tek sohbet, JSON dosyası (uygulama özel deposu)
:mantik (saf Kotlin/JVM, Android bağımlılığı YOK, JUnit)
  ApiModelleri · AkisAyristirici (SSE) · SohbetDurumu · SesDurumu · CumleBolucu · HataEslesme
```
- **Yer:** `<kok>/products/mobil/` (kendi git deposu). Kullanıcı `git clone tserver@<sunucu>:<kok>/products/mobil`
  ile çeker, Android Studio'da derler, değişiklikleri `git pull` ile alır. Kod hiçbir dış servise gitmez.
- **Bağımlılıklar (yalnız bunlar):** Compose BOM + Material 3, OkHttp (+ okhttp-sse), kotlinx.serialization, kotlinx.coroutines,
  JUnit. Room, Hilt, Retrofit **yok** (tek sohbet; elle bağımlılık geçişi).
- **Adlandırma:** web arayüzüyle aynı: Türkçe ASCII adlar (`AkisAyristirici`, `gonder()`), Türkçe yorumlar, dosya başında 1–2 satır amaç.
- **Sabitler:** `API_TABANI = "https://kaan.tiyatrotist.com.tr/v1"` (BuildConfig; debug'da sahte istemciye geçilebilir).
  İstek başlığı `User-Agent: KaanAndroid/<sürüm> (Android <n>)`.

## 4. Sunucu sözleşmesi (değişmeden kullanılan)
Kaynak: `products/ARAYUZ_KURALLARI.md` §3, `products/kapi/kapi.py`, `hak.py`, `products/arayuz/nginx.conf`.

| Uç | Kullanım |
|---|---|
| `POST /v1/oturum/davet {kod}` | Giriş; `Set-Cookie` (httponly, secure) → OkHttp çerez kavanozu, uygulama özel deposunda kalıcı |
| `GET /v1/ben` | Oturum geçerli mi + günlük hak (hak halkası) |
| `POST /v1/oturum/cikis` | Çıkış |
| `GET /v1/saglik` | Açılışta + ön plandayken 10 sn'de bir; `dinleniyor`, `yukleniyor` |
| `GET /v1/model` | Ad/sürüm (ekranda "Kaan · v…"), `uyari` (kalıcı dürüstlük uyarısı), `ozellikler` |
| `POST /v1/sohbet` (`akis: true`) | Sohbet. `sicaklik`, `kaynakli`, `model` **gönderilmez**. Geçmiş (kriz/destek soruları dahil) aynen geri gönderilir |

Akış olayları: `kaynaklar` → (`sira` N…) → `sira: 0` → `parca`… → `bitti` | `hata`. `:` ile başlayan satırlar (kapı nabzı `: canli`)
yok sayılır. Bilinmeyen alan, `tur`, `niyet`, `gorevli` değerleri hata değildir.

**Hata eşleme** (her durumda sunucunun Türkçe `mesaj`'ı gösterilir; ek davranış):
| Kod | Ek davranış |
|---|---|
| `giris_gerekli` (401) | Giriş ekranına dön, sohbet yerelde kalır |
| `kota_doldu` | Hak halkası kırmızı, `yenilenme` saati |
| `dinleniyor`, `bakimda`, `hazir_degil` | Bilgi tonu (kırmızı değil) |
| `mesgul` | "Kaan şu an çok yoğun"; yeniden deneme yalnız kullanıcı isterse, en çok 1 |
| `yas_dogrulama` | Mesaj + "Web'de doğrula" bağlantısı (tarayıcıda açılır) |
| `hesap_askida`, `davet_gecersiz`, bilinmeyen | Yalnız mesaj |
| Ağ kopması / `baglanti_koptu` | Cevap "(bağlantı koptu)", "Yeniden dene" |

## 5. Ekranlar
1. **Giriş:** logo (düz firuze K; taş dokusu v2), kod alanı, "Gir", "Davet kodum yok" → tanıtım sitesi başvuru sayfası (tarayıcı).
2. **Sohbet:** üst çubuk "Kaan · v…" + sağlık noktası + menü. Soru sağda hafif zeminli balon; cevap solda tam genişlik serif, düz metin.
   Cevap altında: Kopyala · Sesli oku · Yeniden üret; kaynak satırı (kitap simgesi + kaynak adı + başlık etiketleri; adres
   `tr.wikipedia.org|tr.wiktionary.org|tr.wikisource.org/wiki/<Başlık>`, tarayıcıda açılır; bilinmeyen kaynakta bağlantı uydurulmaz).
   `tur` notları ve kural/kriz/destek görünümü web'deki gibi (`ARAYUZ_DURUM.md` "Kaynaklı cevaplar"); `niyet` kriz/destek iken
   görevli satırı yok. Durdurulan cevap "(durduruldu)". Boş sohbet: 4 örnek soru (§7 KURALLAR). Panelin altında kalıcı uyarı (`uyari`).
3. **Ayarlar (alt sayfa):** günlük hak ayrıntısı; otomatik sesli okuma **Sesle sorunca (varsayılan) / Her zaman / Kapalı**; okuma hızı;
   "Konuşunca hemen gönder"; Türkçe ses tanıma paketi ve okuma sesi durumu (+ indirme); tema sistem/açık/koyu; model hakkında;
   Sohbeti sil (iki adımlı); Çıkış.

## 6. Alt panel (Gemini tarzı)
| Durum | Görünüm | Geçiş |
|---|---|---|
| **Sakin** | Kenarlardan 16 dp içeride yüzen hap (köşe 28 dp, firuze kenar): "Kaan'a sor" + hak halkası + mikrofon | — |
| **Yazma** | Hap çok satırlı alana genişler; metin varken mikrofon → gönder oku (ölçek + solma) | yay |
| **Dinliyor** | Hap ekranın ~%60'ına yükselen sayfaya dönüşür: "Dinliyorum…", canlı metin (kesinleşmemiş kısım soluk, kesinleşen koyulaşarak oturur), ses düzeyine (`onRmsChanged`) bağlı firuze çubuklar, ✕ iptal / ✓ bitir; başta ve sonda hafif titreşim | yay, paylaşılan öğe |
| **Üretiyor** | Gönder → durdur (■); gerekirse hap üstünde "Sıradasın · önünde N kişi" çipi; cevap parçaları hafif yükselerek belirir | yay |
| **Okuyor** | Hap üstünde "Okuyor ■" çipi | solma |

- Tek yay ayarı (sönüm ≈0,8, orta-düşük sertlik) tüm boyut/biçim geçişlerinde; süreler sabit yazılmaz.
- Sistem "Animasyonları kaldır" (`ANIMATOR_DURATION_SCALE == 0`) → geçişler anında, dalga çubukları durağan.
- Renk: web firuze/nötr gri paleti (koyu zemin `#17181A`, açık `#F3F4F4`, vurgu `#066B65`); WCAG AA kontrast.

## 7. Ses
**Dinleyici** (`ses/Dinleyici`, durumlar `:mantik/SesDurumu`):
`Bosta → Hazirlaniyor → Dinliyor(araMetin, duzey) → Cozuluyor → Bitti(metin) | Hata(neden)`.
1. `RECORD_AUDIO` izni yoksa tek cümlelik gerekçe + olağan izin penceresi.
2. `SpeechRecognizer.isOnDeviceRecognitionAvailable` + `checkRecognitionSupport("tr-TR")`: kurulu → başla; destekleniyor ama kurulu değil →
   "Türkçe ses paketi indirilsin mi?" → `triggerModelDownload`; desteklenmiyor → mikrofon açıklamayla kapalı, yazı tam çalışır.
3. Niyet: `EXTRA_LANGUAGE=tr-TR`, `EXTRA_PARTIAL_RESULTS=true`, `EXTRA_PREFER_OFFLINE=true`. Tek söyleyiş/dokunuş; ✓ `stopListening`.
4. Hata → Türkçe: eşleşme yok "Seni duyamadım", zaman aşımı, izin yok, dil paketi yok, tanıyıcı meşgul.
5. Bitince: varsayılan metin yazı alanına; "Konuşunca hemen gönder" açıksa doğrudan gönder.

**Okuyucu** (`ses/Okuyucu`):
- `TextToSpeech`, `Locale("tr","TR")`, yalnız çevrimdışı ses; veri yoksa Ayarlar'da indirme (`ACTION_INSTALL_TTS_DATA`).
- Akıştaki parçalar `:mantik/CumleBolucu`'ya girer; biten her cümle `QUEUE_ADD` ile sıraya → cevap bitmeden okuma başlar.
  Bölücü kısaltma/sayı (`Dr.`, `3.5`, `1. Dünya`) ve satır sonlarını (`metin` türü) doğru ele alır; testli.
- Yalnız cevap metni okunur (kaynak satırı, notlar okunmaz). Ses odağı: geçici + kısma.
- Mikrofona dokununca, yeni mesaj gönderilince ya da uygulama arka plana geçince okuma susar.

## 8. Gizlilik ve güvenlik
- Ses ve okunan metin telefondan çıkmaz. Sunucuya yalnız yazılı mesaj gider (web'deki gibi; içerik sunucuda saklanmaz).
- Sohbet ve çerez uygulama özel deposunda; `android:allowBackup="false"`, veri çıkarma kuralları boş. "Sohbeti sil" + Çıkış.
- Model çıktısı düz `Text`; HTML/Markdown işlenmez. Bağlantılar yalnız bilinen üç Viki alan adına, tarayıcıda açılır.
- Analitik, çökme raporlayıcı, üçüncü taraf SDK yok. `INTERNET` + `RECORD_AUDIO` dışında izin yok.
- İmza anahtarı yalnız kullanıcının bilgisayarında (yedeği kullanıcıda); depoya ve sunucuya girmez (`.gitignore`).

## 9. Test
- `:mantik` JUnit: akış ayrıştırıcı (olay sırası, nabız satırı, bölünmüş satırlar, akış içi hata, bilinmeyen alan), hata eşleme,
  sohbet durumu (gönder/durdur/yeniden üret/kopma), ses durum makinesi, cümle bölücü. Ajan yazar, kullanıcı `./gradlew :mantik:test`.
- `SahteKaanIstemci` (yalnız debug): betikli senaryolar (kaynaklı, sıra 2→1→0, `mesgul`, `kota_doldu`, akış ortasında kopma,
  `kural`, `metin`, yavaş akış). Sunucuya yük yok; **otomatik yük testi yasak** (KURALLAR §3).
- Her adım sonunda telefonda 5–10 maddelik elle deneme listesi; TalkBack ve büyük yazı M6'da.

## 10. Geliştirme sırası
| # | Adım | Bitti ölçütü |
|---|---|---|
| M0 | İskelet: Gradle (Kotlin DSL, sürüm kataloğu), `:app` + `:mantik`, minSdk 33, tema belirteçleri, boş ekran, `.gitignore` | Studio'da açılır, telefonda "Kaan" ekranı |
| M1 | `:mantik` modelleri + ayrıştırıcı + durum makineleri + cümle bölücü + testler | `:mantik:test` yeşil |
| M2 | Ağ, çerez, Giriş, yazılı Sohbet, sağlık/model/hak, kaynak satırı, yerel depo, sahte istemci | Gerçek Kaan'la yazışma |
| M3 | Alt panel: sakin/yazma/üretme/okuyor durumları, yaylı geçişler | Akıcı; animasyon kapalıyken anında |
| M4 | Dinleyici + panelin dinleme durumu + iki gönderim kipi | Uçak kipinde canlı dikte |
| M5 | Okuyucu + cümle cümle okuma + otomatik okuma ayarları | Cevap bitmeden okuma |
| M6 | Erişilebilirlik, tema, hata durumları gözden geçirme, imzalı APK, README | Beta APK'sı |

## 11. v1 dışı (v2 adayları)
Çoklu sohbet · 👍/👎 geri bildirim + rıza · model seçici · taş dokulu logo · iPhone · Kaan'ın kendi sesi · tam sesli "canlı" mod ·
uygulama içi güncelleme bildirimi · arka planda okuma.

## 12. Diğer oturumlarla bağ
- Mobil oturumu yalnız `products/mobil/`'e yazar; `arayuz/`, `kapi/`, API, nginx'e dokunmaz. Kararlar `BLUEPRINT.md` §7'de.
- §4'teki uçlar/alanlar değişirse mobil etkilenir → değiştiren oturum BLUEPRINT §7'ye not düşer.
- İstek (isteğe bağlı, tasarım/kapı): `cihaz_adi()` `KaanAndroid/` tarayıcı kimliğini "Kaan · Android" diye tanısın.
- Oturum sonu: `products/GELISTIRME_GUNLUGU.md` → tarih → `### Mobil`.
