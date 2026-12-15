// Yönetici paneli etiketleri ve saf yardımcıları (yonetim.js, kullanicilar.js, basvurular.js ile aynı metin ve kurallar).
package tr.com.tiyatrotist.kaan.mantik.yonetim

import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.doubleOrNull
import java.time.Instant
import java.time.ZoneId
import kotlin.math.floor

val DURUM_ETIKETI = mapOf("yeni" to "Bekliyor", "degerlendirildi" to "Değerlendirildi", "atlandi" to "Atlandı")

val TUR_ETIKETI = mapOf(
    "model" to "Model", "kaynak_cumlesi" to "Kaynak cümlesi", "kural" to "Kural", "sozluk" to "Sözlük", "metin" to "Metin", "-" to "Kaynaksız",
)

val DOGRULUK = mapOf(0 to "Yanlış", 1 to "Kısmen", 2 to "Doğru", 9 to "Değerlendirilemez")

val HATA_ETIKETLERI = mapOf(
    "uydurma" to "Uydurma", "alakasiz" to "Alakasız", "tekrar" to "Tekrar", "anlamsiz" to "Anlamsız", "kimlik_hatasi" to "Kimlik hatası",
    "dilbilgisi" to "Dil bilgisi", "guvensiz" to "Güvensiz", "cok_uzun" to "Çok uzun", "kaynak_yok_ama_cevapladi" to "Kaynak yokken cevapladı",
)

val SENARYO_KATEGORILERI = mapOf(
    "selamlasma" to "Selamlaşma", "duygu" to "Duygu", "gunluk" to "Günlük", "espri" to "Espri", "vedalasma" to "Vedalaşma",
    "anlamsiz" to "Anlamsız", "tekrar_eden" to "Tekrar eden", "kimlik" to "Kimlik", "cok_tur" to "Çok tur", "bilmeme" to "Bilmeme",
)

val BASVURU_DURUMU = mapOf(
    "bekliyor" to "onay bekliyor", "dogrulanmadi" to "e-posta doğrulanmadı", "onaylandi" to "onaylandı", "reddedildi" to "reddedildi",
)

/** yonetim.js turAdi: boş/null tür "-" (Kaynaksız) sayılır; bilinmeyen tür kendi adıyla gösterilir. */
fun turAdi(t: String?): String = (if (t.isNullOrEmpty()) "-" else t).let { TUR_ETIKETI[it] ?: it }

private val AY_KISA = listOf("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")

/** JS Math.round (yarım yukarı). */
private fun yuvarla(x: Double): Long = floor(x + 0.5).toLong()

/** kullanicilar.js zaman(): "hiç" / "şimdi" (<2 dk) / "N dk önce" / "N sa önce" / "3 Kas". [simdi] ve [epochSn] epoch saniyesidir. */
fun goreliZaman(epochSn: Long?, simdi: Long, bolge: ZoneId): String {
    if (epochSn == null || epochSn == 0L) return "hiç"
    val fark = (simdi - epochSn).toDouble()
    if (fark < 120) return "şimdi"
    if (fark < 3600) return "${yuvarla(fark / 60)} dk önce"
    if (fark < 86400) return "${yuvarla(fark / 3600)} sa önce"
    val t = Instant.ofEpochSecond(epochSn).atZone(bolge)
    return "${t.dayOfMonth} ${AY_KISA[t.monthValue - 1]}"
}

/** Kaydet'te site "Önce doğruluğu seç." der: değerlendirildi ama doğruluk yok. */
fun degerlendirmeDenetle(i: DegerlendirmeIstegi): String? =
    if (i.durum == "degerlendirildi" && i.dogruluk == null) "Önce doğruluğu seç." else null

/**
 * yonetim.js kaydet() sonrası liste ve seçili sıra: süzgeç hâlâ uyuyorsa kayıt yerinde değişir ve sıradaki seçilir (yoksa kendisi);
 * uymuyorsa listeden çıkar, aynı sıradaki (yoksa öncekisi) seçilir; liste boşalırsa seçili null.
 */
fun kaydedildiktenSonra(liste: List<DegerlendirmeKaydi>, i: Int, guncel: DegerlendirmeKaydi, filtreDurum: String): Pair<List<DegerlendirmeKaydi>, Int?> {
    if (i !in liste.indices) return liste to null
    if (filtreDurum == "hepsi" || filtreDurum == guncel.durum) {
        val yeni = liste.toMutableList().also { it[i] = guncel }
        return yeni to if (i + 1 < yeni.size) i + 1 else i
    }
    val yeni = liste.toMutableList().also { it.removeAt(i) }
    return yeni to when {
        yeni.isEmpty() -> null
        i < yeni.size -> i
        else -> i - 1
    }
}

enum class KartEylemi { HAK, ASKIYA_AL, ETKINLESTIR, ROL, SIL }

/** Kullanıcı kartındaki eylemler: kendi kartında yalnız günlük hak; başkasında askıya al/etkinleştir, rol, sil de var. */
fun kartEylemleri(k: YonetimKullanici): Set<KartEylemi> =
    if (k.ben) setOf(KartEylemi.HAK)
    else setOf(KartEylemi.HAK, if (k.durum == "etkin") KartEylemi.ASKIYA_AL else KartEylemi.ETKINLESTIR, KartEylemi.ROL, KartEylemi.SIL)

