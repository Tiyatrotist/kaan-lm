# Kaan betadan çıkış hazırlığı (tasarım sohbeti, başlangıç 2026-11-12)

Kullanıcı: "Kaan'ı zaten betadan çıkarıyoruz, alttan hazırlık yapmaya başla." Bu belge iş listesidir; karar gerektirenler
**[KARAR]** ile işaretli ve kullanıcıya soruldu. Model/API tarafı çekirdeğin işidir (537M ayrı takvim).

## 0. Kararlar (kullanıcı, 2026-11-12)
- **Ücretsiz kalacak.** (Yaş tahmini modelinin "ticari olmayan" şartıyla sorun yok.)
  - **Güncelleme (2026-11-16, finans sohbetinin notu, kurucu'nın kararı):** Kaan, yatırım alana kadar ücretsiz kalacak, sonra ücretli planlar gelecek. Ücretli plandan önce şunlar hazır olmalı:
    - UTKFace yaş modeli değişmeli (ticari olmayan şartlı);
    - kullanım koşulları, mesafeli satış ve ödeme metinleri avukattan geçmeli;
    - Apple/Play hesapları şirket adına açılmalı.
  - Ayrıntı: `products/FINANS_PLANI.md`. Sitedeki "Kaan ücretsiz" cümleleri bugün için doğru; "hep ücretsiz" gibi bir söz yazılmasın.
- **Çıkış: Kasım sonu** (~30 Kasım). Play kapalı testi 14 gün → Play hesabı **en geç ~15 Kasım** açılmalı, yoksa mağaza çıkışı Aralık'a kayar
  (site çıkışı buna bağlı değil).
- **Giriş: e-posta + Google ile başlanır; Apple şimdilik YOK** (kullanıcı, 2026-11-12; 99 $/yıl üyelik gerekmesin diye).
- **Firebase projesi açıldı (2026-11-12, tasarım sohbeti, kullanıcının tarayıcısında):** proje `Kaan` / `<FIREBASE_PROJE>`, Spark (ücretsiz),
  Google Analytics KAPALI, Gemini KAPALI, Developer Program'a katılım kapalı. Authentication: E-posta/Şifre ve Google açık; Google
  izin ekranında görünen ad "Kaan", destek e-postası hesabın Gmail'i (yalnız listede o vardı; ileride grup adresiyle değiştirilebilir).
  İzinli alan adı: kaan.tiyatrotist.com.tr. Web uygulaması "Kaan web" kayıtlı; yapılandırma `products/arayuz/yapilandirma/firebase-web.json`.
  **Kuruldu (2026-11-12 gece):** SDK yerine sunucu üzerinden Firebase REST (bkz. ARAYUZ_DURUM "Hesapla giriş"); giriş ekranı v2;
  Google OAuth istemcisine kaynak + dönüş `/giris/google` eklendi (doğrulandı: redirect_uri kabul ediliyor), posta şablonu Türkçe.
  **Çıkış günü yapılacak tek şey:** `acik_kayit` = '1' (yönetimden ya da sqlite). Kalan: ~~API anahtarı kısıtı~~ (2026-11-13: yalnız kaan.tiyatrotist.com.tr ve <FIREBASE_PROJE>.firebaseapp.com; sunucu Referer gönderir, doğrulandı), ~~hesap silme~~ (2026-11-13 yapıldı),
  gizlilik metni, posta şablonundaki "destek ekibi" → "Kaan" (2026-11-13: Firebase bu projede şablon değişikliğine izin vermiyor — "Email template updates are currently unavailable for this project"; çözüm: Firebase desteği ya da ileride kendi alan adımızdan SMTP).

## 0b. Giriş mimarisi (öneri)
- **Firebase Authentication yalnız kimlik için** (e-posta bağlantısı/şifre, Google, Apple): Firebase'de yalnız e-posta + uid durur.
  Kota, izinler, yaş durumu, paylaşılan cevaplar **bugünkü gibi kendi sunucumuzda** (kapı SQLite) kalır: tek makinede yüz binlerce
  hesabı rahat taşır; darboğaz veritabanı değil model. Firestore'a kullanıcı verisi koymayız → yurt dışına giden veri en az olur.
- **KVKK:** Firebase verisi Google'ın yurt dışı sunucularında durur = yurt dışına aktarım. Avukat daha önce bu konuda uyarmıştı;
  e-posta + uid için standart sözleşme / bildirim gerekip gerekmediği **avukata sorulmalı**, aydınlatma metnine yazılmalı.
- **Apple ile giriş** Apple Developer Program üyeliği ister (yıllık 99 $; hesap 18+ kişi ya da şirket adına) → [KARAR: ödenecek mi].
- **Akış:** tarayıcıda Firebase JS SDK (dosyalar projeye kopyalanır; CDN yok) → kimlik jetonu → kapı `/v1/oturum/firebase` jetonu
  Google'ın açık anahtarlarıyla doğrular → kendi oturum çerezimizi verir (180 gün, 3 cihaz aynı). Uygulama (TWA) içinde Google/Apple
  yönlendirmesi için `authDomain` = kaan.tiyatrotist.com.tr (nginx `/__/auth/` → firebaseapp.com vekili).
- **Kural istisnası:** ARAYUZ_KURALLARI §6 "harici ağ yok" — giriş için Google kimlik uç noktaları istisna olur (çekirdeğe bildirilir).
- **Mevcut beta kullanıcıları:** davet kodlu hesaplar kaybolmaz; girişte bir kez "Hesabını e-posta/Google/Apple'a bağla" istenir,
  kota/izin/geçmiş aynı hesapta kalır.
- **Kullanıcının yapacağı:** Firebase projesi aç (kendi Google hesabıyla, ücretsiz Spark), sağlayıcıları aç (E-posta, Google; Apple
  kararına göre), yetkili alan adına kaan.tiyatrotist.com.tr ekle, web yapılandırmasını (apiKey vb. — gizli değildir) tasarım sohbetine ver.

## 1. Erişim: davetten açık kayda  [KARAR VERİLDİ: e-posta + Google + Apple, bkz. §0b]
Bugün: davet kodu (kapı) + başvuru formu (e-posta doğrulamalı, elle onay, kontenjan).
- **Önerilen yol (en az yeni kod):** başvuru akışını "kayıt" yap: e-posta doğrulanınca **otomatik onay** + kişisel kod e-postayla gelir
  (bugün elle yapılan adım otomatikleşir). Yönetimde "otomatik onay" anahtarı + günlük yeni hesap sınırı (sunucu tek makine).
- Seçenekler: (a) yukarıdaki e-postayla kayıt, (b) Google ile giriş (OAuth; Google Cloud projesi ve onay ekranı gerekir),
  (c) davet sürer + bekleme listesi (yavaş açılış).
- Oturum çerezi 180 gün, cihaz sınırı 3 — açık kayıtta aynı kalabilir.

## 2. Kapasite ve kötüye kullanım
- Sunucu tek makine, tek üretim sırası (API `sira`). Açık kayıtta: günlük token hakkı (8.000) korunur, yeni hesap/gün sınırı,
  IP başına kayıt hız sınırı (nginx), Cloudflare bot kuralı yalnız kayıt sayfasında.
- "Sıradasın · N" görünümü var; uzun sıra için tahmini bekleme yazısı eklenecek.
- Durum sayfası (`/tanitim/durum.html`) gerçek veriye bağlanacak (bugün statik).

## 3. Metin ve tasarım (tasarım sohbeti) — 2026-11-13: "Beta" yazıları KALDIRILDI (kullanıcı isteği)
- Yapıldı: tanıtım sitesi (ana sayfa, şablon, menü, SSS), beta.html → baslat.html (eski adres yönlenir), gizlilik metnindeki etiketler, kapı/nginx "davet koduyla giriş yap" iletileri. Kalan (avukat): kullanım koşulları "Beta hizmeti" metni ve gizlilikteki saklama süresi ("beta sona erene kadar, en geç 12 ay").
- "Beta" geçen yerler: tanıtım sitesi üreticisi `products/arayuz/site/` (index, beta, sss, sınırlar, koşullar — "Beta'ya katıl"
  düğmesi her sayfada), uygulama giriş ekranı ("Beta’ya başvur"), yönetim başvurular sekmesi. Çıkışta tek seferde değişir;
  `beta.html` → `kayit` (eski adres yönlendirilir).
- Giriş ekranı: "Davet kodu" yerine e-posta ile kayıt/giriş ekranı (karar 1'e bağlı). Tasarım `kaan-tasarim` skill'iyle.
- Henüz yeni tasarıma geçmeyen ekranlar: giriş, yaş doğrulama, başvuru, yönetim paneli.
- Hoş geldin akışı (ilk açılış): 2–3 sayfalık kısa tanışma (ne yapar, neyi yapamaz, uyarı), izinler sayfası (bugünkü rıza penceresi).

## 4. Hukuk ve veri  [KARAR: kullanıcı/avukat]
- Kullanım koşulları bugün "beta taslağı" → kalıcı metin (avukat).
- Aydınlatma metni: açık kayıtta e-posta hesapla ilişkilendirilir (bugün başvuru e-postası hesaba bağlanmıyor) → §7 değişir.
- Veri sorumlusu: kurucu 18 yaş altı → tüzel kişi / yetişkin sorumlu sorusu (avukat; Play hesabıyla aynı soru).
- Yaş tahmini modeli UTKFace (ticari olmayan şartlı): Kaan ücretsiz kaldıkça sorun yok; ücretli olursa model değişmeli.

## 5. Mağaza (MOBIL_PLANI §4)
- Play geliştirici hesabı (yetişkin/şirket adına) → kişisel hesapta 12 test kullanıcısı × 14 gün kapalı test **çıkıştan önce** bitmeli.
- Yayın imzası parmak izi → `/.well-known/assetlinks.json`; mağaza sayfası metni ve ekran görüntüleri (yeni tasarımla).

## 6. Sıra (öneri)
1. Karar 1 (kayıt yolu) → kapıda otomatik onay + sınırlar (tasarım sohbeti, kapı).
2. Giriş/kayıt ekranı + hoş geldin akışı yeni tasarımla.
3. "Beta" metinlerinin kaldırılması (tek seferde, çıkış günü).
4. Play kapalı testi (hesap açılınca hemen başlar, 14 gün sürer).
5. Hukuk metinleri (avukat), durum sayfası.
