# Kaan mobil planı: site = uygulama (2026-11-08, kullanıcı kararı)

**Karar:** Android uygulaması ayrı yazılmaz. Mağaza uygulaması, Kaan sitesini gerçek Chrome motoruyla tam ekran açan ince bir
kabuktur (Trusted Web Activity, TWA). Sitede yapılan her değişiklik uygulamada aynı anda görünür. Önce Android; iPhone
kullanıcıları siteyi Safari'den "Ana Ekrana Ekle" ile kurar. Eski Kotlin uygulaması (`products/mobil`, 0.2.0) arşivlenir.

Neden: eski uygulama ~13.000 satırlık ikinci bir koddu; her özellik iki kez yazılıyordu ve siteyle eşzamanlı kalmıyordu.

## Aşamalar

### 1. Site kurulabilir uygulama — BİTTİ (2026-11-08)
- `manifest.webmanifest`: `id`, dikey yön, "Yeni sohbet" kısayolu (`?yeni=1`), **paylaşım hedefi**: Android'de herhangi bir
  uygulamada metin paylaşılınca "Kaan" çıkar → `?metin=…` (ve `?soru=…`) yazı kutusuna konur, **gönderilmez**, adresten silinir (`js/ana.js`).
- `/.well-known/assetlinks.json` (nginx `location =`; önceden ana sayfa dönüyordu): TWA'nın adres çubuğunu gizlemesi için şart.
  Şimdilik yalnız eski debug anahtarının parmak izi var; **yayın anahtarının SHA-256 parmak izi eklenecek** (gizli değildir).

### 2. Android kabuğu (TWA)
- Yeni küçük Gradle projesi: `com.google.androidbrowserhelper` LauncherActivity + açılış ekranı + "Kaan'a sor" metin seçme menüsü
  (`PROCESS_TEXT` → `https://kaan.tiyatrotist.com.tr/?soru=…`). Kamera/mikrofon izinlerini Chrome yönetir (yaş doğrulama çalışır).
- **Aynı paket adı** `tr.com.tiyatrotist.kaan` + **aynı anahtar deposu** → beta kullanıcılarının telefonundaki eski uygulamanın
  üstüne güncelleme olarak kurulur. Dikkat: eski uygulamanın kendi içindeki sohbet geçmişi siteye taşınmaz (eski uygulamada
  "dışa aktar" var; kullanıcıya önceden söylenir).
- **Kod yazıldı (2026-11-08):** ayrı git deposu `products/mobil-kabuk` (eski `products/mobil`'e dokunulmadı: orada başka sohbet
  "Kaan'ın sesi" üzerinde çalışıyor). androidbrowserhelper 2.5.0, AGP 8.7.3 / Gradle 8.11.1 (eskisiyle aynı), sürüm 0.3.0 (versionCode 3).
- **Derleme kurucu'nın laptopunda** (kullanıcı kararı): Android Studio; sunucuya Android araçları kurulmaz. Sunucuda derlenmedi →
  ilk açılışta çıkabilecek derleme hatasını kurucu iletir, düzeltilir.
- Açık konu: "Kaan'ın kendi sesi" (mobil sohbeti, `mobil/docs/superpowers/specs/2026-11-08-kaan-sesi-tasarim.md`) yerli uygulamaya
  takılmak üzere tasarlandı; TWA'da yerli kod yok. Öneri: ses modeli sitede, telefonun tarayıcısında çalışsın (WebAssembly ile
  sherpa-onnx/onnxruntime-web, yine cihazda): uygulama + site + iPhone hepsinde olur. Eğitim adımları değişmez.
  **KARAR (kurucu, 2026-11-08): ses sitenin içinde çalışacak.** Ses spec'inin 7. adımı (`KaanSesi` Kotlin) yerine site tarafı (tasarım sohbeti).

### 3. Uygulama içinde uyum
- Uygulama içinde açılınca (standalone) gereksiz şeyleri gizle, dış bağlantıları (gizlilik, Vikipedi) tarayıcıda aç, çevrimdışı ekranı.
- Gerçek telefonda deneme: giriş, sohbet, sesli okuma, yaş doğrulama, paylaşım, bağlantıların uygulamada açılması.

### 4. Google Play
- Hesap: Google Play geliştirici hesabı 18 yaş üstü bir kişi ya da şirket adına açılır (tek sefer 25 $). Karar bekliyor.
- **Yeni kişisel hesaplarda** üretime çıkmadan önce en az 12 test kullanıcısıyla 14 gün kapalı test zorunlu (kurum hesaplarında yok).
  Beta kullanıcıları bu test grubu olabilir → betadan çıkış takvimine göre erken başlanmalı.
- Mağaza sayfası: kısa/uzun açıklama, ekran görüntüleri, simge, gizlilik politikası adresi (`/tanitim/gizlilik.html`),
  Veri güvenliği formu, içerik derecelendirmesi, yapay zekâ içerik politikası (uygunsuz cevabı bildirme: 👎 + paylaş var).

