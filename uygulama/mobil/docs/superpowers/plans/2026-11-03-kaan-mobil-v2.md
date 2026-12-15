# Kaan Android v2 (site eşitliği) — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sitedeki her kullanıcı işlevini ve yönetim panelini, sitenin görsel kimliğiyle Android uygulamasına getirmek; "Kaan'a sor" eklemek.

**Architecture:** v1'in iki modülü korunur. Saf mantık (taş motoru, arşiv, dışa aktarma, istek/yük kurucular, yaş akışı, yönetim
yardımcıları) `:mantik`'e JUnit'le; Android'e bağlı her şey `:app`'e. Sunucu değişmez. Yeni bağımlılık yalnız CameraX.

**Tech Stack:** v1 ile aynı (Kotlin 2.0.21, AGP 8.7.3, Gradle 8.11.1, Compose BOM 2024.12.01, OkHttp 4.12.0 + sse,
kotlinx.serialization 1.7.3, coroutines 1.9.0, lifecycle 2.8.7) + CameraX 1.4.1.

**Spec:** `docs/superpowers/specs/2026-11-03-kaan-mobil-v2-tasarim.md` (v1 belgesi `2026-11-01-kaan-mobil-tasarim.md` ile birlikte okunur).
Kaynak (yalnız okunur, DOKUNULMAZ): site `<kok>/products/arayuz/dist/`, kapı `<kok>/products/kapi/`,
API `<kok>/products/api/kaan_api.py`, sözleşmeler `<kok>/products/ARAYUZ_KURALLARI.md`, `GERI_BILDIRIM_SOZLESMESI.md`.

