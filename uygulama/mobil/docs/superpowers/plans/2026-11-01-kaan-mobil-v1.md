# Kaan Android v1 — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Davetli kullanıcıların Kaan'la yazarak ve cihaz içi sesle konuşabildiği, cevabı sesli okuyabilen, Gemini tarzı alt panelli Android uygulaması.

**Architecture:** İki Gradle modülü: `:mantik` (saf Kotlin/JVM; API modelleri, akış olayları, sohbet/ses durum makineleri, cümle bölücü — JUnit'li) ve `:app` (Compose arayüz, OkHttp ağ katmanı, Android ses API'leri). Sunucu değişmez; web'le aynı `/v1` sözleşmesi.

**Tech Stack:** Kotlin 2.0.21, AGP 8.7.3, Gradle 8.11.1, Compose BOM 2024.12.01 (Material 3 + material-icons-extended), OkHttp 4.12.0 + okhttp-sse, kotlinx.serialization 1.7.3, kotlinx.coroutines 1.9.0, lifecycle 2.8.7, kotlin-test-junit.

**Spec:** `docs/superpowers/specs/2026-11-01-kaan-mobil-tasarim.md` (onaylı). Sözleşme: `<kok>/products/ARAYUZ_KURALLARI.md`.

## Yürütme düzeni (bu projeye özgü — önce oku)
- **Sunucuda derleyici YOK** (kullanıcı kararı). Ajanlar Kotlin'i derleyemez/koşturamaz. Her görevde "çalıştır" adımları
  **kurucu'nın bilgisayarında, kilometre taşı (M) sonunda toplu** yapılır. Ajan testi önce yazar, sonra kodu; "doğrulanmadı" diye raporlar.
- Ajanlar **Sonnet** (`model: "sonnet"`). Her görevden sonra gözden geçirme ajanı (Sonnet) kodu spesifikasyona ve bu plana göre okur:
  derleme hatası avı (eksik import, yanlış tip, API düzeyi), adların Interfaces bloklarıyla eşleşmesi.
- **Kontrol noktası** (her M sonu): orkestratör kurucu'ya komutları ve elle deneme listesini verir; çıktı/hata gelince düzeltme
  ajanına aynen iletilir. Kontrol noktası geçmeden sonraki M başlamaz.
- Depo: `<kok>/products/mobil` (dal `ana`). Commit mesajları Türkçe, kısa; sonuna `Co-Authored-By` satırı.
- Paket: `tr.com.tiyatrotist.kaan` (uygulama), `tr.com.tiyatrotist.kaan.mantik` (mantık). `applicationId` ilk beta APK'sından sonra değişmez.

## Global Constraints
- minSdk **33**, targetSdk/compileSdk **35**, JVM toolchain **17**.
- İzinler yalnız `INTERNET` ve `RECORD_AUDIO`. `android:allowBackup="false"`, `android:dataExtractionRules` boş kurallar.
- `API_TABANI = "https://kaan.tiyatrotist.com.tr/v1"` (BuildConfig alanı). `User-Agent: KaanAndroid/<versionName> (Android <Build.VERSION.RELEASE>)`.
- `/v1/sohbet` isteğinde **yalnız** `mesajlar` ve `"akis": true`; `sicaklik`, `kaynakli`, `model`, `en_fazla_token` gönderilmez (kapı 120 uygular).
- `mesajlar` 1–20 adet, her `icerik` ≤ 2000 karakter; kullanıcı girdisi 2000 karakterle sınırlı.
- Bulut konuşma tanıyıcısı **asla**: yalnız `SpeechRecognizer.createOnDeviceSpeechRecognizer`. TTS yalnız `isNetworkConnectionRequired == false` Türkçe ses.
- Model çıktısı düz `Text`; HTML/Markdown işlenmez. Bağlantı yalnız `tr.wikipedia.org`, `tr.wiktionary.org`, `tr.wikisource.org`.
- Her metin Türkçe; büyük/küçük harf `Locale("tr", "TR")` ile. "yapay zekâ" yazımı. Emoji yok.
- Kalıcı uyarı: `/v1/model` → `uyari`; gizlenemez, kapatılamaz.
- Ek bağımlılık eklenmez (Room, Hilt, Retrofit, DataStore, analitik, çökme raporlayıcı YOK). Ayarlar `SharedPreferences`.
- Renkler (web `tokenlar.css`): açık `zemin #F3F4F4, yuzey #FCFCFC, yuzey2 #E7E9E9, murekkep #1A1C1D, murekkep2 #586062, cizgi #DADDDD,
  sinir #868D8F, vurgu #066B65, vurguUstu #F0FFFD, mercan #E4572E, hata #B3361A`; koyu `zemin #17181A, yuzey #1F2123, yuzey2 #292C2E,
  murekkep #ECEFEF, murekkep2 #A2A8AB, cizgi #2D3032, sinir #6F767A, vurgu #4FD0BF, vurguUstu #06201D, mercan #FF7A55, hata #FF8F6D`.
- Yazı: cevaplar `FontFamily.Serif` (Android'de Noto Serif = web'deki), arayüz varsayılan sans.
- Hareket: tek yay `spring(dampingRatio = 0.8f, stiffness = Spring.StiffnessMediumLow)`; sistem animasyon ölçeği 0 ise `snap()`.
- Adlar Türkçe ASCII (`gonder`, `AkisOlayi`), yorumlar Türkçe, her dosya başında 1–2 satır amaç.

## Review Focus
1. **Uygulama akış ortasında öldürülür** → kayıtlı son cevap `AKIYOR` kalır; açılışta "(bağlantı koptu)" olmalı, sonsuz "yazıyor" değil. → Task 4 `yuklemeSonrasiOnar` testi.
2. **Hak dolu / yaş doğrulaması gibi akış öncesi HTTP hatası** → boş asistan mesajı geçmişe girip sonraki isteği bozmamalı. → Task 4 `bos_hatali_cevap_gecmise_girmez` testi.
3. **Uzun sohbet / uzun dikte** → 21+ mesaj ya da 2000+ karakter sunucuda 422 olmamalı. → Task 4 `istek_son_20_ve_2000_sinir` testi.
4. **Türkçe büyük harfli kısaltma** ("Örn.", "DR.") cümle bölücüyü bölmemeli; okuma yarım cümleyle başlamamalı. → Task 6 testi.
5. **Çevrimdışı açılış** (uçak kipi) → kullanıcı çıkışa atılmamalı; yalnız `giris_gerekli` girişe döndürür. → Task 2 `baglanti_girise_dondurmez` testi + Task 9 kuralı.

---

## M0 — İskelet

### Task 1: Gradle projesi, tema, boş ekran

**Files:**
- Create: `settings.gradle.kts`, `build.gradle.kts`, `gradle.properties`, `gradle/libs.versions.toml`,
  `gradle/wrapper/gradle-wrapper.properties`, `gradle/wrapper/gradle-wrapper.jar`, `gradlew`, `gradlew.bat`, `.gitignore`
- Create: `mantik/build.gradle.kts`, `app/build.gradle.kts`, `app/proguard-rules.pro`
- Create: `app/src/main/AndroidManifest.xml`, `app/src/main/res/xml/veri_cikarma.xml`, `app/src/main/res/values/strings.xml`,
  `app/src/main/res/values/themes.xml`, `app/src/main/res/mipmap-anydpi/ic_launcher.xml` (+ ön plan vektörü: firuze zeminde beyaz "K")