fun davetBaglantisi(kod: String): String = "https://kaan.tiyatrotist.com.tr/?davet=$kod"

/** yonetim.js yuzde(): "%67" ya da "—". */
fun oranMetni(o: Double?): String = if (o == null) "—" else "%${yuvarla(o * 100)}"

/** Ölçüm özetinden sayısal değer (yoksa ya da sayı değilse null). */
fun olcuDegeri(ozet: Map<String, JsonElement>?, ad: String): Double? = (ozet?.get(ad) as? JsonPrimitive)?.doubleOrNull

// Sunucunun (kapi/yonetim.py) doğrulama iletileri: istemci aynı sınırları önceden denetler, yine de sunucu karar verir.
const val KULLANICI_HAK_MESAJI = "Günlük hak 0–1.000.000 token olmalı (boş = varsayılan)."
const val DAVET_HAK_MESAJI = "Günlük hak 1–1.000.000 token olmalı (boş = varsayılan)."
const val DAVET_KULLANIM_MESAJI = "Adet 1–10, kullanım 1–20 olmalı."
const val VARSAYILAN_HAK_MESAJI = "Varsayılan hak 100–1.000.000 token olmalı."

/** Sayı alanı: boş → (null, geçerli); aralıkta tamsayı → (değer, geçerli); aksi → (null, geçersiz). */
fun sayiAlani(metin: String, alt: Int, ust: Int = 1_000_000): Pair<Int?, Boolean> {
    val t = metin.trim()
    if (t.isEmpty()) return null to true
    val n = t.toIntOrNull()
    return if (n != null && n in alt..ust) n to true else null to false
}

// ---------------------------------------------------------------- sürümler (yonetim.js Özet)

/** yonetim.js OLCULER: [yon] "az" = düşük iyi, "cok" = yüksek iyi, null = yön yok. */
class OlcuTanimi(val ad: String, val baslik: String, val yon: String?, val yuzde: Boolean)

val OLCULER = listOf(
    OlcuTanimi("dongu_orani", "Döngü", "az", true),
    OlcuTanimi("tekrar_3gram", "3’lü tekrar", "az", true),
    OlcuTanimi("distinct_2", "Çeşitlilik", "cok", true),
    OlcuTanimi("tekrar_eden_ayni_cevap", "Aynı cevap", "az", true),
    OlcuTanimi("ort_token", "Ort. uzunluk", null, false),
)

private val TR_SAYI = java.util.Locale.forLanguageTag("tr-TR")

/** yonetim.js olcuYaz: en çok 1 ondalık, tr-TR; yüzde ise "%12,5"; yoksa "—". */
fun olcuMetni(v: Double?, yuzde: Boolean): String {
    if (v == null) return "—"
    val bicim = java.text.NumberFormat.getNumberInstance(TR_SAYI).apply {
        maximumFractionDigits = 1
        roundingMode = java.math.RoundingMode.HALF_UP
    }
    return if (yuzde) "%" + bicim.format(v * 100) else bicim.format(v)
}

/** yonetim.js doğallık: toLocaleString('tr-TR') (en çok 3 ondalık) ya da "—". */
fun dogallikMetni(v: Double?): String =
    if (v == null) "—" else java.text.NumberFormat.getNumberInstance(TR_SAYI).apply { maximumFractionDigits = 3 }.format(v)

private val SAYI_PARCASI = Regex("\\d+|\\D+")

/** localeCompare(numeric) benzeri doğal sıra: "v0.3.2" > "v0.3", "v0.10" > "v0.9" (artan). */
val DOGAL_SIRA = Comparator<String> { a, b ->
    val p = SAYI_PARCASI.findAll(a).map { it.value }.toList()
    val q = SAYI_PARCASI.findAll(b).map { it.value }.toList()
    for (i in 0 until minOf(p.size, q.size)) {
        val x = p[i]
        val y = q[i]
        val c = if (x[0].isDigit() && y[0].isDigit()) x.toBigInteger().compareTo(y.toBigInteger()) else x.compareTo(y, ignoreCase = true)
        if (c != 0) return@Comparator c
    }
    p.size.compareTo(q.size)
}

// ---------------------------------------------------------------- başvurular (basvurular.js)

const val KONTENJAN_MESAJI = "Kontenjan 1–10.000 kişi olmalı."

/** Kontenjan alanı: 1–10.000 tamsayı; aksi (boş dahil) null. */
fun kontenjanDegeri(metin: String): Int? = sayiAlani(metin, 1, 10_000).first

fun bosYer(sinir: Int, dolu: Int): Int = maxOf(0, sinir - dolu)

/** Toplu onay çubuğundaki uyarı: seçilen boş yerden çoksa site metni, değilse boş. */
fun topluUyari(secilen: Int, bos: Int): String = if (secilen > bos) "Seçilen $secilen kişi, boş yer $bos: fazlası kontenjana takılır." else ""

/** Toplu onay sonu: [hata] "ad: mesaj" biçiminde ilk hata ya da null. */
fun topluOzeti(tamam: Int, hata: String?): String =
    if (hata != null) "$tamam kişiye davet gönderildi; durdu → $hata" else "$tamam kişiye davet kodu e-postayla gönderildi."