## Yürütme düzeni (bu projeye özgü — önce oku)
- Depo `<kok>/products/mobil`, dal `ana`. Commit mesajları Türkçe, kısa, sonunda `Co-Authored-By` satırı.
  **amend YASAK** (PC'deki klon hızlı ileri sarar); düzeltme hep yeni commit.
- Sunucuda JDK yok. Derleme/test: commit'ten SONRA `~/bin/kaan-pc "gradlew.bat <görev> --console=plain"` (ana dalı kurucu'nın
  PC'sine taşır, JDK 17 ile koşar). Görev sonunda en az `:mantik:test` ve `:app:assembleDebug` yeşil olmalı; çıktının son satırları raporda.
- Ajanlar Sonnet; alt ajan çağırmaz. Her aşama (F) sonunda orkestratör tablete kurar ve uzaktan dener.
- Site metinleri (Türkçe kopya) **sitedeki dosyadan aynen** alınır; plan yalnız kaynağı gösterir. Metin uydurulmaz.
- Gerçek sunucuya yük testi yasak. Yönetimde değiştiren işler yalnız sahte istemciyle denenir.

## Global Constraints
- minSdk 33, target/compileSdk 35, JVM 17. Paketler `tr.com.tiyatrotist.kaan` / `tr.com.tiyatrotist.kaan.mantik`.
- İzinler yalnız `INTERNET`, `RECORD_AUDIO`, `CAMERA`. `allowBackup=false`, veri çıkarma kuralları boş.
- Bağımlılık: v1 listesi + CameraX (`androidx.camera:camera-core|camera-camera2|camera-lifecycle|camera-view`, 1.4.1). Başka yok
  (navigation, Room, Hilt, Retrofit, Coil, DataStore YOK).
- `/v1/sohbet` gövdesi: `mesajlar`, `akis:true`, `top_k:50`, `top_p:0.95`, `tekrar_cezasi:1.15`, `en_fazla_token` (20–300),
  `sicaklik` yalnız kullanıcı sabitlediyse (0.0–1.5), `kaynakli:true` yalnız anahtar görünür VE açıksa. `model` asla.
- Model çıktısı ve yönetimdeki her serbest metin (soru, cevap, ad, e-posta, neden) düz `Text`; HTML/Markdown işlenmez.
- Bağlantılar: Viki üç alan adı (v1) + yalnız `https://kaan.tiyatrotist.com.tr` (App Links). Başka adres açılmaz.
- Kamera kareleri ve yönetim verileri diske/günlüğe yazılmaz. Hiçbir yerde `Log.*` yok.
- Metinler Türkçe, `Locale("tr","TR")`; "yapay zekâ"; arayüzde emoji yok (👍/👎 yerine Material simgeleri `ThumbUp`/`ThumbDown`).
- Renkler yalnız `tema/Renkler.kt`; yeni belirteç gerekirse oraya, sitedeki `stil/tokenlar.css` değeriyle (`matris #4A3322`, `tamam`
  açık `#1F8A5B` koyu `#5CCB8A`, `cizgiGuclu` açık `#BEC3C4` koyu `#404447`).
- Hareket: v1'in tek yayı; süreli geçişlerde sitenin eğrileri `easeCikis = CubicBezierEasing(0.2f,0.8f,0.2f,1f)`,
  `easeYay = CubicBezierEasing(0.34f,1.56f,0.64f,1f)`. Sistem animasyon ölçeği 0 → anında / durağan (v1 `Hareket.kt` yardımcısı).
- Tehlikeli işler (silme, askıya alma, rol, toplu onay, cihaz çıkarma, tüm paylaşımları silme) `AlertDialog` onayıyla.
- Erişilebilirlik v1 düzeyinde: her simge düğmesinde `contentDescription`, en az 48 dp dokunma alanı, %200 yazıda taşma yok.
- Adlar Türkçe ASCII, yorumlar Türkçe, dosya başında 1–2 satır amaç.

## Review Focus
1. **v1'den güncelleme:** eski `filesDir/sohbet.json` (mesajlı ya da bozuk) → arşivde tek sohbet olarak görünmeli, mesaj kaybı yok;
   bozuksa `.bozuk` kenara alınır, uygulama boş arşivle açılır. → Task 7 testleri `eski_sohbet_tasinir`, `bozuk_eski_dosya`.
2. **Üretim sürerken sohbet değiştirme/silme:** geç gelen akış olayı başka sohbete yazılmamalı, okuma susmalı.
   → Task 5 `olaylar_yalniz_aktif_uretime` testi + Task 8 kuralı (geçişte `durdur()` + `okumayiSustur()`).
3. **Uzun sohbette taş dokuları:** her K simgesi ana iş parçacığını kilitlememeli, belleği şişirmemeli.
   → Task 3: üretim `Dispatchers.Default`, `(tohum, boyut)` anahtarlı `LruCache` (en çok 24 doku), simge boyutunda üretim.
4. **Uygulama açıkken / girişsizken gelen bağlantı ve "Kaan'a sor" metni:** kaybolmamalı, kendiliğinden gönderilmemeli,
   aynı niyet döndürmede iki kez işlenmemeli. → Task 16 `bekleyen_metin_giristen_sonra` mantık testi + `onNewIntent` kuralı.
5. **Yönetici kendi hesabına:** askıya alma/rol kaldırma/silme düğmeleri kendi kartında görünmemeli; davet kodu bir kez görünür,
   ekrandan çıkınca bellekten silinir. → Task 22 kuralı + `kendi_kartinda_tehlikeli_is_yok` mantık testi (Task 19 `kartEylemleri`).

---

## F1 — Görsel kimlik

### Task 1: Yazı tipleri

**Files:**
- Create: `app/src/main/res/font/red_hat_text_regular.ttf`, `red_hat_text_medium.ttf`, `red_hat_display_medium.ttf`,
  `red_hat_display_bold.ttf`, `noto_serif.ttf`, `app/src/main/res/font/LISANS.txt` (sitedeki `yazi/LISANS.txt`'nin kopyası)
- Create: `app/src/main/kotlin/tr/com/tiyatrotist/kaan/tema/Yazi.kt`
- Modify: `tema/KaanTema.kt` (Typography), `ekran/MesajOgesi.kt:135` (`FontFamily.Serif` → `KaanYazi.yazi`)

**Interfaces:** Produces `object KaanYazi { val arayuz: FontFamily; val baslik: FontFamily; val yazi: FontFamily }`, `KaanTipografi: Typography`.

- [ ] **Step 1:** Sitenin `<kok>/products/arayuz/dist/yazi/*.woff2` dosyalarını TTF'ye çevir: scratch'te
  `python3 -m venv <scratch>/fv && <scratch>/fv/bin/pip install fonttools brotli`, sonra her biri için
  `fonttools ttLib.woff2 decompress <girdi> -o <çıktı>`. Venv depoya girmez. Noto Serif değişken kalır (Android 13 değişken TTF okur;
  `FontVariation.weight(...)` ile 400/600/700 tanımla).
- [ ] **Step 2:** `Yazi.kt`: arayüz = Red Hat Text (400, 500), başlık = Red Hat Display (500, 700), yazı = Noto Serif (400, 600, 700).
- [ ] **Step 3:** `KaanTipografi`: Material 3 varsayılan ölçüleri korunur; `display*/headline*/title*` → başlık, `body*/label*` → arayüz.
  Cevap metni `KaanYazi.yazi`, 19 sp / satır 1,78 (sitedeki `1.1875rem/1.78`).
- [ ] **Step 4:** `kaan-pc "gradlew.bat :app:assembleDebug --console=plain"` → BUILD SUCCESSFUL. Commit: `F1: sitenin yazı tipleri`.

### Task 2: Taş motoru (`:mantik`)

**Files:**
- Create: `mantik/src/main/kotlin/tr/com/tiyatrotist/kaan/mantik/tas/TasMotoru.kt`, `.../tas/Gurultu.kt`
- Create: `mantik/src/test/kotlin/tr/com/tiyatrotist/kaan/mantik/tas/TasMotoruTest.kt`, `mantik/src/test/resources/tas_altin.json`
- Create (depoya girer, yalnız altın üretmek için): `mantik/arac/tas_altin.mjs`

**Interfaces:**
- Produces:
  - `fun tohumdan(metin: String): Int` (FNV-1a 32 bit, offset 2166136261, çarpan 16777619; sitedeki `tohumdan`).
  - `class Mulberry32(tohum: Int) { fun sonraki(): Double }`.
  - `data class TasPaleti(...)` + `val FIRUZE: TasPaleti` (değerler `tas.js`'teki firuze tanımından aynen).
  - `fun tasUret(tohum: Int, genislik: Int, yukseklik: Int, birim: Float, adet: Int = 1, palet: TasPaleti = FIRUZE): List<IntArray>`
    — `adet` kadar ARGB (opak) doku; dizin `y*genislik+x`.

- [ ] **Step 1:** `tas.js`'i (`<kok>/products/arayuz/dist/js/tas.js`) oku. Algoritma özeti tasarımda; ayrıntı ve sabitler
  dosyadan aynen alınır (gürültü ızgarası N=32, Worley n=16, katman katsayıları, `adim`=smoothstep, `tane`, `lif` yok—firuzede yok).
- [ ] **Step 2:** `mantik/arac/tas_altin.mjs`: Node ile `tas.js`'in üretim fonksiyonunu (DOM'suz kısmı; gerekirse dosyadan
  fonksiyonları kopyalamadan `import` et, canvas'a dokunan kısmı çağırma) çağırıp şu altınları `tas_altin.json`'a yazar:
  `tohumdan("a")`, `tohumdan("Kaan")`, `tohumdan("1730000000000")`; `mulberry32(42)` ilk 5 değer;
  tohum 12345, 64×64, birim 64, adet 2 için her dokunun 16 örnek pikseli (köşeler, merkez, 13 sabit nokta) RGB.
  `node mantik/arac/tas_altin.mjs` ile üret; komutu dosyanın başına yorum olarak yaz.
- [ ] **Step 3: Testler** (`TasMotoruTest`):
  - `fnv_sitedekiyle_ayni`: üç `tohumdan` değeri altına eşit.
  - `mulberry_sitedekiyle_ayni`: ilk 5 değer `1e-12` toleransla.
  - `piksel_sitedekiyle_ayni`: 32 örnek pikselin her kanalı altından en çok ±2 sapar.
  - `ayni_tohum_ayni_doku`, `farkli_tohum_farkli_doku` (en az %20 piksel farklı), `boyut_dogru` (`size == g*y`, `adet` kadar dizi).
- [ ] **Step 4:** Uygula; testler yeşil: `kaan-pc "gradlew.bat :mantik:test --console=plain"`. Commit: `F1: taş motoru (sitedeki tas.js'in aktarımı)`.

### Task 3: Logo, K simgesi ve taş yüzeyi

**Files:**
- Create: `mantik/.../mantik/tas/LogoGeometri.kt`, test `mantik/src/test/.../tas/LogoGeometriTest.kt`
- Create: `app/.../tema/TasYuzey.kt` (doku önbelleği + nefes), `app/.../tema/KaanLogo.kt`, `app/.../tema/KSimgesi.kt`

**Interfaces:**
- Produces (`:mantik`):
  - `data class Nokta(val x: Float, val y: Float)`; `object LogoGeometri { val kutu: (x0=-4, y0=-6, g=332, y=112); fun harfler(): List<Cokgen>; ... }`
    — sitedeki `gorunum.js` çokgenleri aynen (K gövde/kollar, iki `a` sekizgen+sap+elmas boşluk, `n` kalın çizgi → çokgene açılmış).
  - `enum class KDurumu { BEKLE, DUSUN, YAZ, HATA }`; `fun kKolAcilari(d: KDurumu, tMs: Long): Pair<Float, Float>` (üst, alt; derece;
    pivot (24,62)): BEKLE 0/0; DUSUN `k=0.5−0.5cos(2πt/1600)`, üst `−3−9k`, alt `3+9k`; YAZ `k=0.5−0.5cos(2πt/800)`, ±15k; HATA −16/+16.
  - `fun girisEgrisi(p: Float): Float` (geri-yay, c1=1.9) ve `fun harfGirisi(i: Int, tMs: Long): HarfGirisi(yOfset, olcek, alfa)`
    (gecikme 110 ms × i, süre 950 ms, y `(1−e)·44`, ölçek 0,84→1, alfa `min(1, p·1.8)`).
- Produces (`:app`): `@Composable fun TasYuzey(tohum: Int, sekil: Path?, modifier, canli: Boolean = false)`,
  `@Composable fun KaanLogo(modifier, tohum: Int, girisAnimasyonu: Boolean)`,
  `@Composable fun KSimgesi(durum: KDurumu, tohum: Int, modifier)` (24–32 dp).

- [ ] **Step 1: Testler** `LogoGeometriTest`: `bekle_kollar_kapali`, `dusun_yarim_periyotta_en_acik` (t=800 → üst −12, alt 12),
  `yaz_yarim_periyotta_en_acik` (t=400 → ±15), `hata_sabit`, `harf_girisi_bitince_tam` (t=950+110i → y 0, ölçek 1, alfa 1),
  `ilk_harf_basta_gorunmez` (t=0 → alfa 0).
- [ ] **Step 2:** `TasYuzey`: doku `tasUret` ile `Dispatchers.Default`'ta, ekran piksel boyutunda (en çok 2× yoğunluk) üretilir;
  `LruCache<String, List<ImageBitmap>>` (anahtar `tohum:g×y:adet`, en çok 24). `canli` ise 2 doku, ikincisi
  `alfa = 0.5−0.5cos(t/3800 + faz)` (faz `(tohum mod 6283)/1000`) ile bindirilir; 12 fps yeter. Doku hazır olana kadar düz vurgu rengi.
  Şekil maskesi `drawWithContent` + `BlendMode.DstIn`.
- [ ] **Step 3:** `KaanLogo` ve `KSimgesi` (`withFrameMillis`; yalnız DUSUN/YAZ'da kare sayar; HATA'da 0,5 sn sarsıntı
  translateX 0→−3→3→−2 dp). Animasyon ölçeği 0 → durağan, giriş anında tam.
- [ ] **Step 4:** `:mantik:test` + `:app:assembleDebug` yeşil. Commit: `F1: taşlı logo ve K simgesi`.

### Task 4: Kimliğin ekranlara yerleşmesi (açılış, K simgeleri, mürekkep, dairesel tema)

**Files:**
- Modify: `AnaEtkinlik.kt` (yükleniyor ekranı → açılış), `ekran/GirisEkrani.kt` (logo), `ekran/SohbetEkrani.kt` (boş ekran logosu,
  tema geçişi kökü), `ekran/MesajOgesi.kt` (K simgesi + durum satırı, mürekkep), `ekran/AyarlarSayfasi.kt` (tema seçiminde dokunma noktası)
- Create: `app/.../tema/TemaGecisi.kt`

**Interfaces:**
- Consumes Task 3 bileşenleri; `tohumdan(mesaj.id.toString())` K simgesi tohumu; logo tohumu sabit `tohumdan("Kaan")`.
- Produces: `@Composable fun TemaGecisiKoku(koyu: Boolean, content: @Composable () -> Unit)` ve
  `val LocalTemaGecisNoktasi: ProvidableCompositionLocal<MutableState<Offset?>>` (tema düğmesi dokunma noktasını yazar).

- [ ] **Step 1:** Açılış: `giris == null` iken ortada `KaanLogo(girisAnimasyonu=true)` + altında "Kaan hazırlanıyor…"
  (`KaanYazi.yazi`); yapay bekletme yok. Giriş ekranı ve boş sohbet ekranında da `KaanLogo` (boş ekranda giriş animasyonuyla,
  metin "Merhaba. Ne sormak istersin?" — sitedeki `index.html` boş ekranından aynen).
- [ ] **Step 2:** Her asistan mesajının durum satırında `KSimgesi`: BEKLIYOR → DUSUN, AKIYOR → YAZ, TAMAM/DURDURULDU → BEKLE,
  HATALI → HATA (1,4 sn sonra BEKLE; `hata.kod == "dinleniyor"` ise sarsıntısız BEKLE).
- [ ] **Step 3:** Mürekkep: akan mesajda her parçanın geliş zamanı tutulur (yalnız görünüm durumu, depoya girmez); 1,15 sn içinde
  renk `vurgu → murekkep` (`easeCikis`); `AnnotatedString` aralıkları; tüm parçalar kuruyunca kare sayımı durur.
- [ ] **Step 4:** `TemaGecisiKoku`: tema değişince eski görünümün `GraphicsLayer` görüntüsü (`rememberGraphicsLayer` +
  `toImageBitmap`) üstte tutulur; yeni tema altta çizilir; üstteki görüntüde dokunma noktasından büyüyen dairesel delik 700 ms
  `easeCikis` (yarıçap = en uzak köşeye mesafe). Nokta yoksa ekran ortası. Animasyon ölçeği 0 → anında.
- [ ] **Step 5:** `:app:assembleDebug` yeşil. Commit: `F1: açılış, K simgeleri, mürekkep, dairesel tema geçişi`.

**F1 kontrol noktası (orkestratör):** tablette açılış, giriş logosu, boş ekran, akış sırasında K hareketleri ve mürekkep, açık↔koyu
geçişi, %200 yazı, animasyon kapalı; ekran görüntüsü sitedeki logoyla yan yana.

## F2 — Çoklu sohbet

### Task 5: Sohbet arşivi ve düzenleme (`:mantik`)

**Files:**
- Create: `mantik/.../mantik/SohbetArsivi.kt`, test `SohbetArsiviTest.kt`
- Modify: `mantik/.../SohbetDurumu.kt` (+ `sonSoruyuDuzenle`), `SohbetDurumuTest.kt`

**Interfaces:**
- Produces:
  - `@Serializable data class Sohbet(val id: String, val baslik: String = YENI_SOHBET, val elleAd: Boolean = false, val olusturma: Long,
    val guncelleme: Long, val sabit: Boolean = false, val durum: SohbetDurumu = SohbetDurumu())`; `const val YENI_SOHBET = "Yeni sohbet"`.
  - `@Serializable data class SohbetArsivi(val surum: Int = 1, val aktif: String? = null, val sohbetler: List<Sohbet> = emptyList())`
    ve uzantılar: `aktifSohbet(): Sohbet?`, `yeniSohbet(id: String, simdi: Long): SohbetArsivi` (boş sohbet varsa onu aktif yapar),
    `sec(id)`, `durumuGuncelle(id: String, simdi: Long, f: (SohbetDurumu) -> SohbetDurumu)` (başlığı `elleAd` değilse otomatik günceller),
    `sabitle(id, sabit: Boolean)`, `yenidenAdlandir(id, ad: String)` (kırp, ≤60; boşsa `elleAd=false` + otomatik başlık), `sil(id)`
    (aktif silinirse en yeni güncellenen aktif olur; hiç kalmazsa `aktif=null`), `tumunuSil()`.
  - `fun otomatikBaslik(d: SohbetDurumu): String` (ilk kullanıcı mesajının ilk satırı, kırpılmış; >38 → ilk 38 + "…"; yoksa YENI_SOHBET).
  - `enum class Grup(val etiket: String) { SABIT("Sabitlenenler"), BUGUN("Bugün"), DUN("Dün"), HAFTA("Son 7 gün"), ESKI("Daha eski") }`;
    `fun gruplar(liste: List<Sohbet>, simdi: Long, bolge: ZoneId): List<Pair<Grup, List<Sohbet>>>` (boş gruplar yok, içte `guncelleme` azalan).
  - `fun List<Sohbet>.ara(sorgu: String): List<Sohbet>` (`lowercase(Locale("tr","TR"))`, başlıkta içerir; boş sorgu → hepsi).
  - `fun SohbetDurumu.sonSoruyuDuzenle(metin: String, id: Long): SohbetDurumu?` — üretiyorsa ya da kullanıcı mesajı yoksa null;
    son kullanıcı mesajından sonrasını siler, metni değiştirir (kırp, ≤2000), yeni BEKLIYOR asistan ([id]) ekler.
- [ ] **Step 1: Testler:** `yeni_sohbet_bos_varsa_onu_acar`, `ilk_mesaj_baslik_olur`, `uzun_baslik_38_ve_uc_nokta`,
  `elle_ad_ezilmez`, `bos_ad_otomatige_doner`, `aktif_silinince_en_yeni_aktif`, `son_sohbet_silinince_aktif_null`,
  `gruplar_bugun_dun_hafta_eski` (Europe/Istanbul, gece yarısı sınırı: 00:05'teki sohbet "Bugün", önceki 23:55 "Dün"),
  `sabitler_ayri_grupta_ve_basta`, `ara_turkce_buyuk_kucuk` ("IŞIK" sorgusu "ışık" başlığını bulur; "i" → "İstanbul"),
  `olaylar_yalniz_aktif_uretime` (A'da üretim varken B'ye `durumuGuncelle` A'yı değiştirmez),
  `duzenle_sonrasini_siler_ve_bekleyen_ekler`, `uretirken_duzenlenemez`.
- [ ] **Step 2:** Uygula; `:mantik:test` yeşil. Commit: `F2: sohbet arşivi ve son soruyu düzenleme`.

### Task 6: Dışa aktarma (`:mantik`)

**Files:** Create `mantik/.../mantik/DisaAktar.kt`, test `DisaAktarTest.kt`

**Interfaces:** Produces `fun markdownMetni(s: Sohbet, bolge: ZoneId): String`, `fun jsonMetni(s: Sohbet): String`,
`fun dosyaAdi(baslik: String, uzanti: String): String`.

- [ ] **Step 1:** Biçim `arayuz/dist/js/disaaktar.js`'ten aynen: MD `# başlık`, `_tarih_`, `**Sen:**`/`**Kaan:**`, `_Kaynaklar:_` numaralı
  `başlık (kaynak)`, son `---` + uyarı satırı; JSON `{baslik, olusturma(ISO), mesajlar:[{rol, icerik, tur?, kaynaklar?}]}`
  (bekleyen/boş asistanlar atlanır); dosya adı `kaan-<ascii-slug ≤40>.<uzanti>` (Türkçe harfler ASCII karşılığına: ç→c, ğ→g, ı→i, İ→i, ö→o, ş→s, ü→u).
- [ ] **Step 2: Testler:** `md_bicimi_sitedekiyle_ayni` (2 mesaj + 1 kaynaklı cevap, beklenen metin tam), `json_gecerli_ve_alanlar`,
  `bos_cevap_atlanir`, `dosya_adi_turkce_ve_sinir` ("Işık ve Gölge Üzerine Çok Uzun Bir Başlık Denemesi Burada" → 40 karakter, ASCII).
- [ ] **Step 3:** `:mantik:test` yeşil. Commit: `F2: dışa aktarma biçimleri`.

### Task 7: Arşiv deposu ve v1'den taşıma

**Files:**
- Create: `app/.../depo/ArsivDeposu.kt`; Delete: `app/.../depo/SohbetDeposu.kt`
- Modify: `KaanUygulamasi.kt`, `ekran/SohbetViewModel.kt` (durum artık `arsiv: SohbetArsivi`; `sohbet` = aktif sohbetin durumu)
- Test: `mantik/.../SohbetArsiviTest.kt` (+ `eskiDurumdanArsiv` testleri)

**Interfaces:**
- Produces (`:mantik`): `fun eskiDurumdanArsiv(eski: SohbetDurumu, id: String, simdi: Long): SohbetArsivi`
  (mesaj yoksa boş arşiv; varsa tek sohbet, başlık otomatik, aktif).
- Produces (`:app`): `class ArsivDeposu(context) { fun yukle(): SohbetArsivi; fun kaydet(a: SohbetArsivi); fun sil() }` —
  `sohbetler.json`, v1 deposunun atomik yazma + fsync + `.bozuk` davranışı aynen; `yukle()` önce `sohbetler.json`, yoksa eski
  `sohbet.json`'u okuyup `eskiDurumdanArsiv` ile çevirir, YENİ dosyayı yazar, SONRA eskiyi siler; her sohbete `yuklemeSonrasiOnar()`.
- [ ] **Step 1: Testler:** `eski_sohbet_tasinir` (3 mesajlı eski durum → 1 sohbet, mesajlar aynı, başlık ilk soru),
  `bos_eski_durum_bos_arsiv`, `bozuk_eski_dosya` (mantık düzeyi: çağıran boş durum verir → boş arşiv).
- [ ] **Step 2:** ViewModel: tüm `durum.sohbet` kullanımları aktif sohbete yönlenir; gönderimde aktif yoksa önce `yeniSohbet`;
  kayıt kuyruğu artık arşivi yazar. v1 davranışları (okuma, ses, kayıt) korunur.
- [ ] **Step 3:** `:mantik:test` + `:app:assembleDebug` yeşil. Commit: `F2: çoklu sohbet deposu, v1 sohbetinin taşınması`.

### Task 8: Sohbet çekmecesi, sohbet menüsü, düzenleme, dışa aktarma arayüzü

**Files:**
- Create: `app/.../ekran/SohbetCekmecesi.kt`
- Modify: `ekran/SohbetEkrani.kt` (üst çubuk: solda menü düğmesi çekmeceyi açar, sağda ⋯ sohbet menüsü), `ekran/MesajOgesi.kt`
  (son kullanıcı mesajında "Düzenle"), `panel/AltPanel.kt` (düzenleme kipi: "Düzenleniyor" çipi + Vazgeç), `ekran/AyarlarSayfasi.kt`
  ("Sohbeti sil" → "Tüm sohbetleri sil"), `ekran/SohbetViewModel.kt`, `AnaEtkinlik.kt`

**Interfaces:** Consumes Task 5–7. ViewModel'e eklenen: `yeniSohbet()`, `sohbetSec(id)`, `sabitle(id, Boolean)`, `yenidenAdlandir(id, ad)`,
`sohbetSil(id)`, `tumSohbetleriSil()`, `duzenlemeyiBaslat()`, `duzenlemeyiBirak()`, `duzenleVeGonder(metin)`.

- [ ] **Step 1:** Çekmece (`ModalNavigationDrawer`): başta "Yeni sohbet" düğmesi; arama alanı yalnız 6+ sohbette ("Sohbetlerde ara");
  gruplar başlıklı; satır: başlık (tek satır, kırp) + ⋯ menü (Sabitle/Sabitlemeyi kaldır, Yeniden adlandır — `AlertDialog`
  içinde alan ≤60, Sil — onay penceresi). Boş durumlar sitedeki gibi: "Henüz sohbet yok." / "Eşleşen sohbet yok." Aktif satır vurgulu.
- [ ] **Step 2:** Sohbet ⋯ menüsü: Sabitle, Yeniden adlandır, Markdown olarak paylaş (`ACTION_SEND`, `text/plain`, `EXTRA_TEXT`,
  `EXTRA_SUBJECT`=başlık), Dosyaya kaydet → Markdown / JSON (`ActivityResultContracts.CreateDocument("text/markdown" | "application/json")`,
  önerilen ad `dosyaAdi`), Sohbeti sil (onay). Boş sohbette yalnız anlamlı olanlar etkin.
- [ ] **Step 3:** Sohbet geçişi / silme üretim sürerken: önce `durdur()` ve `okumayiSustur()`, sonra geçiş.
- [ ] **Step 4:** Düzenleme: son kullanıcı mesajının altında kalem simgesi (üretim yokken) → metin panele yüklenir, panelde
  "Düzenleniyor" çipi + "Vazgeç"; gönder = `duzenleVeGonder` ("Kaydet ve gönder" erişilebilirlik etiketi).
- [ ] **Step 5:** `:app:assembleDebug` yeşil. Commit: `F2: sohbet çekmecesi, menü, düzenleme, dışa aktarma`.

**F2 kontrol noktası:** v1 kurulumunun üstüne kurulup eski sohbetin listede olduğu; 7+ sohbetle arama; sabitle/adlandır/sil;
üretim sürerken geçiş; düzenle; Markdown paylaş ve dosyaya kaydet; uygulamayı öldürüp açma.

## F3 — Cevap ayarları ve notlar

### Task 9: Cevap ayarı, istek gövdesi, genişleyen modeller (`:mantik`)

**Files:**
- Create: `mantik/.../mantik/CevapAyari.kt`, test `CevapAyariTest.kt`
- Modify: `ApiModelleri.kt` (`SohbetIstegi`, `ModelBilgisi`, `Saglik`), `SohbetDurumu.kt` (`SohbetMesaji` + `kaynakliIstendi`),
  `ApiModelleriTest.kt`

**Interfaces:**
- Produces:
  - `@Serializable data class CevapAyari(val sicaklik: Float? = null, val enFazlaToken: Int = 120, val kaynakli: Boolean = false)`;
    `fun CevapAyari.duzelt(): CevapAyari` (sıcaklık 0–1.5'e kısılır ve 0,05'e yuvarlanır; token 20–300'e kısılır, 10'a yuvarlanır).
  - `enum class Efor(val etiket: String, val aciklama: String, val token: Int)` HIZLI 60 / DENGELI 120 / AYRINTILI 240
    (etiket ve açıklama `arayuz/dist/js/efor.js`'ten aynen); `fun CevapAyari.efor(): Efor?` (sıcaklık null VE token eşleşirse; değilse null = "Özel").
  - `SohbetIstegi(mesajlar, akis = true, sicaklik: Float? = null, @SerialName("top_k") topK: Int = 50, @SerialName("top_p") topP: Float = 0.95f,
    @SerialName("tekrar_cezasi") tekrarCezasi: Float = 1.15f, @SerialName("en_fazla_token") enFazlaToken: Int = 120, kaynakli: Boolean? = null)`.
  - `fun istekKur(mesajlar: List<Mesaj>, ayar: CevapAyari, kaynakliGorunur: Boolean): SohbetIstegi` (`kaynakli` yalnız görünür ve açıksa `true`, aksi null).
  - `ModelBilgisi` + `@SerialName("parametre_sayisi") parametreSayisi: Long = 0`, `@SerialName("baglam_uzunlugu") baglamUzunlugu: Int = 0`,
    `onerilen: Onerilen = Onerilen()` (`sicaklik: Float? = null`), `ozellikler: Ozellikler = Ozellikler()` (`kaynakli`, `@SerialName("niyet_yonlendirici") niyetYonlendirici`, `@SerialName("tekrar_yasagi") tekrarYasagi`, hepsi false);
    `fun ModelBilgisi.kaynakAnahtariGorunur(): Boolean = ozellikler.kaynakli && !ozellikler.niyetYonlendirici`.
  - `Saglik` + `@SerialName("calisma_sn") calismaSn: Long = 0`; `fun calismaSuresiMetni(sn: Long): String` (sitedeki biçim: "75 sn" / "1 dk" / "1 sa 6 dk" / "N gün").
  - `SohbetMesaji` + `val kaynakliIstendi: Boolean = false`, `val ayar: CevapAyari? = null` (asistan mesajına gönderimde yazılır; geri bildirim kullanır).
  - `fun durumYazisi(m: SohbetMesaji, sira: Int?): String?` — BEKLIYOR: sira ≥2 → "sıradasın · N. sıra", sira 1 → "sıradaki sensin…",
    `kaynakliIstendi` ve kaynak yok → "kaynaklar aranıyor…", diğer → null; AKIYOR → "yazıyor…"; diğer null.
  - `fun cevapNotu(m: SohbetMesaji): String?` — `bitisNedeni=="uzunluk"` → uzunluk notu; `kaynakliIstendi && kaynaklar.isEmpty() && tur != "kural"` →
    "Bu cevapta kaynak kullanılmadı." (metinler `sohbet.js`/`kaynak.js`'ten aynen).
- [ ] **Step 1: Testler:** `duzelt_sinirlar`, `efor_eslesir_ve_ozel`, `istek_govdesi_sitedeki_alanlar` (JSON'da `top_k`, `top_p`,
  `tekrar_cezasi`, `en_fazla_token` var; `sicaklik` null iken alan YOK; `kaynakli` görünmezken YOK, görünür+açıkken `true`; `model` YOK),
  `model_ozellikleri_cozulur`, `calisma_suresi_metni` (75, 60, 3960, 200000), `durum_yazilari`, `notlar`.
- [ ] **Step 2:** `:mantik:test` yeşil. Commit: `F3: cevap ayarı ve istek gövdesi`.

### Task 10: Cevap ayarları arayüzü, durum yazıları, kendiliğinden yeniden deneme

**Files:**
- Modify: `depo/AyarDeposu.kt` (+ `cevap: CevapAyari`, anahtarlar `sicaklik` (yoksa null), `enFazlaToken`, `kaynakli`),
  `ag/KaanIstemci.kt` + `OkHttpKaanIstemci.kt` + `SahteKaanIstemci.kt` (`sohbet(istek: SohbetIstegi)`),
  `ekran/SohbetViewModel.kt`, `ekran/AyarlarSayfasi.kt`, `ekran/SohbetEkrani.kt` (üst çubuk efor çipi), `ekran/MesajOgesi.kt`, `panel/AltPanel.kt`

**Interfaces:** Consumes Task 9. `KaanIstemci.sohbet(istek: SohbetIstegi): Flow<AkisOlayi>` (eski imza kalkar).

- [ ] **Step 1:** Ayarlar "Cevap" bölümü: efor seçimi (Hızlı/Dengeli/Ayrıntılı, `aciklama` alt yazı; eşleşmezse "Özel" işaretli),
  Yaratıcılık kaydırıcısı (0–1,5, adım 0,05; null iken "0,70 · önerilen" — değer `model.onerilen.sicaklik`, yoksa 0,7; kaydırınca sabitlenir),
  Cevap uzunluğu (20–300, adım 10, "N parça"), "Kaynaklarla cevapla" anahtarı (yalnız `kaynakAnahtariGorunur()`), "Varsayılana dön".
  Üst çubukta efor çipi ("Dengeli ▾") aynı seçimi açar (açılır menü).
- [ ] **Step 2:** Gönderimde asistan mesajına `ayar` ve `kaynakliIstendi` yazılır; istek `istekKur` ile kurulur. Kaynaklı açıkken yazı alanı
  ipucu "Bir bilgi sor; Kaan kaynaklarda arasın…" (sitedeki metin).
- [ ] **Step 3:** Durum satırında `durumYazisi`; cevap altında `cevapNotu`. Kaynak beklenirken 3 iskelet satırı nefes alır (animasyon kapalıysa durağan).
- [ ] **Step 4:** `mesgul` / `hazir_degil` (akış öncesi ya da akış içi) ilk kez gelirse: not "Kaan başka bir isteğe cevap veriyor, birazdan
  tekrar denenecek" (ya da "Kaan hazırlanıyor, …") + 4 sn daralan çubuk, sonra aynı soru kendiliğinden yeniden; ikinci kez → yalnız mesaj ve
  "Yeniden dene". Kullanıcı arada yazar/durdurursa geri sayım iptal. Sayaç mesaj başına.
- [ ] **Step 5:** Model hakkında: Ad, Sürüm, Boyut ("N milyon parametre", `parametreSayisi/1e6` yuvarlak), Hafıza ("N parça"), Açık kalma süresi
  (`calismaSuresiMetni`), `uyari` + " Hafıza dolunca en eski mesajlar unutulur."
- [ ] **Step 6:** Sahte istemci aldığı `SohbetIstegi`'ni son istek olarak saklar ve "uzunluk" senaryosu ekler. `:mantik:test` + `:app:assembleDebug`
  yeşil. Commit: `F3: cevap ayarları, durum yazıları, kendiliğinden yeniden deneme`.

**F3 kontrol noktası:** Hızlı/Ayrıntılı ile gerçek cevap uzunluğu farkı; Yaratıcılık sabitlenince gövdede `sicaklik` (sahte istemcide son istek);
sıra yazıları (sahte sıra senaryosu); uzunluk notu; model hakkında.

## F4 — Hesap ve geri bildirim

### Task 11: Hesap ve geri bildirim modelleri (`:mantik`)

**Files:** Create `mantik/.../mantik/Hesap.kt`, `GeriBildirim.kt`; tests `HesapTest.kt`, `GeriBildirimTest.kt`;
Modify `SohbetDurumu.kt` (`SohbetMesaji` + `puan: Int? = null`, `paylasimId: Long? = null`)

**Interfaces:**
- Produces:
  - `@Serializable data class Kullanici(val id: String = "", val ad: String? = null, val durum: String = "etkin", val rol: String = "kullanici")`,
    `Riza(degerlendirme=false, egitim=false, onaylandi=false)`, `YasBilgisi(durum: String? = null, gerekli: Boolean = false)`,
    `Ben(kullanici, riza, yas, @SerialName("paylasim_sayisi") paylasimSayisi: Int = 0)`; `data class BenYaniti(val ben: Ben, val hak: HakBilgisi)`;
    `fun benCoz(json: String): BenYaniti` (aynı üst düzey JSON iki kez çözülür).
  - `@Serializable data class Cihaz(val id: String, val cihaz: String, @SerialName("son_kullanim") val sonKullanim: Long, @SerialName("bu_cihaz") val buCihaz: Boolean)`,
    `CihazListesi(sinir: Int = 3, cihazlar: List<Cihaz>)`; `fun sonKullanimMetni(sn: Long, simdi: Long, bolge: ZoneId): String` ("şimdi"/"bugün"/"dün"/tarih — `oturum.js`'ten).
  - `@Serializable data class PaylasimIstegi(...)` alanları sözleşmedeki gibi (`istemci_id`, `soru`, `cevap`, `kullanici_puani`, `tur`,
    `model_surum`, `ayar` (`sicaklik?`, `top_k`, `top_p`, `tekrar_cezasi`, `en_fazla_token`, `kaynakli`), `baglam`, `kaynaklar` (`baslik`,`kaynak`), `acik_onay?`).
  - `fun paylasimIstegi(d: SohbetDurumu, asistanId: Long, puan: Int?, modelSurum: String, acikOnay: Boolean): PaylasimIstegi?`
    — asistan TAMAM ve hemen önünde kullanıcı sorusu yoksa null; `baglam` = sorudan önceki en çok 6 mesaj (rol kullanici/asistan, ≤2000);
    `soru` ≤2000, `cevap` ≤4000; `kaynaklar` ≤8 (`baslik` ≤200, `kaynak` ≤40); `istemci_id` = `asistanId.toString()`.
  - `@Serializable data class PaylasimKaydi(val id: Long, @SerialName("istemci_id") val istemciId: String, val soru: String, val zaman: String,
    @SerialName("kullanici_puani") val kullaniciPuani: Int? = null, @SerialName("egitim_izni") val egitimIzni: Boolean = false)`.
  - `fun puanDegistir(eski: Int?, basilan: Int): Int?` (aynıya basınca null).
- [ ] **Step 1: Testler:** `ben_cozulur_hak_ile`, `eksik_alanlar_varsayilan`, `son_kullanim_metinleri`, `paylasim_baglam_en_cok_6`,
  `paylasim_sinirlari`, `bekleyen_cevap_paylasilamaz`, `puan_geri_alinir`, `acik_onay_yalniz_istenince` (false iken JSON'da yok).
- [ ] **Step 2:** `:mantik:test` yeşil. Commit: `F4: hesap ve geri bildirim modelleri`.

### Task 12: İstemci uçları (hesap, cihaz, rıza, paylaşım) ve ortak oturum durumu

**Files:** Modify `ag/KaanIstemci.kt`, `OkHttpKaanIstemci.kt`, `app/src/debug/.../SahteKaanIstemci.kt`, `KaanUygulamasi.kt`, `ekran/SohbetViewModel.kt`

**Interfaces:**
- `KaanIstemci`: `ben(): Sonuc<BenYaniti>` (eski `Sonuc<HakBilgisi>` yerine), `cihazlar(): Sonuc<CihazListesi>`, `cihazCikar(id: String): Sonuc<Unit>`,
  `rizaGonder(degerlendirme: Boolean, egitim: Boolean): Sonuc<Unit>`, `paylas(i: PaylasimIstegi): Sonuc<PaylasimSonucu>` (`id: Long`, `kullanici_puani`),
  `paylasimlar(): Sonuc<List<PaylasimKaydi>>` (`{kayitlar:[…]}`), `paylasimSil(id: Long): Sonuc<Unit>`, `tumPaylasimlariSil(): Sonuc<Unit>`.
- `KaanUygulamasi.ben: MutableStateFlow<Ben?>` — `SohbetViewModel.benYenile()` yazar; çıkışta null. Diğer ViewModel'ler buradan okur.
- [ ] **Step 1:** OkHttp uygulaması v1'in JSON çağrı yardımcısını kullanır (`DELETE` dahil); hata gövdesi v1 eşlemesiyle.
- [ ] **Step 2:** Sahte istemci: bir kullanıcı (`ad` "Deneme", `rol` "yonetici" — F7 için), rıza onaylanmamış, 2 cihaz, 3 paylaşım; uçlar bellekte değişir.
- [ ] **Step 3:** `:app:assembleDebug` yeşil. Commit: `F4: hesap, cihaz ve geri bildirim uçları`.

### Task 13: Hesap bölümü ve cihazlar

**Files:** Create `app/.../ekran/HesapViewModel.kt`; Modify `ekran/AyarlarSayfasi.kt`

**Interfaces:** `class HesapViewModel(uyg) : AndroidViewModel` — `durum: StateFlow<HesapDurumu>` (`ben`, `cihazlar`, `yukleniyor`, `hata`);
`cihazlariYukle()`, `cihazCikar(id)`.

- [ ] **Step 1:** Ayarlar "Hesap": "Davetli: <ad>" (ad yoksa "Davetli kullanıcı"), v1 hak ayrıntısı, "Cihazlar (n/3)": her satır cihaz adı +
  `sonKullanimMetni`; bu cihazda "Bu cihaz" etiketi; diğerlerinde "Çıkış yaptır" (onay penceresi), sonra liste yenilenir. Çıkış (v1 iki adımlı) burada.
- [ ] **Step 2:** `:app:assembleDebug` yeşil. Commit: `F4: hesap bölümü ve cihazlar`.

### Task 14: Geri bildirim arayüzü ve gezinme yığını

**Files:**
- Create: `app/.../ekran/Gezinme.kt`, `ekran/RizaPenceresi.kt`, `ekran/PaylasimlarEkrani.kt`
- Modify: `AnaEtkinlik.kt`, `ekran/MesajOgesi.kt`, `ekran/SohbetViewModel.kt`, `ekran/HesapViewModel.kt`, `ekran/AyarlarSayfasi.kt`, `depo/AyarDeposu.kt`

**Interfaces:**
- Produces: `sealed interface Sayfa { data object Sohbet; data object Paylasimlar; data object Basvuru; data class BasvuruDogrula(val jeton: String);
  data object Yas; data object Yonetim }`; `class GezinmeViewModel : ViewModel() { val yigin: StateFlow<List<Sayfa>>; fun ac(s: Sayfa); fun geri(): Boolean; fun koke() }`
  (`AnaEtkinlik` en üstteki sayfayı çizer, `BackHandler` → `geri()`; kök `Sohbet` ya da girişsizken giriş).
- `AyarDeposu.rizaSoruldu(kullaniciId): Boolean` / `rizaSorulduYaz(kullaniciId)`.
- [ ] **Step 1:** Rıza penceresi: `ben.riza.onaylandi == false` ve bu cihazda o hesap için sorulmadıysa, girişten sonra bir kez. Başlık ve metin
  `arayuz/dist/index.html` + `js/geri_bildirim.js`'teki pencereden aynen ("Kaan'ın gelişmesine yardım et", iki anahtar KAPALI, kişisel veri uyarısı);
  "Devam et" → `rizaGonder` + `benYenile`; kapatılırsa hiçbir şey gönderilmez, yalnız `rizaSorulduYaz`.
- [ ] **Step 2:** Cevap eylem satırına (yalnız TAMAM, girişli, `!ben.yas.gerekli`) `ThumbUp`/`ThumbDown`/"Değerlendirme için paylaş" (`Icons.Outlined.Outbox`). `riza.degerlendirme` açıksa: `bitti`'de kendiliğinden `paylas`; puan basınca aynı
  `istemci_id` ile yeniden gönderilir. Kapalıysa basınca menü: "Yalnızca bu cevabı gönder" (`acikOnay=true`) / "Hep paylaş" (rıza penceresini açar).
  Sonuç `puan`/`paylasimId` mesaja yazılır; paylaşılan cevapta "Paylaşıldı" + "Paylaşımı geri al" (`paylasimSil`). Ağ hatası not olarak gösterilir.
- [ ] **Step 3:** Ayarlar "Geri bildirim": iki anahtar (değişince `rizaGonder`), "Paylaştıkların (n)" → `Sayfa.Paylasimlar`: liste (soru, zaman,
  puan simgesi, "eğitime açık"), tek silme, "Tümünü sil" (onay). Boş: "Henüz paylaştığın cevap yok."
- [ ] **Step 4:** `:app:assembleDebug` yeşil. Commit: `F4: geri bildirim, rıza penceresi, paylaştıkların`.

**F4 kontrol noktası:** sahte istemciyle rıza akışı, puan ver/geri al, tek seferlik onay, paylaşım listesi/silme, cihaz çıkarma;
gerçek sunucuda yalnız `ben` ve `cihazlar` okunur (hesabı değiştiren iş gerçek sunucuda denenmez).

## F5 — Giriş ve paylaşma

### Task 15: Uygulama içi başvuru

**Files:** Create `mantik/.../mantik/Basvuru.kt` + test; `app/.../ekran/BasvuruEkrani.kt`, `ekran/BasvuruViewModel.kt`;
Modify `ag/*` (uçlar), `ekran/GirisEkrani.kt`

**Interfaces:**
- `:mantik`: `@Serializable data class BasvuruIstegi(val eposta: String, val ad: String? = null, val neden: String? = null, val riza: Boolean = true,
  @SerialName("web_sitesi") val webSitesi: String = "")`; `fun basvuruDenetle(eposta: String, riza: Boolean): String?` (hata metni ya da null;
  metinler `basvuru/basvuru.js`'ten aynen: "Geçerli bir e-posta adresi yaz." / "Devam etmek için onay kutusunu işaretle.").
- `KaanIstemci`: `basvur(i: BasvuruIstegi): Sonuc<String>` (sunucu `mesaj`), `basvuruDogrula(jeton: String): Sonuc<String>` (`durum`).
- [ ] **Step 1: Testler:** `eposta_denetimi` (boş, "a@b", "ad@alan.com", 255 karakter), `riza_zorunlu`, `bos_alanlar_gonderilmez` (ad/neden boşsa JSON'da yok).
- [ ] **Step 2:** Ekran `basvuru/index.html`'deki alan, etiket, yer tutucu, rıza metni ve başarı/hata başlıklarıyla ("Kaan beta'ya başvur",
  "E-postanı kontrol et", …); düğme "Başvur" / "Gönderiliyor…". Giriş ekranındaki "Davetin yok mu? Beta'ya başvur" → `Sayfa.Basvuru`.
  `Sayfa.BasvuruDogrula(jeton)`: açılınca doğrular; "Başvurun alındı" / "Başvurun zaten onaylandı" / "Bağlantı çalışmadı".
- [ ] **Step 3:** `:mantik:test` + `:app:assembleDebug` yeşil. Commit: `F5: uygulama içi başvuru`.

### Task 16: App Links ve "Kaan'a sor"

**Files:**
- Create: `mantik/.../mantik/GelenNiyet.kt` + test; `docs/assetlinks.json` (iskelet; parmak izlerini orkestratör doldurur)
- Modify: `AndroidManifest.xml`, `AnaEtkinlik.kt`, `ekran/SohbetViewModel.kt`, `ekran/GirisEkrani.kt`, `res/values/strings.xml`

**Interfaces:**
- `:mantik`: `sealed interface GelenNiyet { data class Davet(val kod: String); data class Dogrula(val jeton: String); data class Soru(val metin: String) }`;
  `fun baglantiCoz(sema: String?, alan: String?, yol: String?, sorgu: Map<String, String>): GelenNiyet?` (yalnız `https` +
  `kaan.tiyatrotist.com.tr`; yol `/` + `davet` → Davet (4–64 karakter); yol `/basvuru/` ya da `/basvuru` + `dogrula` → Dogrula (16–100);
  diğer null); `fun soruMetni(ham: CharSequence?): String?` (kırp, boşsa null, ≤2000).
- [ ] **Step 1: Testler:** `davet_baglantisi`, `dogrula_baglantisi`, `yabanci_alan_reddedilir`, `http_reddedilir`, `kisa_kod_reddedilir`,
  `soru_metni_kirpilir_ve_sinirlanir`, `bekleyen_metin_giristen_sonra` (ViewModel mantığı saf yardımcıya çıkarılır:
  `fun bekleyenMetniUygula(giris: Boolean, bekleyen: String?): Pair<String?, String?>` → (panele düşecek, bekleyen kalan)).
- [ ] **Step 2:** Manifest: `AnaEtkinlik` `launchMode="singleTask"`; `VIEW` + `BROWSABLE` + `autoVerify="true"`, `https`,
  `kaan.tiyatrotist.com.tr`, `path="/"` ve `pathPrefix="/basvuru"`; `PROCESS_TEXT` (`text/plain`) ve `SEND` (`text/plain`) süzgeçleri,
  etiket "Kaan'a sor" (`strings.xml` `kaan_a_sor`). `onCreate` + `onNewIntent` aynı işleyiciye; işlenen niyet `setIntent(Intent())` ile
  tüketilir (döndürmede iki kez işlenmez).
- [ ] **Step 3:** Davet: girişsizse kod alana yazılır ve giriş başlar; girişliyse not "Zaten giriş yaptın." Dogrula → `Sayfa.BasvuruDogrula`.
  Soru: yeni sohbet açılır, metin panele düşer (girişsizse girişten sonra), klavye açılmaz, kendiliğinden gönderilmez. `PROCESS_TEXT`'te
  `EXTRA_PROCESS_TEXT_READONLY` ne olursa olsun sonuç döndürülmez.
- [ ] **Step 4:** `docs/assetlinks.json`: `tr.com.tiyatrotist.kaan`, `delegate_permission/common.handle_all_urls`, parmak izi yerleri
  `"<DEBUG_SHA256>"`, `"<RELEASE_SHA256>"`.
- [ ] **Step 5:** `:mantik:test` + `:app:assembleDebug` yeşil. Commit: `F5: App Links ve Kaan'a sor`.

**F5 kontrol noktası (orkestratör):** adb ile `am start -a android.intent.action.VIEW -d "https://kaan.tiyatrotist.com.tr/?davet=..."`
(sahte kodla, sahte istemcide), `PROCESS_TEXT` ve `SEND` niyetleri; uygulama açıkken ve kapalıyken; döndürme. Parmak izlerini PC'de
`keytool -list -v` ile alıp `docs/assetlinks.json`'ı doldurur; BLUEPRINT §7'ye tasarım oturumu için istek notu düşer.

## F6 — Yaş doğrulama

### Task 17: Yaş akışı (`:mantik`) ve uçlar

**Files:** Create `mantik/.../mantik/YasAkisi.kt` + test; Modify `ag/*`

**Interfaces:**
- `@Serializable data class YasAdimi(val kod: String, val metin: String)`, `YasBaslangic(oturum: String, adimlar: List<YasAdimi>, sure: Int = 90,
  @SerialName("kalan_deneme") kalanDeneme: Int? = null)`, `KareYaniti(adim: Int? = null, yuz: Boolean = false, ipucu: String? = null, bitti: Boolean = false,
  oran: Float = 0f, sonuc: String? = null, @SerialName("kalan_deneme") kalanDeneme: Int? = null)`.
- `sealed interface YasDurumu { Riza; Basliyor; data class Adim(val sira: Int, val metin: String, val ipucu: String?, val oran: Float);
  data class Dogrulandi; data class Basarisiz(val kalanDeneme: Int?); data class Hata(val mesaj: String, val yenidenDenenebilir: Boolean) }`
  ve saf geçişler `fun yasBasladi(b: YasBaslangic): YasDurumu`, `fun kareSonrasi(d: YasDurumu, b: YasBaslangic, y: KareYaniti): YasDurumu`,
  `fun yasHatasi(h: Hata): YasDurumu` (`gecersiz_kare` → durum değişmez sinyali: null döner; `deneme_bitti`, `riza_gerekli`, `gecersiz_durum`,
  `oturum_yok` → Hata; yenidenDenenebilir yalnız `oturum_yok`).
- `KaanIstemci`: `yasBaslat(): Sonuc<YasBaslangic>` (`{riza:true}`), `yasKare(oturum: String, jpeg: ByteArray): Sonuc<KareYaniti>`
  (`Content-Type: image/jpeg`, sorgu `o=`; gövde 1000 B–400 KB dışındaysa göndermeden atla).
- [ ] **Step 1: Testler:** `baslayinca_ilk_adim`, `oran_ve_ipucu_yansir`, `sonuc_dogrulandi`, `sonuc_basarisiz_kalan_deneme`,
  `gecersiz_kare_durumu_bozmaz`, `deneme_bitti_hata`, `oturum_yok_yeniden_denenebilir`.
- [ ] **Step 2:** Sahte istemci: 3 adımı 10'ar karede ilerletip "dogrulandi" döner. `:mantik:test` + `:app:assembleDebug` yeşil.
  Commit: `F6: yaş doğrulama akışı ve uçlar`.

### Task 18: Yaş doğrulama ekranı (CameraX)

**Files:** Modify `gradle/libs.versions.toml`, `app/build.gradle.kts`, `AndroidManifest.xml` (`CAMERA`, `uses-feature camera.front required=false`);
Create `app/.../ekran/YasEkrani.kt`, `ekran/YasViewModel.kt`, `kamera/KareYakalayici.kt`;
Modify `ekran/SohbetEkrani.kt`/`MesajOgesi.kt` ("Web'de doğrula" → "Yaşını doğrula" → `Sayfa.Yas`; `ben.yas.gerekli` iken panelin
  üstünde kalıcı not + aynı düğme)

**Interfaces:** `class KareYakalayici(context, yasamDongusu: LifecycleOwner)` — ön kamera `Preview` + `ImageAnalysis`
(`STRATEGY_KEEP_ONLY_LATEST`), 200 ms'den sık kare vermez; `fun kareler(): Flow<ByteArray>` (480 px genişliğe ölçek, JPEG 80, yalnız bellek);
`fun kapat()`.
- [ ] **Step 1:** Ekran: başlık "Kısa bir yaş doğrulaması", açıklama ve rıza metni `arayuz/dist/index.html` ve `js/oturum.js` yaş bölümünden
  aynen ("Ayrıntılar" bağlantısı `https://kaan.tiyatrotist.com.tr/tanitim/gizlilik.html#yas` — izinli alan); kutu işaretlenmeden "Kamerayı aç" kapalı.
- [ ] **Step 2:** Basınca izin; red → "Kamera izni olmadan doğrulama yapılamaz." + "Ayarları aç". İzinle `yasBaslat` → önizleme dairesel kırpılmış,
  çevresinde 60 çizgili halka (`oran` kadarı vurgu rengi), büyük komut metni (`aria-live` karşılığı `liveRegion = Assertive`), `ipucu`.
  Kareler sırayla gönderilir (bir istek bitmeden yenisi yok). Sonuçta kamera kapanır; "dogrulandi" → `benYenile` ve sohbete dön (tik animasyonu);
  "basarisiz" → "Doğrulanamadı" + kalan deneme + "Yeniden dene"; Hata → mesaj.
- [ ] **Step 3:** Ekrandan çıkışta (geri, arka plan) kamera ve istek iptal; hiçbir kare diske yazılmaz.
- [ ] **Step 4:** `:app:assembleDebug` yeşil. Commit: `F6: yaş doğrulama ekranı`.

**F6 kontrol noktası:** sahte istemcide uçtan uca; izin reddi; arka plana geçiş. Gerçek sunucuda yalnız kurucu isterse kendi yönetici hesabıyla
(yönetici muaf) — denenmez; kamera önizlemesi ve kare boyutu sahteyle doğrulanır.

## F7 — Yönetim paneli

### Task 19: Yönetim modelleri ve yardımcıları (`:mantik`)

**Files:** Create `mantik/.../mantik/yonetim/YonetimModelleri.kt`, `YonetimYardimci.kt` + tests

**Interfaces:**
- Modeller (alan adları ve türleri `kapi/yonetim.py`, `geri_bildirim.py`, `basvuru.py` yanıtlarından; bilinmeyen alan yok sayılır):
  `DegerlendirmeKaydi`, `DegerlendirmeListesi(kayitlar, toplam, secenekler{surumler, turler, etiketler, senaryoKategorileri})`,
  `DegerlendirmeIstegi(durum, dogruluk: Int?, dogallik: Int?, hataEtiketleri, idealCevap, not, senaryoKategori: String?, senaryoNotu)`,
  `SurumOzeti` + `OzetYaniti(surumler, etiketler: Map<String,Int>, formul)`, `OlcumYaniti` (`test`, `gercek`, `olcuModulu`),
  `YonetimKullanici`, `Davet`, `KullanicilarYaniti(kullanicilar, davetler, gunler, varsayilanToken, betaAcik)`,
  `KullaniciDegisikligi(tokenGunluk: Int?/null-gönder ayrımı, durum?, rol?)`, `DavetIstegi(adet=1, kullanim, tokenGunluk?, notu, yonetici)`,
  `Basvuru`, `BasvurularYaniti(basvurular, sayilar, kontenjan, postaBugun, postaSiniri, postaHazir)`.
- Etiket eşlemeleri (sitedeki `yonetim.js`/`kullanicilar.js`/`basvurular.js`'ten aynen): `DURUM_ETIKETI`, `TUR_ETIKETI`, `DOGRULUK` (0 Yanlış, 1 Kısmen,
  2 Doğru, 9 Değerlendirilemez), `HATA_ETIKETLERI` (9 adet), `SENARYO_KATEGORILERI` (10 adet), `BASVURU_DURUMU`.
- `fun goreliZaman(epochSn: Long?, simdi: Long, bolge: ZoneId): String` ("hiç"/"şimdi"/"N dk önce"/"N sa önce"/tarih).
- `fun degerlendirmeDenetle(i: DegerlendirmeIstegi): String?` ("Önce doğruluğu seç." — durum degerlendirildi ve dogruluk null).
- `fun kaydedildiktenSonra(liste: List<DegerlendirmeKaydi>, i: Int, guncel: DegerlendirmeKaydi, filtreDurum: String): Pair<List<…>, Int?>`
  (filtre hâlâ uyuyorsa yerinde değiştir, sonraki seçili; uymuyorsa listeden çıkar, sonraki/önceki seçili; boşsa null).
- `fun kartEylemleri(k: YonetimKullanici): Set<KartEylemi>` (`ben==true` ise yalnız `HAK`; değilse HAK, ASKIYA_AL|ETKINLESTIR, ROL, SIL).
- `fun davetBaglantisi(kod: String): String` = `https://kaan.tiyatrotist.com.tr/?davet=$kod`.
- `fun oranMetni(o: Double?): String` ("%NN" / "—").
- [ ] **Step 1: Testler:** her model için sitedeki örnek yanıt biçiminde bir JSON parçası çözülür (`*_cozulur`); `goreli_zaman`,
  `dogruluksuz_degerlendirilemez`, `atla_dogruluk_istemez`, `kayit_sonrasi_yerinde`, `kayit_sonrasi_listeden_cikar`, `son_kayit_sonrasi_null`,
  `kendi_kartinda_tehlikeli_is_yok`, `hak_null_varsayilana_doner` (`KullaniciDegisikligi` JSON'da `"token_gunluk":null` YAZILIR — `explicitNulls`
  bu sınıf için açık bir serileştiriciyle), `davet_baglantisi`.
- [ ] **Step 2:** `:mantik:test` yeşil. Commit: `F7: yönetim modelleri ve yardımcıları`.

### Task 20: Yönetim istemcisi

**Files:** Create `app/.../ag/YonetimIstemci.kt`, `ag/OkHttpYonetimIstemci.kt`, `app/src/debug/.../SahteYonetimIstemci.kt`;
Modify `ag/KaanIstemci.kt` (+ `val yonetim: YonetimIstemci`), `OkHttpKaanIstemci.kt` (JSON çağrı yardımcısı `internal` olur), release sahte iskeleti

**Interfaces:** `interface YonetimIstemci` — `liste(durum, surum?, tur?, once: Long?, sinir = 30)`, `degerlendir(id, istek)`, `ozet()`, `olcumler()`,
`senaryoCsv(): Sonuc<ByteArray>`, `kullanicilar()`, `kullaniciDegistir(id, degisiklik)`, `kullaniciSil(id)`, `davetOlustur(istek): Sonuc<List<String>>`,
`davetIptal(kodOzet)`, `varsayilanHak(token)`, `basvurular()`, `basvuruKarar(id, karar: String, bildir: Boolean)`, `kontenjan(n)`, `basvuruSil(id)` —
yollar `/v1/yonetim/...` (yönetim envanteri: `kapi/yonetim.py`, `geri_bildirim.py:369-467`, `basvuru.py:220-295`).
- [ ] **Step 1:** Uygula; yanıtlar bellekte, önbellek yok. Sahte: 5 kayıt, 3 kullanıcı (biri `ben`), 2 davet, 4 başvuru, 2 sürüm özeti; değiştiren
  çağrılar bellekte uygulanır; `davetOlustur` "KAAN-TEST-0001" döner.
- [ ] **Step 2:** `:app:assembleDebug` yeşil. Commit: `F7: yönetim istemcisi`.

### Task 21: Yönetim kabuğu ve Değerlendir sekmesi

**Files:** Create `app/.../yonetim/YonetimEkrani.kt`, `yonetim/YonetimViewModel.kt`, `yonetim/DegerlendirSekmesi.kt`, `yonetim/KayitAyrintisi.kt`;
Modify `ekran/AyarlarSayfasi.kt` ("Yönetim paneli" satırı, yalnız `rol=="yonetici"`), `AnaEtkinlik.kt` (`Sayfa.Yonetim`)

- [ ] **Step 1:** Kabuk: üstte "Yönetim" + geri; sekmeler Değerlendir · Kullanıcılar · Sürümler · Başvurular (`PrimaryScrollableTabRow`).
  `yetki_yok` → "Bu sayfa yalnızca yöneticiler içindir." Her sekmede yükleniyor / hata (sunucu mesajı + "Tekrar dene") / boş durumu.
- [ ] **Step 2:** Değerlendir: süzgeç çipleri (Durum segmenti, Sürüm ve Tür açılır menüleri), "{n} kayıt", liste satırı (soru, çipler, zaman),
  sonda "Daha fazla yükle" (`once` = son id; yüklenen ≥ toplam ise gizli). Satıra dokununca ayrıntı (geniş ekranda ≥840 dp sağ bölmede,
  dar ekranda tam sayfa). Boş metinler sitedeki gibi.
- [ ] **Step 3:** Ayrıntı + form: çipler, "Önceki mesajlar (n)" açılır, Soru, Kaan'ın cevabı, otomatik ölçüler, kaynaklar, kullanıcı çipi (dokununca
  kimliği kopyalar); form kayıttan önceden doldurulur; Doğruluk segmenti, Doğallık 1–5, hata etiketi çipleri, İdeal cevap (+ "Kaan'ın cevabından
  başla"), Not, Senaryo adayı açılır menüsü ("Aday değil" varsayılan) + senaryo notu; "Kaydet ve sonraki" / "Atla" / "Bekleyene al" (durum yeni değilse).
  Kayıt sonrası `kaydedildiktenSonra`.
- [ ] **Step 4:** `:app:assembleDebug` yeşil. Commit: `F7: yönetim kabuğu ve değerlendirme`.

### Task 22: Kullanıcılar sekmesi (davetler, varsayılan hak)

**Files:** Create `app/.../yonetim/KullanicilarSekmesi.kt`; Modify `yonetim/YonetimViewModel.kt`

- [ ] **Step 1:** Kullanıcı kartları (sitedeki `kullanicilar.js` alanları ve metinleri): ad + kimlik çipi (kopyala), yönetici/askıda çipleri,
  cihaz çipi, son görülme, rıza çipleri, bugünkü hak çubuğu (≥%90 hata rengi), son 7 gün mini çubukları, istatistikler.
  Eylemler `kartEylemleri`'ne göre: Günlük hak alanı + Kaydet (boş = varsayılan); Askıya al/Etkinleştir, Yönetici yap/kaldır, Hesabı sil — hepsi onay
  penceresiyle (silmede "Hesap ve paylaştıkları kalıcı olarak silinir." uyarısı). Kendi kartında "Bu sensin".
- [ ] **Step 2:** Davetler: form (Kaç kişi 1–20, Günlük hak, Not ≤60, Yönetici kutusu) + "Davet oluştur"; dönen kod tek seferlik kartta (sitedeki uyarı metni,
  "Kopyala", "Davet bağlantısını kopyala" → `davetBaglantisi`); kod yalnız ViewModel belleğinde, sekmeden/ekrandan çıkınca silinir.
  Liste: not, kalan yer / "kullanıldı", hak, tarih; "İptal" (onaylı, yalnız kalan > 0).
- [ ] **Step 3:** Varsayılan günlük hak (100–1.000.000, "≈ N cevap") + Kaydet; "beta açık/kapalı" salt-okunur çip.
- [ ] **Step 4:** `:app:assembleDebug` yeşil. Commit: `F7: kullanıcılar ve davetler`.

### Task 23: Sürümler sekmesi

**Files:** Create `app/.../yonetim/SurumlerSekmesi.kt`; Modify `yonetim/YonetimViewModel.kt`

- [ ] **Step 1:** `ozet` + `olcumler` paralel (`olcumler` hatası yutulur). Sürüm kartı: başlık (`?` → "Sürümü bilinmeyen"), büyük "% doğruluk",
  yığılmış çubuk (doğru `tamam`, kısmen `vurgu`, yanlış `hata`, belirsiz `cizgiGuclu`), istatistik satırları, tür tablosu (birden çok tür varsa),
  konuşma ölçüleri tablosu (Döngü, 3'lü tekrar, Çeşitlilik, Aynı cevap, Ort. uzunluk; daha iyi yön sitedeki gibi). "Hata etiketleri" yatay çubuklar.
  Altta formül satırı; `olcuModulu == false` notu. Boş: "Henüz ölçüm ya da paylaşılan cevap yok."
- [ ] **Step 2:** "Senaryo adaylarını kaydet (CSV)" → `senaryoCsv()` → `CreateDocument("text/csv")`, ad `kaan-senaryo-adaylari.csv`; baytlar aynen (BOM korunur).
- [ ] **Step 3:** `:app:assembleDebug` yeşil. Commit: `F7: sürüm ölçümleri`.

### Task 24: Başvurular sekmesi

**Files:** Create `app/.../yonetim/BasvurularSekmesi.kt`; Modify `yonetim/YonetimViewModel.kt`

- [ ] **Step 1:** Üst: sayaç çipleri, "Bugün gönderilen posta: x/80", posta kapalı uyarı çipi. Kontenjan bloğu ("{dolu} / {sinir} kişi", açıklama satırı,
  boş yer çipi, çubuk, Kontenjan alanı 1–10.000 + Kaydet, bekleyen/boş yer ipucu). Alt not (48 saat / 30 gün metni sitedeki gibi).
- [ ] **Step 2:** Kart: ad ("Adsız"), durum çipi, onaylıda davet kullanıldı/kullanılmadı, e-posta, göreli zaman, neden ya da "Not yazmamış.".
  Eylemler: "Onayla ve davet gönder" (bekliyor/reddedildi; kontenjan doluysa kapalı + açıklama), "Reddet", "Reddet ve bildir", "Sil" — Onayla ve
  ikisi Reddet onay penceresiyle (e-posta gittiği söylenir), Sil onaylı. Sonuç bildirimleri sitedeki metinlerle (Snackbar).
- [ ] **Step 3:** Toplu onay: yalnız bekleyen kartlarda seçim kutusu, "Bekleyenlerin tümü (n)", "Seçilenleri onayla (n)" → onay penceresi
  (seçilen > boş yer ise uyarı) → sırayla, "Gönderiliyor… i/n", ilk hatada durur ve sitedeki özet metni.
- [ ] **Step 4:** `:app:assembleDebug` yeşil. Commit: `F7: başvurular`.

**F7 kontrol noktası:** sahte istemcide tüm sekmeler ve tehlikeli işlerin onay pencereleri; gerçek sunucuda yalnız okuma (liste, özet, kullanıcılar,
başvurular) ekran görüntüsüyle; kendi kartında tehlikeli düğme yok.

## F8 — Kapanış

### Task 25: Sürüm, belgeler

**Files:** Modify `app/build.gradle.kts` (`versionCode 2`, `versionName "0.2.0"`), `README.md`, `docs/YAYIN.md` (kamera izni, App Links ve
`assetlinks.json` adımı, R8 deneme listesine yeni ekranlar), `app/proguard-rules.pro` (yeni `@Serializable` sınıfları için gerekirse)

- [ ] **Step 1:** `kaan-pc "gradlew.bat :mantik:test :app:assembleDebug :app:assembleRelease --console=plain"` — release imzasız derlenir (R8 hatası yok).
- [ ] **Step 2:** Commit: `F8: sürüm 0.2.0, belgeler`.

## Orkestratör notları
- Her F sonunda: `kaan-pc "gradlew.bat :app:installDebug --console=plain"`, tablette deneme (adb), sonuç deftere; kusur → düzeltme ajanı.
- F5 sonunda: parmak izleri → `docs/assetlinks.json`; BLUEPRINT §7'ye "tasarım oturumuna istek: `dist/.well-known/assetlinks.json` + nginx
  `location = /.well-known/assetlinks.json` (application/json)" notu. Sitedeki dosyaya DOKUNULMAZ.
- F7 sonunda bütün dal incelemesi (en yetenekli model değil, kullanıcı kararı gereği Sonnet), tek düzeltme turu, F8.
- Bitince: `GELISTIRME_GUNLUGU.md` → tarih → `### Mobil`; BLUEPRINT §7 Sıra satırı.
