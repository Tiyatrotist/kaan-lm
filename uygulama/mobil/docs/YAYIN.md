# Kaan Android: imzalı APK çıkarma ve dağıtma

Bu belge kurucu içindir. Android Studio'yu Windows'ta kullanarak beta kullanıcılarına gidecek imzalı APK'yı nasıl
çıkaracağını anlatır. Kod bilmen gerekmez; yalnızca iki küçük sayıyı elle artıracaksın.

## 1. Anahtar deposu (keystore): bir kez oluştur, sonsuza dek sakla

APK'yı telefona "bu Kaan'dır" diye imzalayan dosyaya **anahtar deposu** denir (uzantısı `.jks`). Uygulamanın
**her sürümü aynı anahtar deposuyla imzalanmalıdır**.

- Anahtar deposu **bilgisayarında, depo (git) klasörünün dışında** durur. Örnek: `C:\Users\Bugra\kaan-anahtar\kaan.jks`.
  Proje klasörünün içine koyma, git'e ekleme, kimseye gönderme. (Projenin `.gitignore` dosyası `*.jks`, `*.keystore` ve
  `imza.properties` dosyalarını zaten dışarıda tutar; yine de dışarıda tutmak en güvenlisidir.)
- Şifreleri (anahtar deposu şifresi, anahtar takma adı, anahtar şifresi) bir parola yöneticisine ya da kâğıda yaz.
  Bu repo içindeki hiçbir dosyaya şifre ya da dosya yolu yazılmaz; imzalama Studio penceresinden yapılır.
- **YEDEĞİNİ AL.** `.jks` dosyasını ve şifrelerini en az iki ayrı yere kopyala (örneğin harici disk ve kendi bulut
  hesabın; bulutta şifreli bir klasör olsun).
- **Kaybedersen ne olur:** Aynı anahtarla imzalayamazsan, kullanıcıların telefonundaki Kaan'ın üstüne yeni sürüm
  **kurulamaz**. Herkesin eski Kaan'ı silip yenisini kurması gerekir (yerel sohbet geçmişi ve oturum da gider).
  Anahtar deposunu yeniden üretmenin bu durumu düzeltmesi mümkün değildir.

## 2. Sürüm numarasını artır (her yayından önce)

`app/build.gradle.kts` dosyasında `defaultConfig` içinde iki satır vardır:

```kotlin
versionCode = 2
versionName = "0.2.0"
```

- **`versionCode`** bir tam sayıdır. **Her yeni APK'da mutlaka 1 artır** (1, 2, 3, ...). Android, yeni APK'nın eskisinin
  üstüne kurulabilmesi için bu sayının daha büyük olmasını ister; artırmazsan "güncelleme" olarak kurulmaz.
- **`versionName`** kullanıcıya görünen sürümdür; `ANA.ARA.YAMA` biçiminde (semver):
  - küçük düzeltme: `0.1.0` -> `0.1.1`
  - yeni özellik: `0.1.1` -> `0.2.0`
  - büyük değişiklik / kararlı ilk sürüm: `0.x.y` -> `1.0.0`

Sayıları değiştirince dosyayı kaydet, değişikliği commit'le (ör. `Sürüm 0.1.1 (versionCode 2)`).

## 3. Imzalı APK üret (Android Studio, Windows)

1. Projeyi aç ve Gradle eşitlemesinin bitmesini bekle. Sol alttaki **Build Variants** panelinde `app` için **release** seçili olsun.
2. Menü: **Build -> Generate Signed App Bundle / APK...**
3. **APK** seçeneğini işaretle -> **Next**.
4. **Key store path** için ilk seferde **Create new...** de:
   - Dosya yolu: depo klasörünün **dışında** bir yer (ör. `C:\Users\Bugra\kaan-anahtar\kaan.jks`).
   - Bir anahtar deposu şifresi ve bir **Key** (alias: `kaan`) ile anahtar şifresi belirle; geçerlilik 25 yıl ya da daha uzun olsun.
   - Ad/kuruluş alanlarını doldur (Country Code: `TR`) -> **OK**.
   Sonraki yayınlarda aynı `.jks` dosyasını **Choose existing...** ile seç, şifreleri gir.
5. **Remember passwords** kutusunu işaretleme.
6. **Next** -> **Build Variants: release** seçili, **Signature Versions: V1 ve V2** işaretli -> **Create**.
7. Bitince sağ altta "locate" bağlantısı çıkar. APK burada olur:
   `app\release\app-release.apk` (Studio'nun gösterdiği klasör).

İstersen dosyaya anlaşılır bir ad ver: `kaan-0.1.1.apk` (versionName ile aynı).

**Önemli:** Release (yayın) sürümü yalnızca gerçek sunucuya (`https://kaan.tiyatrotist.com.tr`) bağlanır. Ayarlardaki
"Sahte sunucu" seçeneği release sürümünde yoktur, ayar görünmez; yalnızca debug sürümünde bulunur.

**Tabletindeki debug uygulaması hakkında:** Studio'dan doğrudan kurduğun debug sürümü başka bir anahtarla (Studio'nun
kendi hata ayıklama anahtarıyla) imzalıdır. Bu yüzden imzalı release APK'yı o cihaza kurabilmek için önce debug
uygulamayı silmen gerekir; silince o cihazdaki yerel sohbet geçmişi de gider.

