# Kaan (Android kabuğu)

Kaan'ın Android uygulaması **ayrı bir arayüz değildir**: https://kaan.tiyatrotist.com.tr sitesini telefondaki Chrome
motoruyla, adres çubuğu olmadan, tam ekran açar (Trusted Web Activity). Sitede ne değişirse uygulamada da aynı anda
değişir; yeni özellik yalnızca sitede (`products/arayuz/dist`) yazılır. Plan: `products/arayuz/MOBIL_PLANI.md`.

Uygulamanın kendi yaptığı tek iş **"Kaan'a sor"**: başka bir uygulamada metin seçip ya da paylaşıp Kaan'a gönderme
(`KaanaSor.java` → `https://kaan.tiyatrotist.com.tr/?soru=…`; site metni yazı kutusuna koyar, kullanıcı onaylamadan göndermez).

Eski yerli uygulama (Kotlin/Compose, 0.2.0) `products/mobil`'de duruyor; bu kabukla **aynı paket adını** kullanır.
Aynı anahtar deposuyla imzalanan bu sürüm (0.3.0, versionCode 3) eski uygulamanın üstüne güncelleme olarak kurulur.
Eski uygulamanın kendi içindeki sohbet geçmişi siteye taşınmaz: güncellemeden önce eski uygulamada "Dışa aktar".

## Ana ekran bileşeni (0.4.0)

`KaanBileseni.java` + `res/layout/bilesen_kaan.xml`: ana ekranda 4×1 "Kaan’a sor" hapı (sitenin yazı kutusunun ikizi).
Yazıya dokun → Kaan yeni sohbetle açılır (`#yeni=1`). Mikrofon → Dinle ekranı, söz yeni sohbette doğrudan sorulur
(`#yeni=1&gonder=1&ses=1&soru=…`). Taş → Dinle ekranı, söz sitenin sesli sohbet modunda sorulur (`#yeni=1&sesli=1&ses=1&soru=…`).
Renkler sitenin belirteçleri (`values/colors.xml` açık, `values-night/colors.xml` koyu); taş görselleri sitenin taş üreticisinden.

## Play Billing (hazır, kapalı)

Eklendi: `com.google.androidbrowserhelper:billing:1.2.0` (içinde Play Billing Library 8.3.0; Play'in 31 Ağustos 2026'dan sonra
istediği asgari sürüm 8), `KaanHizmet.java` (DelegationService + Digital Goods işleyicisi) ve manifestte `PaymentActivity` /
`PaymentService` (`org.chromium.intent.action.PAY` / `IS_READY_TO_PAY`). Ürün kimliği (`kaan_premium_aylik`) uygulamada yok; yalnız site kullanır.

Ödeme **kapalı**: site Digital Goods API'yi çağırmadıkça uygulama hiçbir satın alma başlatmaz. Açılış kapısı hukuki adımlara
bağlı (`products/PREMIUM_SOZLESMESI.md` §6). Play Console'da `kaan_premium_aylik` ürünü, veli hesabı açılınca tanımlanacak.
Digital Goods API: Chrome 101+ (Android); Play'de yayımlı (en az iç test) ve Digital Asset Links'li uygulama gerekir.

## Laptopta derleme (Android Studio)

```bash
git clone tserver@<sunucu-ip>:<kok>/products/mobil-kabuk kaan-kabuk
```

1. Android Studio → **Open** → `kaan-kabuk`. Gradle eşitlemesini bekle. "AGP yükselt" önerisini **reddet** (AGP 8.9.1 bilerek sabit: billing 1.2.0 gereği).
2. Telefonu USB ile bağla → **Run**. (Debug sürümü Studio'nun hata ayıklama anahtarıyla imzalıdır; telefonda eski
   uygulamanın imzalı sürümü kuruluysa önce onu sil.)
3. İmzalı sürüm: **Build → Generate Signed App Bundle / APK** — adımlar `products/mobil/docs/YAYIN.md` ile aynı,
   **eski uygulamanın `.jks` dosyasını** seç (yenisini oluşturma). Google Play için **Android App Bundle (.aab)** seçilir.

## Adres çubuğu görünüyorsa

Site uygulamayı `/.well-known/assetlinks.json` ile tanır. Dosyada uygulamayı imzalayan anahtarın **SHA-256 parmak izi**
olmalı. Parmak izini almak: Studio'da sağdaki **Gradle** paneli → `app → Tasks → android → signingReport` (debug ve
release ayrı ayrı yazar). Çıkan `SHA-256:` satırını tasarım sohbetine ilet; sunucuda
`products/arayuz/dist/.well-known/assetlinks.json` dosyasına eklenir. Parmak izi gizli değildir; şifreler ve `.jks` asla paylaşılmaz.
Google Play'e çıkınca Play'in kendi imza anahtarının parmak izi de eklenir (Play Console → Uygulama bütünlüğü).
