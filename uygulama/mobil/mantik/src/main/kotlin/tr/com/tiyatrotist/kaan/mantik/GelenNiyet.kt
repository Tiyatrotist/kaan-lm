// Dışarıdan gelen niyetler: davet/doğrulama bağlantıları ve "Kaan'a sor" metni; saf çözümleme.
package tr.com.tiyatrotist.kaan.mantik

private const val SITE_ALANI = "kaan.tiyatrotist.com.tr"
private const val SORU_SINIRI = 2000
private val DAVET_UZUNLUK = 4..64
private val JETON_UZUNLUK = 16..100

sealed interface GelenNiyet {
    data class Davet(val kod: String) : GelenNiyet
    data class Dogrula(val jeton: String) : GelenNiyet
    data class Soru(val metin: String) : GelenNiyet
}

/** Yalnız `https://kaan.tiyatrotist.com.tr`: `/?davet=` ve `/basvuru/?dogrula=`; gerisi null (yok sayılır). */
fun baglantiCoz(sema: String?, alan: String?, yol: String?, sorgu: Map<String, String>): GelenNiyet? {
    if (sema != "https" || alan != SITE_ALANI) return null
    return when (yol ?: "") {
        "", "/" -> sorgu["davet"]?.trim()?.takeIf { it.length in DAVET_UZUNLUK }?.let { GelenNiyet.Davet(it) }
        "/basvuru", "/basvuru/" -> sorgu["dogrula"]?.trim()?.takeIf { it.length in JETON_UZUNLUK }?.let { GelenNiyet.Dogrula(it) }
        else -> null
    }
}

/** Seçili/paylaşılan metin: kırpılır, boşsa null, ≤2000 karakter. */
fun soruMetni(ham: CharSequence?): String? = ham?.toString()?.trim()?.take(SORU_SINIRI)?.trim()?.ifEmpty { null }

/** Bekleyen soru [giris] (girişli ve boşta; çağıran ikisini birleştirir) ise panele düşer: (panele düşecek, bekleyen kalan). */
fun bekleyenMetniUygula(giris: Boolean, bekleyen: String?): Pair<String?, String?> =
    if (giris && bekleyen != null) bekleyen to null else null to bekleyen
