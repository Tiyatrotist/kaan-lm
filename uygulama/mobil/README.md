# Kaan (Android)

Kaan'ın Android uygulaması: Kotlin + Jetpack Compose. İki Gradle modülü vardır:
`:mantik` (saf Kotlin, birim testli) ve `:app` (arayüz, ağ, ses).

## Klonlama

```bash
git clone tserver@<sunucu-ip>:<kok>/products/mobil kaan-mobil
```

## Android Studio'da açma

1. Android Studio'yu açın, **Open** ile `kaan-mobil` klasörünü seçin.
2. Gradle eşitlemesinin bitmesini bekleyin (ilk seferde sarmalayıcı Gradle 8.11.1'i ve JDK 17'yi indirebilir).
3. Telefonda USB hata ayıklamayı açıp **Run** deyin; ekranda firuze renkte "Kaan" yazısı görünmelidir.

**Önemli:** Studio "Android Gradle Plugin'i yükselt" (AGP Upgrade Assistant) önerirse şimdilik **reddedin**.
Sürümler planla sabittir (`gradle/libs.versions.toml`).

## Komut satırı

```bash
./gradlew :mantik:test          # mantık modülünün birim testleri
./gradlew :app:assembleDebug    # debug APK (app/build/outputs/apk/debug/)
```

Windows'ta `gradlew.bat` kullanın. Android SDK yolu için `local.properties` içinde `sdk.dir` gerekir
(Studio bunu kendisi yazar; dosya git'e girmez).

## v2'de neler var (0.2.0)

- Çoklu sohbet: çekmece, sohbet listesi, dışa aktarma.
- Cevap ayarları ve cevaplara geri bildirim (beğen/beğenme).
- Hesap ve cihazlar; başvuru formu.
- App Links (kaan.tiyatrotist.com.tr bağlantıları uygulamada açılır) ve "Kaan'a sor" ile metin paylaşma.
- Yaş doğrulama (kamera).
- Yönetim paneli (yalnız yönetici hesabı).

İzinler: `INTERNET`, `RECORD_AUDIO` (sesli soru), `CAMERA` (yaş doğrulama).

## Durum ve yayın

Sohbet, davet koduyla giriş, ayarlar, cihazda ses tanıma ve cümle cümle sesli okuma çalışır; erişilebilirlik geçişi
(TalkBack sırası, dokunma hedefleri, büyük yazı) yapılmıştır. İmzalı APK çıkarma, sürüm numarası kuralı, App Links
(`assetlinks.json`) adımı ve beta kullanıcılarına dağıtım için bkz. [docs/YAYIN.md](docs/YAYIN.md).