## 4. APK'yı beta kullanıcılarına gönder

- APK'yı güvendiğin bir yolla ilet: Google Drive/başka bir bulut bağlantısı, e-posta eki ya da mesajlaşma uygulaması
  (WhatsApp APK'yı bazen engeller; o zaman bulut bağlantısı kullan).
- Her kullanıcıya ayrıca **davet kodunu** ver (uygulama ilk açılışta bunu ister).
- Kullanıcıya şunu söyle: telefonda APK dosyasına dokunup "Kur" demesi yeter.
- Uzun bir cevap gelirken uygulamadan çıkılırsa cevabın sonu kesilebilir; bunu beta kullanıcılarına söyle.

### "Bilinmeyen kaynaklardan yükleme" izni

APK Google Play dışından geldiği için telefon ilk kurulumda izin sorar:

1. APK'yı açtığında "Güvenlik nedeniyle telefonunuzun bu kaynaktan uygulama yüklemesine izin verilmiyor" gibi bir uyarı çıkar.
2. **Ayarlar**'a dokun -> o uygulamanın (Dosyalar, Chrome, WhatsApp, Drive...) için **Bu kaynaktan izin ver** anahtarını aç.
3. Geri dön ve **Kur**'a dokun. Google Play Protect "tanınmayan uygulama" derse **Yine de yükle** de.

Kurulum bitince izni istersen yeniden kapatabilirsin. Menü adları telefon markasına göre biraz değişir.

### Güncelleme

Yeni APK'yı aynı yolla gönder; kullanıcı eskisinin **üstüne** kurar (veri korunur). Bu yalnızca şu koşulda çalışır:
**aynı anahtar deposuyla imzalanmış** ve **`versionCode` daha büyük**. Aksi halde telefon "uygulama yüklenemedi / çakışma"
der; çözüm kullanıcının eski Kaan'ı silmesidir.

## 5. Yayından önce kısa kontrol

1. APK'yı başka bir telefona kur, açılışta davet kodu ekranı gelsin, kodu girince sohbet açılsın.
2. Bir soru sor; cevap akıp gelsin. Kalıcı uyarı satırı (yapay zekâ uyarısı) ekranda görünsün.
3. Ayarlar'da "Sahte sunucu" anahtarı **olmamalı** (release doğrulaması).
4. Küçültme (R8) bir şeyi bozmuş olabilir; release APK'da şunları tek tek aç ve dene:
   - çekmece ve çoklu sohbet (yeni sohbet, geçiş, silme)
   - dışa aktarma
   - cevap ayarları
   - geri bildirim: bir cevaba beğen, bir başkasına beğenme
   - cihazlar (hesap)
   - başvuru formu
   - "Kaan'a sor" (başka uygulamadan metin paylaş)
   - yaş doğrulama ekranının açılması (kamera izin penceresi gelmeli)
   - yönetim paneli (yalnız yönetici hesabında görünür)
5. Sürüm numarasını (versionName) kaydet; bir sonraki yayında versionCode'u yine 1 artıracağını unutma.

## 6. App Links: release parmak izi ve assetlinks.json

Uygulama kaan.tiyatrotist.com.tr bağlantılarını açmak için siteden doğrulanır. Doğrulama, sitedeki
`/.well-known/assetlinks.json` dosyasında uygulamanın imza parmak izinin (SHA-256) bulunmasına bağlıdır.

1. Release anahtar deposu dosyasının parmak izini al (yalnız elindeki o tek `.jks` dosyası için):
   `keytool -list -v -keystore <dosya> -alias <ad>` (alias: `kaan`). Çıktıdaki `SHA256:` satırındaki
   `AA:BB:...` değerini kopyala.
2. Bu değeri `docs/assetlinks.json` içinde `<RELEASE_SHA256>` yerine yapıştır, commit'le.
   (Debug parmak izi dosyada zaten var.)
3. Dosyayı siteye koymak site sahibinin (tasarım oturumu) işidir:
   `https://kaan.tiyatrotist.com.tr/.well-known/assetlinks.json` adresinden `Content-Type: application/json` ile
   yayınlanmalıdır. Uygulama deposu siteye dokunmaz.
4. Yayınlanana kadar bağlantılar uygulamada değil tarayıcıda açılır; bunun dışında bir sorun çıkmaz.

## 7. Kamera izni

Yaş doğrulama için `CAMERA` izni gerekir. İzin ilk kullanımda sorulur; kullanıcı reddederse yaş doğrulama
ekranı çalışmaz, uygulamanın geri kalanı etkilenmez.