- Create: `app/src/main/kotlin/tr/com/tiyatrotist/kaan/AnaEtkinlik.kt`, `.../tema/Renkler.kt`, `.../tema/KaanTema.kt`, `.../tema/Hareket.kt`
- Create: `README.md` (klonlama, Android Studio'da açma, `./gradlew :mantik:test`, `./gradlew :app:assembleDebug`)

**Interfaces:**
- Produces: `KaanTema(tema: Tema, icerik: @Composable () -> Unit)`; `object KaanRenkleri` (açık/koyu `ColorScheme` + ek renkler
  `LocalKaanRenk` ile: `murekkep2, cizgi, sinir, mercan, vurgu, vurguUstu, hata`); `@Composable fun <T> kaanGecis(): AnimationSpec<T>`
  (yay ya da `snap()`); `fun animasyonlarKapali(context: Context): Boolean` (`Settings.Global.ANIMATOR_DURATION_SCALE == 0f`).
- `enum class Tema { SISTEM, ACIK, KOYU }` — **`:mantik`'te**, bu görevde oluşturulan `mantik/src/main/kotlin/tr/com/tiyatrotist/kaan/mantik/Ayarlar.kt`
  dosyasında (Task 5 aynı dosyaya `OtomatikOkuma` ekler).

- [ ] **Step 1:** Sürüm kataloğunu Tech Stack'teki sürümlerle yaz. `:mantik` eklentileri `kotlin("jvm")` + `kotlin("plugin.serialization")`;
  `:app` eklentileri `com.android.application`, `kotlin("android")`, `kotlin("plugin.compose")`, `kotlin("plugin.serialization")`.
  `:app` `implementation(project(":mantik"))`. `buildConfig = true`; `API_TABANI` BuildConfig alanı. Release'de `isMinifyEnabled = true`.
- [ ] **Step 2:** Sarmalayıcıyı resmî kaynaktan indir ve doğrula (uydurma jar YASAK):
  ```bash
  curl -fsSL -o gradle/wrapper/gradle-wrapper.jar https://raw.githubusercontent.com/gradle/gradle/v8.11.1/gradle/wrapper/gradle-wrapper.jar
  curl -fsSL -o gradlew https://raw.githubusercontent.com/gradle/gradle/v8.11.1/gradlew && chmod +x gradlew
  curl -fsSL -o gradlew.bat https://raw.githubusercontent.com/gradle/gradle/v8.11.1/gradlew.bat
  echo "$(curl -fsSL https://services.gradle.org/distributions/gradle-8.11.1-wrapper.jar.sha256)  gradle/wrapper/gradle-wrapper.jar" | sha256sum -c
  ```
  Beklenen: `gradle/wrapper/gradle-wrapper.jar: OK` (Türkçe yerelde `TAMAM`). `gradle-wrapper.properties`: `distributionUrl` 8.11.1-bin +
  `distributionSha256Sum` (`gradle-8.11.1-bin.zip.sha256`'dan).
- [ ] **Step 3:** Manifest: Global Constraints'teki izinler, `allowBackup=false`, `dataExtractionRules=@xml/veri_cikarma` (bulut ve cihaz
  aktarımında her şey hariç), `usesCleartextTraffic=false`, tek etkinlik `AnaEtkinlik` (`windowSoftInputMode=adjustResize`),
  `<queries>` içinde `android.speech.RecognitionService` ve `android.intent.action.TTS_SERVICE` (API 30+ paket görünürlüğü).
- [ ] **Step 4:** `AnaEtkinlik`: `enableEdgeToEdge()`, `KaanTema(Tema.SISTEM)` içinde ortada "Kaan" (vurgu rengi, 40 sp).
- [ ] **Step 5:** `.gitignore`: `build/`, `.gradle/`, `local.properties`, `.idea/`, `*.jks`, `*.keystore`, `imza.properties`.
- [ ] **Step 6:** Commit: `M0: Gradle iskeleti, tema, boş ekran`.

### ✅ Kontrol noktası M0 (kurucu)
1. `git clone tserver@<sunucu-ip>:<kok>/products/mobil kaan-mobil` → Android Studio → Open → Gradle eşitlemesi biter.
2. Telefonda (USB hata ayıklama) Run → firuze "Kaan" yazısı; koyu temada da okunur.
3. Studio "AGP yükselt" önerirse **şimdilik reddet** (sürümler planla sabit).

---

## M1 — `:mantik` (saf Kotlin, testli)
Kaynak kökü `mantik/src/main/kotlin/tr/com/tiyatrotist/kaan/mantik/`, test kökü `mantik/src/test/kotlin/tr/com/tiyatrotist/kaan/mantik/`.

### Task 2: API modelleri ve hata eşleme

**Files:** Create `ApiModelleri.kt`, `HataEslesme.kt`; Test `HataEslesmeTest.kt`, `ApiModelleriTest.kt`

**Interfaces — Produces:**
```kotlin
val KaanJson: Json   // ignoreUnknownKeys = true, explicitNulls = false, encodeDefaults = true
@Serializable data class Mesaj(val rol: String, val icerik: String)              // "kullanici" | "asistan"
@Serializable data class SohbetIstegi(val mesajlar: List<Mesaj>, val akis: Boolean = true)
@Serializable data class Kaynak(val baslik: String, val kaynak: String = "Vikipedi")   // sunucunun "metin" alanı bilerek atılır
@Serializable data class Saglik(val durum: String, val mesgul: Boolean = false, val dinleniyor: Boolean = false)
@Serializable data class ModelBilgisi(val ad: String = "Kaan", val surum: String = "", val uyari: String = "")
@Serializable data class HakBilgisi(@SerialName("token_toplam") val tokenToplam: Int, @SerialName("token_kalan") val tokenKalan: Int,
    @SerialName("token_kullanilan") val tokenKullanilan: Int, @SerialName("mesaj_bugun") val mesajBugun: Int = 0,
    @SerialName("tahmini_cevap") val tahminiCevap: Int = 0, val yenilenme: String = "")   // /v1/ben ve /v1/oturum/davet gövdesinin üst düzeyinden
@Serializable data class Hata(val kod: String, val mesaj: String, val yenilenme: String? = null)
sealed interface Sonuc<out T> { data class Basarili<T>(val deger: T) : Sonuc<T>; data class Basarisiz(val hata: Hata) : Sonuc<Nothing> }
fun hataGovdesiCoz(govde: String?): Hata   // {"hata":{...}} değilse BILINMEYEN_HATA
val BILINMEYEN_HATA = Hata("bilinmeyen", "Kaan'a şu an ulaşılamıyor. Biraz sonra tekrar dene.")
val KOPMA_HATASI = Hata("baglanti_koptu", "Bağlantı koptu.")
enum class HataTepkisi { GIRISE_DON, KOTA, BILGI, MESGUL, YAS_DOGRULAMA, BAGLANTI, YALNIZ_MESAJ }
fun tepki(kod: String): HataTepkisi
```

- [ ] **Step 1: Testler**
```kotlin
@Test fun eslemeler() {
  assertEquals(HataTepkisi.GIRISE_DON, tepki("giris_gerekli")); assertEquals(HataTepkisi.KOTA, tepki("kota_doldu"))
  listOf("dinleniyor", "bakimda", "hazir_degil").forEach { assertEquals(HataTepkisi.BILGI, tepki(it)) }
  assertEquals(HataTepkisi.MESGUL, tepki("mesgul")); assertEquals(HataTepkisi.YAS_DOGRULAMA, tepki("yas_dogrulama"))
  assertEquals(HataTepkisi.YALNIZ_MESAJ, tepki("davet_gecersiz")); assertEquals(HataTepkisi.YALNIZ_MESAJ, tepki("yeni_bir_kod"))
}
@Test fun baglanti_girise_dondurmez() { assertEquals(HataTepkisi.BAGLANTI, tepki("baglanti_koptu")) }
@Test fun hata_govdesi() {
  assertEquals(Hata("kota_doldu", "Bugünkü kullanım hakkın doldu.", "2026-11-02T00:00:00+03:00"),
    hataGovdesiCoz("""{"hata":{"kod":"kota_doldu","mesaj":"Bugünkü kullanım hakkın doldu.","yenilenme":"2026-11-02T00:00:00+03:00"}}"""))
  assertEquals(BILINMEYEN_HATA, hataGovdesiCoz("<html>502</html>")); assertEquals(BILINMEYEN_HATA, hataGovdesiCoz(null))
}
@Test fun hak_ust_duzeyden_okunur() {   // /v1/ben gövdesi: kullanici + riza + yas + hak alanları yan yana
  val h = KaanJson.decodeFromString<HakBilgisi>("""{"kullanici":{"id":"k_1"},"token_toplam":6000,"token_kalan":4500,
    "token_kullanilan":1500,"mesaj_bugun":9,"tahmini_cevap":30,"yenilenme":"2026-11-02T00:00:00+03:00","riza":{}}""")
  assertEquals(4500, h.tokenKalan)
}
@Test fun istek_yalniz_mesajlar_ve_akis() {
  assertEquals("""{"mesajlar":[{"rol":"kullanici","icerik":"Merhaba"}],"akis":true}""",
    KaanJson.encodeToString(SohbetIstegi(listOf(Mesaj("kullanici", "Merhaba")))))
}
```
- [ ] **Step 2:** `ApiModelleri.kt` ve `HataEslesme.kt`'yi Interfaces'teki imzalarla yaz.
- [ ] **Step 3:** Commit: `M1: API modelleri ve hata eşleme`.

### Task 3: Akış olayı çözücü

**Files:** Create `AkisOlayi.kt`; Test `AkisOlayiTest.kt`

SSE çerçeveleme (satır, `: canli` nabzı, boş satır) **okhttp-sse'nin işidir**; burada yalnız bir olayın `data` JSON'u çözülür.

**Interfaces — Produces:**
```kotlin
sealed interface AkisOlayi {
  data class Kaynaklar(val liste: List<Kaynak>) : AkisOlayi
  data class Sira(val n: Int) : AkisOlayi
  data class Parca(val metin: String) : AkisOlayi
  data class Bitti(val bitisNedeni: String?, val tur: String?, val niyet: String?, val gorevli: String?) : AkisOlayi
  data class HataOlayi(val hata: Hata) : AkisOlayi
  data object Kirpildi : AkisOlayi      // istemci üretir: yanıt başlığı X-Kapi-Kirpildi: 1
}
fun olayCoz(veri: String): AkisOlayi?   // tanınmayan/bozuk JSON → null (hata değil)
```
Öncelik sırası: `hata` → `kaynaklar` → `sira` → `bitti == true` → `parca`.

- [ ] **Step 1: Testler**
```kotlin
@Test fun kaynaklar() = assertEquals(AkisOlayi.Kaynaklar(listOf(Kaynak("Fotosentez", "Vikipedi"))),
  olayCoz("""{"kaynaklar":[{"baslik":"Fotosentez","metin":"uzun alıntı","kaynak":"Vikipedi"}]}"""))
@Test fun sira() = assertEquals(AkisOlayi.Sira(2), olayCoz("""{"sira":2}"""))
@Test fun parca() = assertEquals(AkisOlayi.Parca(" ışık"), olayCoz("""{"parca":" ışık"}"""))
@Test fun bitti_bilinmeyen_alanlarla() = assertEquals(AkisOlayi.Bitti("dur", "yeni_tur", "bilgi", null),
  olayCoz("""{"bitti":true,"token_sayisi":40,"sure_ms":5100,"bitis_nedeni":"dur","tur":"yeni_tur","niyet":"bilgi","gorevli":null,"model":"v0.3.3","gelecek":1}"""))
@Test fun akis_ici_hata() = assertEquals(AkisOlayi.HataOlayi(Hata("mesgul", "Kaan şu an çok yoğun.")),
  olayCoz("""{"hata":{"kod":"mesgul","mesaj":"Kaan şu an çok yoğun."}}"""))
@Test fun taninmayan() { assertNull(olayCoz("""{"baska":1}""")); assertNull(olayCoz("bozuk{")) }
```
- [ ] **Step 2:** `olayCoz`'u `KaanJson.parseToJsonElement` ile yaz (bozuk girdide yakala → null).
- [ ] **Step 3:** Commit: `M1: akış olayı çözücü`.

### Task 4: Sohbet durumu

**Files:** Create `SohbetDurumu.kt`; Test `SohbetDurumuTest.kt`

**Interfaces — Consumes:** Task 2 `Mesaj, Kaynak, Hata`, Task 3 `AkisOlayi`. **Produces:**
```kotlin
enum class MesajDurumu { BEKLIYOR, AKIYOR, TAMAM, DURDURULDU, KOPTU, HATALI }
@Serializable data class SohbetMesaji(val id: Long, val rol: String, val metin: String,
  val kaynaklar: List<Kaynak> = emptyList(), val tur: String? = null, val niyet: String? = null, val gorevli: String? = null,
  val bitisNedeni: String? = null, val kirpildi: Boolean = false, val sesle: Boolean = false,
  val durum: MesajDurumu = MesajDurumu.TAMAM, val hata: Hata? = null)
@Serializable data class SohbetDurumu(val mesajlar: List<SohbetMesaji> = emptyList(), val sira: Int? = null) {
  val uretiyor: Boolean      // son mesaj asistan ve BEKLIYOR/AKIYOR
}
fun SohbetDurumu.gonder(metin: String, sesle: Boolean, id: Long): SohbetDurumu   // kullanici(id) + asistan(id+1, BEKLIYOR, sesle); metin trim + 2000'e kırpılır
fun SohbetDurumu.olay(o: AkisOlayi): SohbetDurumu     // yalnız son asistan mesajını günceller
fun SohbetDurumu.durdur(): SohbetDurumu               // üretiyorsa → DURDURULDU, sira = null
fun SohbetDurumu.yenidenUret(id: Long): SohbetDurumu? // üretiyorsa null; son asistanı sil, aynı kullanıcı sorusuna yeni BEKLIYOR asistan
fun SohbetDurumu.istekMesajlari(): List<Mesaj>        // gönderilecek geçmiş
fun SohbetDurumu.yuklemeSonrasiOnar(): SohbetDurumu   // BEKLIYOR/AKIYOR → KOPTU, sira = null
```
Kurallar: `Kaynaklar` → kaynaklar; `Sira(n)` → `sira = n` (0 ise null); `Parca` → metin += parça, durum AKIYOR, sira null; `Bitti` → TAMAM +
alanlar; `HataOlayi` → kod `baglanti_koptu` ise KOPTU, değilse HATALI + `hata`; `Kirpildi` → `kirpildi = true`.
`istekMesajlari`: son BEKLIYOR asistanı ve **metni boş** asistanları atla; asistan metinleri **aynen** (kriz/destek sorusu sunucuya geri dönmeli);
her `icerik` ilk 2000 karakter; son 20 mesaj.

- [ ] **Step 1: Testler**
```kotlin
@Test fun akis_sirasi() {
  var d = SohbetDurumu().gonder("Fotosentez nedir?", sesle = true, id = 1)
  assertTrue(d.uretiyor)
  d = d.olay(AkisOlayi.Kaynaklar(listOf(Kaynak("Fotosentez")))).olay(AkisOlayi.Sira(1)).olay(AkisOlayi.Sira(0))
  assertNull(d.sira)
  d = d.olay(AkisOlayi.Parca("Bitkiler")).olay(AkisOlayi.Parca(" besin üretir.")).olay(AkisOlayi.Bitti("dur", "model", "bilgi", "bilig"))
  val son = d.mesajlar.last()
  assertEquals("Bitkiler besin üretir.", son.metin); assertEquals(MesajDurumu.TAMAM, son.durum)
  assertEquals("bilig", son.gorevli); assertTrue(son.sesle); assertFalse(d.uretiyor)
}
@Test fun durdur_kismi_metni_tutar() {
  val d = SohbetDurumu().gonder("Merhaba", false, 1).olay(AkisOlayi.Parca("Mer")).durdur()
  assertEquals(MesajDurumu.DURDURULDU, d.mesajlar.last().durum); assertEquals("Mer", d.mesajlar.last().metin)
}
@Test fun kopma() = assertEquals(MesajDurumu.KOPTU,
  SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.HataOlayi(KOPMA_HATASI)).mesajlar.last().durum)
@Test fun bos_hatali_cevap_gecmise_girmez() {
  val d = SohbetDurumu().gonder("Merhaba", false, 1).olay(AkisOlayi.HataOlayi(Hata("kota_doldu", "Doldu.")))
  assertEquals(MesajDurumu.HATALI, d.mesajlar.last().durum)
  assertEquals(listOf(Mesaj("kullanici", "Merhaba")), d.istekMesajlari())
}
@Test fun destek_sorusu_aynen_geri_gider() {
  val d = SohbetDurumu().gonder("kötü hissediyorum", false, 1).olay(AkisOlayi.Parca("Ne oldu? Ne kadar kötü?"))
    .olay(AkisOlayi.Bitti("dur", "kural", "destek", null)).gonder("biraz", false, 3)
  assertEquals(listOf(Mesaj("kullanici", "kötü hissediyorum"), Mesaj("asistan", "Ne oldu? Ne kadar kötü?"), Mesaj("kullanici", "biraz")),
    d.istekMesajlari())
}
@Test fun istek_son_20_ve_2000_sinir() {
  var d = SohbetDurumu()
  repeat(15) { i -> d = d.gonder("soru $i", false, i * 2L).olay(AkisOlayi.Parca("cevap $i")).olay(AkisOlayi.Bitti("dur", null, null, null)) }
  d = d.gonder("x".repeat(2500), false, 100)
  val m = d.istekMesajlari()
  assertEquals(20, m.size); assertEquals(2000, m.last().icerik.length); assertEquals("kullanici", m.last().rol)
}
@Test fun yenidenUret() {
  val d = SohbetDurumu().gonder("Merhaba", false, 1).olay(AkisOlayi.Parca("Selam")).olay(AkisOlayi.Bitti("dur", null, null, null))
  assertNull(SohbetDurumu().gonder("a", false, 1).yenidenUret(5))
  val y = d.yenidenUret(5)!!
  assertEquals(2, y.mesajlar.size); assertEquals(MesajDurumu.BEKLIYOR, y.mesajlar.last().durum); assertEquals(5L, y.mesajlar.last().id)
}
@Test fun yuklemeSonrasiOnar() {
  val d = SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Parca("ya")).yuklemeSonrasiOnar()
  assertEquals(MesajDurumu.KOPTU, d.mesajlar.last().durum); assertFalse(d.uretiyor)
}
@Test fun json_gidis_donus() { val d = SohbetDurumu().gonder("a", true, 1)
  assertEquals(d, KaanJson.decodeFromString<SohbetDurumu>(KaanJson.encodeToString(d))) }
```
- [ ] **Step 2:** `SohbetDurumu.kt`'yi yaz (`uretiyor` hesaplanan özellik; `@Transient` gerekmez, getter).
- [ ] **Step 3:** Commit: `M1: sohbet durumu`.

### Task 5: Ses durumu ve okuma kararı

**Files:** Create `SesDurumu.kt`; Modify `Ayarlar.kt` (Task 1'den; `OtomatikOkuma` + `okunmali` eklenir); Test `SesDurumuTest.kt`

**Interfaces — Produces:**
```kotlin
enum class SesHatasi { DUYULMADI, ZAMAN_ASIMI, IZIN_YOK, PAKET_YOK, DESTEK_YOK, MESGUL, DIGER }
fun SesHatasi.mesaj(): String
// DUYULMADI "Seni duyamadım. Bir daha dener misin?" · ZAMAN_ASIMI "Bir şey duymadım." · IZIN_YOK "Mikrofon izni gerekli." ·
// PAKET_YOK "Türkçe ses paketi yüklü değil." · DESTEK_YOK "Bu telefon Türkçe sesi cihaz içinde tanıyamıyor; yazarak devam edebilirsin." ·
// MESGUL "Ses tanıma meşgul, birazdan dene." · DIGER "Ses tanınamadı."
fun sesHatasi(androidKodu: Int): SesHatasi   // 7→DUYULMADI, 6→ZAMAN_ASIMI, 9→IZIN_YOK, 13→PAKET_YOK, 12→DESTEK_YOK, 8→MESGUL, diğer→DIGER
fun duzeyOlcekle(rmsDb: Float): Float        // ((rmsDb + 2) / 12).coerceIn(0, 1)
sealed interface SesDurumu { data object Bosta; data object Hazirlaniyor; data class Dinliyor(val araMetin: String = "", val duzey: Float = 0f)
  data class Cozuluyor(val araMetin: String); data class Bitti(val metin: String); data class Hatali(val neden: SesHatasi) }  // hepsi : SesDurumu
sealed interface SesOlayi { data object Basla; data object Hazir; data class KismiSonuc(val metin: String); data class Duzey(val rmsDb: Float)
  data object KonusmaBitti; data class Sonuc(val metin: String); data class HataOldu(val neden: SesHatasi); data object Iptal }
fun SesDurumu.isle(o: SesOlayi): SesDurumu
enum class OtomatikOkuma { SESLE_SORUNCA, HER_ZAMAN, KAPALI }
fun okunmali(ayar: OtomatikOkuma, sesle: Boolean): Boolean
```
Geçişler: `Bosta|Bitti|Hatali + Basla → Hazirlaniyor`; `Hazirlaniyor + Hazir → Dinliyor()`; `Dinliyor + KismiSonuc → araMetin`;
`Dinliyor + Duzey → duzey = duzeyOlcekle`; `Dinliyor + KonusmaBitti → Cozuluyor(araMetin)`; `Dinliyor|Cozuluyor + Sonuc` → boşsa
`Hatali(DUYULMADI)`, değilse `Bitti(trim)`; her durum `+ HataOldu → Hatali`; her durum `+ Iptal → Bosta`; tanımsız çift → aynı durum.

- [ ] **Step 1: Testler**
```kotlin
@Test fun mutlu_yol() {
  var s: SesDurumu = SesDurumu.Bosta
  listOf(SesOlayi.Basla, SesOlayi.Hazir, SesOlayi.KismiSonuc("Ankara'nın"), SesOlayi.Duzey(10f), SesOlayi.KonusmaBitti)
    .forEach { s = s.isle(it) }
  assertEquals(SesDurumu.Cozuluyor("Ankara'nın"), s)
  assertEquals(SesDurumu.Bitti("Ankara'nın nüfusu kaç"), s.isle(SesOlayi.Sonuc(" Ankara'nın nüfusu kaç ")))
}
@Test fun bos_sonuc_duyulmadi() = assertEquals(SesDurumu.Hatali(SesHatasi.DUYULMADI),
  SesDurumu.Dinliyor().isle(SesOlayi.Sonuc("  ")))
@Test fun dinlerken_ikinci_basla_yok_sayilir() = assertEquals(SesDurumu.Dinliyor("a"), SesDurumu.Dinliyor("a").isle(SesOlayi.Basla))
@Test fun iptal() = assertEquals(SesDurumu.Bosta, SesDurumu.Dinliyor("a").isle(SesOlayi.Iptal))
@Test fun android_kodlari() { assertEquals(SesHatasi.DUYULMADI, sesHatasi(7)); assertEquals(SesHatasi.PAKET_YOK, sesHatasi(13))
  assertEquals(SesHatasi.DIGER, sesHatasi(2)) }
@Test fun duzey() { assertEquals(0f, duzeyOlcekle(-5f)); assertEquals(1f, duzeyOlcekle(20f)); assertEquals(0.5f, duzeyOlcekle(4f)) }
@Test fun okuma_karari() { assertTrue(okunmali(OtomatikOkuma.SESLE_SORUNCA, true)); assertFalse(okunmali(OtomatikOkuma.SESLE_SORUNCA, false))
  assertTrue(okunmali(OtomatikOkuma.HER_ZAMAN, false)); assertFalse(okunmali(OtomatikOkuma.KAPALI, true)) }
```
- [ ] **Step 2:** Yaz.
- [ ] **Step 3:** Commit: `M1: ses durumu ve okuma kararı`.

### Task 6: Cümle bölücü

**Files:** Create `CumleBolucu.kt`; Test `CumleBolucuTest.kt`

**Interfaces — Produces:** `class CumleBolucu { fun ekle(parca: String): List<String>; fun bitir(): String? }`

Kural: cümle sonu = `.`, `!`, `?`, `…` dizisi **ardından boşluk/satır sonu geldiğinde** ya da `\n`. Sonu `.` olan sözcük şu kısaltmalardan
biriyse (`tr` küçük harfle karşılaştır) ya da tamamen rakamsa (sıra sayısı) bölme: `dr, prof, doç, yrd, av, sn, bkz, örn, vb, vs, no, st, alb, yzb, mah, cad, sok`.
Yayılan cümleler trim'li, boşlar atılır. `bitir()` kalan metni (boşsa null) verir ve tamponu temizler.

- [ ] **Step 1: Testler**
```kotlin
private fun bol(vararg parcalar: String): List<String> { val b = CumleBolucu()
  return parcalar.flatMap { b.ekle(it) } + listOfNotNull(b.bitir()) }
@Test fun temel() = assertEquals(listOf("Merhaba.", "Nasılsın?"), bol("Merhaba. Nası", "lsın?"))
@Test fun parca_sinirinda_bekler() { val b = CumleBolucu(); assertEquals(emptyList(), b.ekle("Bitti.")); assertEquals(listOf("Bitti."), b.ekle(" Yeni")) }
@Test fun kisaltmalar() = assertEquals(listOf("Dr. Ahmet geldi.", "Örn. bu da tek cümle.", "DR. Ali de."), bol("Dr. Ahmet geldi. Örn. bu da tek cümle. DR. Ali de. "))
@Test fun sayilar() = assertEquals(listOf("1. Dünya Savaşı 1914'te başladı.", "Değer 3.5 oldu."), bol("1. Dünya Savaşı 1914'te başladı. Değer 3.5 oldu."))
@Test fun satirlar() = assertEquals(listOf("Bir dize", "İkinci dize"), bol("Bir dize\nİkinci dize\n"))
@Test fun noktalama_dizisi() = assertEquals(listOf("Ne?!", "Gerçekten mi...", "Evet."), bol("Ne?! Gerçekten mi... Evet."))
@Test fun bos() = assertEquals(emptyList(), bol("  ", "\n"))
```
- [ ] **Step 2:** Yaz.
- [ ] **Step 3:** Commit: `M1: cümle bölücü`.

### ✅ Kontrol noktası M1 (kurucu)
`./gradlew :mantik:test` (Windows: `gradlew.bat :mantik:test`) → `BUILD SUCCESSFUL`. Kırmızıysa çıktının tamamını sohbete yapıştır.

---

## M2 — Ağ, giriş, yazılı sohbet
Kaynak kökü `app/src/main/kotlin/tr/com/tiyatrotist/kaan/`.

### Task 7: Ağ katmanı ve sahte istemci

**Files:** Create `ag/KaanIstemci.kt`, `ag/OkHttpKaanIstemci.kt`, `ag/KaliciCerezKavanozu.kt`, `app/src/debug/kotlin/tr/com/tiyatrotist/kaan/ag/SahteKaanIstemci.kt`

**Interfaces — Produces:**
```kotlin
interface KaanIstemci {
  suspend fun davetleGir(kod: String): Sonuc<HakBilgisi>    // POST /oturum/davet {"kod": kod}
  suspend fun ben(): Sonuc<HakBilgisi>
  suspend fun cikis()                                       // POST /oturum/cikis + çerezleri sil; hata yutulur
  suspend fun saglik(): Sonuc<Saglik>
  suspend fun model(): Sonuc<ModelBilgisi>
  fun sohbet(mesajlar: List<Mesaj>): Flow<AkisOlayi>        // soğuk; toplayıcı iptal edilince EventSource.cancel()
  fun oturumVar(): Boolean                                  // kavanozda geçerli çerez var mı (ağsız)
}
class OkHttpKaanIstemci(context: Context, tabanAdres: String = BuildConfig.API_TABANI) : KaanIstemci
class KaliciCerezKavanozu(context: Context) : CookieJar   // "cerezler" SharedPreferences; süresi geçeni atar; yalnız tabanAdres ana makinesi
```
Kurallar: her istekte `User-Agent` (Global Constraints). `readTimeout` sohbet için 0 (sınırsız; kapı nabız yollar), diğerleri 15 sn.
`sohbet`: `callbackFlow` + `EventSources.createFactory(...)`; `onOpen` yanıtında `X-Kapi-Kirpildi: 1` → `Kirpildi` yay; `onEvent` → `olayCoz`
(null'ları atla); `onFailure` → yanıt varsa `HataOlayi(hataGovdesiCoz(body))`, yoksa `HataOlayi(KOPMA_HATASI)`; `onClosed` → kapan.
Ağ hatası (IOException) suspend çağrılarda → `Basarisiz(KOPMA_HATASI)`.
`SahteKaanIstemci` (yalnız debug): kullanıcı mesajındaki anahtar sözcüğe göre betik — `sıra` (Sira 2→1→0 sonra cevap), `yoğun` (mesgul),
`kota` (kota_doldu), `kop` (3 parça sonra KOPMA_HATASI), `türkü` (tur `metin`, çok satır), `intihar` (tur `kural`, niyet `kriz`),
diğer → Kaynaklar(Vikipedi) + 25 parçalık iki cümleli cevap, her parça 150 ms. `davetleGir("deneme")` başarılı, diğer kodlar `davet_gecersiz`.

- [ ] **Step 1:** Arayüz + OkHttp uygulaması + çerez kavanozu.
- [ ] **Step 2:** Sahte istemci (`src/debug`). Hangi istemcinin kullanılacağı Task 9'da `BuildConfig.DEBUG` + Ayarlar'daki gizli "Sahte sunucu" anahtarıyla seçilir.
- [ ] **Step 3:** Commit: `M2: ağ katmanı, kalıcı çerez, sahte istemci`.

### Task 8: Yerel depo ve ayarlar

**Files:** Create `depo/SohbetDeposu.kt`, `depo/AyarDeposu.kt`

**Interfaces — Produces:**
```kotlin
class SohbetDeposu(context: Context) { fun yukle(): SohbetDurumu; fun kaydet(d: SohbetDurumu); fun sil() }
// filesDir/sohbet.json; kaydet: önce sohbet.json.gecici'ye yaz, sonra atomik yeniden adlandır; yukle: yoksa/bozuksa boş durum, sonra yuklemeSonrasiOnar()
data class AyarDegerleri(val tema: Tema = Tema.SISTEM, val otomatikOkuma: OtomatikOkuma = OtomatikOkuma.SESLE_SORUNCA,
  val okumaHizi: Float = 1.0f, val hemenGonder: Boolean = false, val sahteSunucu: Boolean = false)
class AyarDeposu(context: Context) { val degerler: StateFlow<AyarDegerleri>; fun guncelle(degistir: (AyarDegerleri) -> AyarDegerleri) }
```
- [ ] **Step 1:** Yaz (`okumaHizi` 0.5–2.0'a sıkıştırılır).
- [ ] **Step 2:** Commit: `M2: yerel sohbet deposu ve ayarlar`.

### Task 9: ViewModel, giriş ve sohbet ekranları

**Files:** Create `KaanUygulamasi.kt` (Application; elle bağımlılık: istemci, depolar), `ekran/SohbetViewModel.kt`, `ekran/GirisEkrani.kt`,
`ekran/SohbetEkrani.kt`, `ekran/MesajOgesi.kt`; Modify `AnaEtkinlik.kt`, `AndroidManifest.xml` (`android:name=".KaanUygulamasi"`)

**Interfaces — Consumes:** Task 2–8. **Produces:**
```kotlin
data class EkranDurumu(val giris: Boolean?,            // null = denetleniyor
  val sohbet: SohbetDurumu = SohbetDurumu(), val model: ModelBilgisi? = null, val saglik: Saglik? = null, val hak: HakBilgisi? = null,
  val girisHatasi: String? = null, val not: Hata? = null,   // panelin üstünde gösterilen son hata/bilgi
  val cevrimdisi: Boolean = false)
class SohbetViewModel(uyg: Application) : AndroidViewModel(uyg) {
  val ekran: StateFlow<EkranDurumu>
  fun gir(kod: String); fun gonder(metin: String, sesle: Boolean = false); fun durdur(); fun yenidenUret(); fun sohbetiSil(); fun cikis()
  fun notuKapat()
  val okunacak: SharedFlow<String>    // M5'te Okuyucu bağlanır; şimdilik yayılmaz
}
```
Kurallar:
- Açılış: `giris = istemci.oturumVar()`; varsa `ben()` → `Basarisiz` ve `tepki == GIRISE_DON` ise `giris = false`; `BAGLANTI` ise **giriş korunur**, `cevrimdisi = true`.
- `saglik` ön plandayken 10 sn'de bir (`SharingStarted.WhileSubscribed(5_000)`); `model` açılışta bir kez.
- `gonder`: `uretiyor` ise yok say; `gonder(...)` → `istemci.sohbet(istekMesajlari())` topla → her olay `olay()`; iş `Job` olarak tutulur;
  `durdur` işi iptal eder + `durdur()`. Akış bitince (`Bitti` ya da hata) `depo.kaydet`, `ben()` ile hak yenilenir.
  `HataOlayi` → `tepki`'ye göre: `GIRISE_DON` → `giris = false`; diğerleri `not = hata` (KOTA'da `hak.tokenKalan = 0` göster).
- `id` = `System.currentTimeMillis()`.
- **GirisEkrani:** logo (vurgu renginde "Kaan"), kod alanı (tek satır, `ImeAction.Go`), "Gir", hata metni, "Davet kodum yok" →
  `https://kaan.tiyatrotist.com.tr/tanitim/` tarayıcıda (`Intent.ACTION_VIEW`).
- **SohbetEkrani (M2 hâli):** üst çubuk `"${model.ad} · ${model.surum}"` + sağlık noktası (hazır: vurgu, yükleniyor/dinleniyor: mercan, yok: sinir)
  + menü (Ayarlar M3'te; şimdilik "Sohbeti sil" iki adımlı onay, "Çıkış"). `saglik.dinleniyor` → üst çubuğun altında bilgi tonunda
  ince şerit "Kaan dinleniyor; birazdan tekrar dene." (sağlık normale dönünce kalkar); sağlık alınamıyorsa "Kaan'a ulaşılamıyor". `LazyColumn` mesajlar, yeni parça gelince sona kaydır.
  Boş sohbet: 4 örnek soru düğmesi ("Sen kimsin?", "Merhaba!", "'kitap' kelimesini bir cümlede kullanır mısın?", "Fotosentez nedir?").
  Alt: geçici sade giriş satırı (M3'te AltPanel ile değişir) + altında kalıcı `model.uyari` (12 sp, murekkep2).
- **MesajOgesi:** kullanıcı: sağda `yuzey2` zeminli balon. Asistan: solda tam genişlik `FontFamily.Serif`, `SelectionContainer`;
  `BEKLIYOR`: `sira` varsa "Sıradasın · önünde ${sira-1} kişi" (`sira == 1` → "Sıradaki sensin"), yoksa "Kaan düşünüyor…";
  metin boş + kaynaklar dolu → "kaynaklar okunuyor…"; durum notları: DURDURULDU "(durduruldu)", KOPTU "(bağlantı koptu)" + "Yeniden dene",
  HATALI → `hata.mesaj` (tepki BILGI ise nötr ton, değilse `hata` rengi) + "Yeniden dene" (tepki YAS_DOGRULAMA ise onun yerine
  "Web'de doğrula" → `https://kaan.tiyatrotist.com.tr/` tarayıcıda; KOTA ise düğme yok); `kirpildi` → "Bugünkü hakkın azaldığı için cevap kısa kesildi";
  `bitisNedeni == "uzunluk"` → "Cevap uzunluk sınırında kesildi.". `tur` notları web'deki gibi (`kaynak_cumlesi`, `sozluk`, `metin`
  sol çizgili + satır sonları korunur, `kural` "Bilgilendirme" kutusu, bilinmeyen → normal). `niyet` kriz/destek iken görevli satırı yok;
  diğerinde `gorevli == "bilig"` → "Bilig kaynaklarda aradı". Kaynak satırı: kitap simgesi + kaynak adı + başlık etiketleri; adres
  `https://tr.wikipedia.org/wiki/` (Vikisözlük → `tr.wiktionary.org`, Vikikaynak → `tr.wikisource.org`) + `Uri.encode(baslik.replace(' ', '_'))`;
  bilinmeyen kaynakta bağlantı yok. Son cevabın altında: Kopyala, Sesli oku (M5'e kadar gizli), Yeniden üret.
  Erişilebilirlik: akan cevap `liveRegion = LiveRegionMode.Polite`; her ikon düğmesinin `contentDescription`'ı Türkçe.
- [ ] **Step 1:** ViewModel. **Step 2:** Giriş ekranı. **Step 3:** Sohbet ekranı + mesaj öğesi. **Step 4:** `AnaEtkinlik` giriş/sohbet geçişi
  (`giris == null` → ortada yükleniyor).
- [ ] **Step 5:** Commit: `M2: giriş ve yazılı sohbet`.

### ✅ Kontrol noktası M2 (kurucu)
Derle → telefona kur. Debug'da Ayarlar yokken sahte sunucu açılışta kapalı; gerçek sunucuyla:
1. Kişisel davet kodunla gir; uygulamayı kapatıp aç → hâlâ girişli.
2. "Merhaba!" → cevap akarak gelir; sürüm üst çubukta, uyarı altta.
3. "Fotosentez nedir?" → kaynak satırı; etikete dokun → tarayıcıda Vikipedi.
4. Uzun bir cevapta Durdur → "(durduruldu)".
5. Uçak kipi → gönder → "(bağlantı koptu)" + Yeniden dene; uygulamayı yeniden aç → **çıkışa atılmadın**.
6. Sohbeti sil → boş ekran ve 4 örnek soru.

---

## M3 — Gemini tarzı alt panel ve ayarlar

### Task 10: Alt panel

**Files:** Create `panel/AltPanel.kt`, `panel/HakHalkasi.kt`; Modify `ekran/SohbetEkrani.kt` (geçici giriş satırı → `AltPanel`)

**Interfaces — Produces:**
```kotlin
@Composable fun AltPanel(metin: String, metinDegisti: (String) -> Unit, uretiyor: Boolean, sira: Int?, okuyor: Boolean, hak: HakBilgisi?,
  mikrofonVar: Boolean, gonder: () -> Unit, durdur: () -> Unit, mikrofon: () -> Unit, okumayiSustur: () -> Unit,
  dinlemeIcerigi: (@Composable () -> Unit)?,   // null değilse panel dinleme sayfasına büyür (M4)
  modifier: Modifier = Modifier)
@Composable fun HakHalkasi(hak: HakBilgisi?, modifier: Modifier = Modifier)   // içi boş halka; dolu kısım harcanan; ≥%90 mercan, 0 kalan hata rengi
```
Spesifikasyon §6 tablosu. Ayrıntılar: hap `RoundedCornerShape(28.dp)`, kenarlardan 16 dp, 1 dp `vurgu` kenar, `yuzey` zemin, gölge 3 dp;
`imePadding()` + `navigationBarsPadding()`. Metin alanı 1–6 satır, en fazla 2000 karakter. Sağ düğme `AnimatedContent`
(mikrofon ↔ gönder oku ↔ durdur), geçiş ölçek + solma, `kaanGecis()`. Hapın üstündeki çipler (`Sıradasın…`, `Okuyor ■`) `AnimatedVisibility`
(aşağıdan kayarak). Boyut değişimi `Modifier.animateContentSize(kaanGecis())`. Dinleme sayfası açılırken hap → sayfa
`SharedTransitionLayout` ile (paylaşılan sınırlar), yükseklik `0.6f * ekran`. HakHalkasi'na dokununca küçük kart: yüzde, kalan token,
≈ cevap, yenilenme saati (`HH:mm`, `tr-TR`).
- [ ] **Step 1:** HakHalkasi. **Step 2:** AltPanel (dinleme yuvası boş bırakılır, M4 doldurur). **Step 3:** SohbetEkrani'na bağla.
- [ ] **Step 4:** Commit: `M3: Gemini tarzı alt panel`.

### Task 11: Ayarlar sayfası

**Files:** Create `ekran/AyarlarSayfasi.kt`; Modify `ekran/SohbetEkrani.kt` (menü → Ayarlar), `AnaEtkinlik.kt` (tema ayardan)

`ModalBottomSheet` içinde, sırasıyla: Günlük hak (HakHalkasi büyük + metinler) · Ses: "Konuşunca hemen gönder" anahtarı, "Otomatik sesli
okuma" (Sesle sorunca / Her zaman / Kapalı), "Okuma hızı" kaydırgacı (0.5–2.0, adım 0.1), "Ses tanıma paketi" ve "Okuma sesi" satırları
(M4/M5 doldurur; şimdilik "—") · Görünüm: Tema (Sistem/Açık/Koyu) · Model hakkında (`ad`, `surum`, `uyari`) · Sohbeti sil (iki adımlı) ·
Çıkış · yalnız `BuildConfig.DEBUG`'da "Sahte sunucu" anahtarı (değişince istemci yeniden kurulur).
- [ ] **Step 1:** Yaz. **Step 2:** Commit: `M3: ayarlar sayfası`.

### ✅ Kontrol noktası M3 (kurucu)
1. Yazmaya başla → hap genişler, mikrofon yaylı biçimde gönder okuna döner; gönder → durdur.
2. Debug'da Sahte sunucu → "sıra" yaz → "Sıradasın" çipi aşağıdan kayar, sonra kaybolur; "kota" → hak halkası kırmızı + not.
3. Telefonda Geliştirici seçenekleri → Animatör süre ölçeği "Kapalı" → geçişler anında.
4. Klavye açılınca panel klavyenin üstünde; gezinme çubuğu panelin altında kalmıyor.
5. Tema değiştir → anında uygulanır, uygulama yeniden açılınca hatırlanır.

---

## M4 — Dinleyici

### Task 12: Cihaz içi konuşma tanıma ve dinleme sayfası

**Files:** Create `ses/Dinleyici.kt`, `panel/DinlemeSayfasi.kt`; Modify `ekran/SohbetViewModel.kt`, `ekran/SohbetEkrani.kt`, `ekran/AyarlarSayfasi.kt`

**Interfaces — Produces:**
```kotlin
enum class PaketDurumu { KURULU, INDIRILEBILIR, INDIRILIYOR, DESTEKLENMIYOR }
class Dinleyici(context: Context) {                 // tüm çağrılar ana iş parçacığında
  val durum: StateFlow<SesDurumu>
  suspend fun paketDurumu(): PaketDurumu           // checkRecognitionSupport; "tr" ile başlayan dil: installed→KURULU, pending→INDIRILIYOR, supported→INDIRILEBILIR
  fun paketIndir()                                  // triggerModelDownload(niyet)
  fun basla(); fun bitir(); fun iptal(); fun kapat()
}
@Composable fun DinlemeSayfasi(durum: SesDurumu, iptal: () -> Unit, bitir: () -> Unit)
```
Kurallar:
- `SpeechRecognizer.isOnDeviceRecognitionAvailable(context)` false → `DESTEKLENMIYOR`. Tanıyıcı **yalnız** `createOnDeviceSpeechRecognizer`.
- Niyet: `ACTION_RECOGNIZE_SPEECH`, `EXTRA_LANGUAGE_MODEL = FREE_FORM`, `EXTRA_LANGUAGE = "tr-TR"`, `EXTRA_PARTIAL_RESULTS = true`, `EXTRA_PREFER_OFFLINE = true`.
- `RecognitionListener` → `SesOlayi`: `onReadyForSpeech`→Hazir, `onPartialResults`→KismiSonuc(ilk sonuç), `onRmsChanged`→Duzey,
  `onEndOfSpeech`→KonusmaBitti, `onResults`→Sonuc, `onError`→HataOldu(`sesHatasi(kod)`). Durum `SesDurumu.isle` ile ilerler.
- Mikrofon düğmesi akışı (ViewModel `mikrofon()`): önce okumayı sustur (M5) → izin yoksa gerekçe metni ("Konuştuklarını yazıya dökmek
  için mikrofon izni gerekiyor. Ses telefonundan çıkmaz.") + `RequestPermission` → `paketDurumu()`: INDIRILEBILIR → onay penceresi
  "Türkçe ses paketi indirilsin mi?" → `paketIndir()`; DESTEKLENMIYOR → `not` olarak `SesHatasi.DESTEK_YOK.mesaj()` ve mikrofon gizlenir;
  KURULU → `basla()`.
- `Bitti(metin)`: `hemenGonder` → `gonder(metin, sesle = true)`; değilse panel metnine yaz (mevcut metin varsa araya boşluk), sonraki gönderim `sesle = true` işaretli.
- `Hatali` → `neden.mesaj()` dinleme sayfasında 2 sn, sonra sayfa kapanır.
- DinlemeSayfasi: üstte "Dinliyorum…" (vurgu), canlı metin 22 sp — yeni gelen sözcükler `AnimatedContent`/`animateFloatAsState` ile
  solma + 8 dp yükselme; ses düzeyine bağlı 5 firuze çubuk (`duzey`'e göre yükseklik, `kaanGecis()`); ✕ (İptal) / ✓ (Bitir);
  `HapticFeedbackType.LongPress` başlarken ve biterken; animasyonlar kapalıysa çubuklar sabit.
- Ayarlar'daki "Ses tanıma paketi" satırı `paketDurumu()` gösterir (Kurulu / İndir / İndiriliyor / Bu telefonda yok).
- Etkinlik `ON_STOP` → `iptal()`; ViewModel temizlenince `kapat()`.
- [ ] **Step 1:** Dinleyici. **Step 2:** DinlemeSayfasi + AltPanel'e bağla. **Step 3:** ViewModel ve Ayarlar. **Step 4:** Commit: `M4: cihaz içi dinleyici`.

### ✅ Kontrol noktası M4 (kurucu)
1. İlk dokunuşta gerekçe + izin; izin ver → (gerekirse paket indir) → "Dinliyorum…".
2. "Ankara'nın nüfusu kaç" de → sözcükler canlı akar, çubuklar sesle oynar; bitince metin yazı alanında.
3. **Uçak kipini aç** → aynı deneme çalışıyor (ses telefondan çıkmıyor kanıtı).
4. Hiç konuşma → "Bir şey duymadım." / "Seni duyamadım…"; ✕ → panel hap boyuna döner.
5. Ayarlar → "Konuşunca hemen gönder" açık → konuşma bitince doğrudan gönderilir.

---

## M5 — Okuyucu

### Task 13: Cümle cümle sesli okuma

**Files:** Create `ses/Okuyucu.kt`; Modify `ekran/SohbetViewModel.kt`, `ekran/MesajOgesi.kt`, `ekran/AyarlarSayfasi.kt`, `AnaEtkinlik.kt`

**Interfaces — Produces:**
```kotlin
enum class OkuyucuDurumu { HAZIRLANIYOR, HAZIR, VERI_YOK, CEVRIMDISI_SES_YOK }
class Okuyucu(context: Context) {
  val durum: StateFlow<OkuyucuDurumu>; val okuyor: StateFlow<Boolean>
  fun hizAyarla(hiz: Float); fun sirayaEkle(cumle: String); fun sus(); fun veriIndir(); fun kapat()
}
```
Kurallar:
- Başlarken `setLanguage(Locale("tr","TR"))`: `LANG_MISSING_DATA` → VERI_YOK. Ses seçimi: `voices` içinden `locale.language == "tr"`,
  `!isNetworkConnectionRequired`, `features` içinde `KEY_FEATURE_NOT_INSTALLED` yok → en yüksek `quality`; `tts.voice = o`. Bulunamazsa
  CEVRIMDISI_SES_YOK ve `sirayaEkle` hiçbir şey yapmaz.
- `sirayaEkle` → `speak(cumle, QUEUE_ADD, null, "k${sayac++}")`; `okuyor` = bekleyen söyleyiş sayısı > 0 (`UtteranceProgressListener`).
  İlk söyleyişte `AudioFocusRequest(AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)` (kullanım `USAGE_ASSISTANT`), kuyruk boşalınca bırak.
- `sus()` → `stop()` + sayaç sıfır + odak bırak. `veriIndir()` → `TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA`.
- ViewModel: her asistan cevabı için yeni `CumleBolucu`; `okunmali(ayar.otomatikOkuma, mesaj.sesle)` true ise `Parca` metinleri bölücüye,
  çıkan cümleler `okunacak`'a; `Bitti`'de `bitir()`. `durdur()`, yeni `gonder`, `mikrofon()` → `okuyucu.sus()`. `kural`/kriz cevapları da okunur (sakin, aynen).
- "Sesli oku" düğmesi (MesajOgesi): tam metni `CumleBolucu` ile böl, sırayla ekle; okurken düğme "Okumayı durdur" olur.
- Panel `okuyor` çipi `Okuyucu.okuyor`'dan. Etkinlik `ON_STOP` → `sus()`. Ayarlar: "Okuma sesi" satırı (Hazır / Türkçe ses verisini indir /
  Çevrimdışı Türkçe ses yok), hız kaydırgacı `hizAyarla`.
- [ ] **Step 1:** Okuyucu. **Step 2:** ViewModel bağlantısı + düğme + çip + ayarlar. **Step 3:** Commit: `M5: cümle cümle sesli okuma`.

### ✅ Kontrol noktası M5 (kurucu)
1. Sesle sor → Kaan'ın ilk cümlesi **cevap bitmeden** okunmaya başlar; "Okuyor ■" çipi görünür.
2. Okurken mikrofona dokun → hemen susar. Okurken uygulamayı arka plana al → susar.
3. Yazarak sor (varsayılan ayar) → okunmaz; "Sesli oku" düğmesi → okunur.
4. Uçak kipinde sesli okuma çalışıyor.
5. "Dr. Ahmet 1. sınıfta." gibi bir cümle bölünmeden okunuyor.

---

## M6 — Cila ve beta APK

### Task 14: Erişilebilirlik, gözden geçirme, imzalı APK

**Files:** Modify ekran/panel dosyaları (yalnız bulgulara göre); Create `docs/YAYIN.md`; Modify `README.md`

- [ ] **Step 1:** Erişilebilirlik geçişi: her etkileşimli öğe ≥ 48 dp; TalkBack sırası (üst çubuk → mesajlar → uyarı → panel); dinleme sayfası
  açılınca odak "Dinliyorum…"ya; sistem yazı boyutu %200'de taşma yok (metinler `sp`, sabit yükseklik yok); iki temada kontrast (Global Constraints renkleri).
- [ ] **Step 2:** `ARAYUZ_KURALLARI.md` §3–§7 ile karşılaştırma listesi çıkar (madde → dosya:satır ya da "eksik"); eksikleri düzelt.
- [ ] **Step 3:** `docs/YAYIN.md`: Studio'da Build → Generate Signed App Bundle/APK → APK → yeni anahtar deposu (bilgisayarda, depo dışında;
  **yedeğini al**), `versionCode`/`versionName` artırma kuralı, APK'yı beta kullanıcılarına iletme ve "bilinmeyen kaynaklar" izni notu.
- [ ] **Step 4:** Commit: `M6: erişilebilirlik ve yayın hazırlığı`.

### ✅ Kontrol noktası M6 (kurucu)
1. TalkBack açık: girişten cevap dinlemeye kadar dokunarak gezilebiliyor.
2. Yazı boyutu en büyük: hiçbir metin kesilmiyor.
3. İmzalı APK başka bir telefona kuruluyor ve davet koduyla açılıyor.

---

## Orkestratör notları (her M sonu)
- `products/GELISTIRME_GUNLUGU.md` → tarih başlığı → `### Mobil` maddesi (biçim dosyanın başında).
- `BLUEPRINT.md` §7 "Sıra" satırında bitmiş M'leri işaretle; sözleşmeyle ilgili yeni bir gözlem varsa §7'ye yaz.