## Kaan'ın sesi sitede (ses sohbetinden, 2026-11-08)
- Ses spec'i güncellendi (mobil repo e17b652). Model hazır olunca bilgiler `<kok>/source/ses/egitim/MODEL_ARAYUZU.md`'ye yazılacak; tarih belli değil
  (önce kurucu'nın kayıtları, sonra laptopta 1–2 gün ön eğitim + ince ayar).
- Şimdiden: Coqui VITS ONNX (opset 18), girdiler `input`/`input_lengths`/`scales`/`sid`; 22050 Hz; harf girişli, add_blank=1,
  blank_id=80, pad_id=0. Metin önce Türkçe küçük harfe (I→ı, İ→i, sonra lowercase); harfler Türkçe + âîû; noktalama `. , ? ! ' - : ;`.
  Boyut fp32 121 MB → hedef int8 ~30–40 MB (ilk açılışta indirilip service worker önbelleğinde tutulacak).
- Site işi (model gelince): JS metin düzenleyici (sayı/kısaltma okuma), onnxruntime-web ya da sherpa-onnx WASM, mevcut cümle cümle
  sesli okumaya "Kaan'ın sesi / Cihazın sesi" seçeneği, lisans sayfasında sherpa-onnx/onnxruntime + Common Voice (CC0) anılır.

## Telefonda ilk deneme (2026-11-12, Redmi Note 11 Pro, Android 13)
- Derleme laptopta: `~/bin/kaan-kabuk-pc "gradlew.bat <görev> --console=plain"` (laptop <yerel-ip>; adres değişirse betikte H). debug + release (imzasız, R8) BUILD SUCCESSFUL.
- Deneme sürümü ayrı paket `tr.com.tiyatrotist.kaan.deneme` ("Kaan (deneme)"), eski uygulamanın yanında; assetlinks'e eklendi.
- Sonuç: adres çubuğu YOK (doğrulama çalışıyor), oturum tarayıcıdan geliyor. Telefonun varsayılan tarayıcısı **Brave**: TWA Brave'de açılıyor (Chrome olmasa da çalışır).
- "Kaan'a sor": PROCESS_TEXT ve SEND ikisi de metni kutuya koyuyor, göndermiyor (2 deneme). İLK denemede metin kendiliğinden gönderildi;
  yeniden üretilemedi (o sırada `adb monkey` ile açılmıştı, rastgele olay şüphesi). Gerçek kullanımda gözlenmeli.

## Eski uygulamadan taşınanlar (2026-11-12)
- Eski uygulamanın v2'si zaten sitenin kopyasıydı; sitede olmayan yalnız **ses** (v1 §7) ve Gemini tarzı alt panel (site kendi tasarımını korur, taşınmadı).
- **Sesli okuma — BİTTİ:** `js/ses.js` (speechSynthesis, cihazın Türkçe sesi; cümle bölücü kısaltma/sıra sayısı bilir, `test/ses_denetim.mjs`).
  Cevap altında hoparlör ⇄ durdur; Ayarlar → "Sesli okuma: Kapalı / Her cevapta" + hız (0,7–1,6); akış sürerken cümleler geldikçe okunur;
  yeni soru, başka sohbet, arka plan → susar. Telefonda (Brave, `tr_TR` sesi) denendi: okuyor.
- **Konuşarak sorma (mikrofon) — BİTTİ (kullanıcı: "mikrofon kesinlikle olmalı, yöntemi sen seç"):** iki yol.
  - Uygulamada: site `sessionStorage.kaan-uygulama` (TWA ilk açılışta `document.referrer = android-app://<paket>/`) → mikrofon
    `intent://ac#Intent;scheme=kaan-dinle;package=<paket>;end` → kabuktaki `Dinle.java` (yalnız `createOnDeviceSpeechRecognizer`,
    Türkçe paket yoksa indirme önerir, bulut yedeği YOK) → `?soru=…&ses=1` ile aynı sohbete döner. Brave şemasız (yalnız action'lı)
    intent'i AÇMIYOR → şema şart. Telefonda: dokununca Dinle açıldı, izin penceresi çıktı (izni kullanıcı verir).
  - Uygulama dışında: tarayıcı tanıması (`SpeechRecognition`; Chrome→Google, Safari→Apple; gizlilik metninde yazılı). Brave'de tanımlı ama
    çalışmadığı için kapalı (`navigator.brave`).
  - Ayarlar → Ses: "Cevapları sesli oku: Kapalı / Sesle sorunca (varsayılan) / Her cevapta", hız, "Konuşunca hemen gönder" (kapalı).
- Test tuzağı: `adb am start -n …LauncherActivity` bayraksız verilirse saydam LauncherActivity sekmenin ÜSTÜNDE kalır, dokunuşları yutar;
  `-f 0x14000000` (NEW_TASK|CLEAR_TOP) ile başlat (uygulamanın kendi intent'leri zaten böyle).
- Telefonda hata ayıklama: `adb forward tcp:9222 localabstract:chrome_devtools_remote` (Brave) + SSH tüneli; YALNIZ Kaan sekmesine bağlanılır
  (diğer sekmeler kullanıcının özeli).
