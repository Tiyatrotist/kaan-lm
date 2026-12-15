// Sunucu hata gövdesini çözer ve hata kodunu arayüz tepkisine eşler.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.Serializable

val BILINMEYEN_HATA = Hata("bilinmeyen", "Kaan'a şu an ulaşılamıyor. Biraz sonra tekrar dene.")
val KOPMA_HATASI = Hata("baglanti_koptu", "Bağlantı koptu.")

/** Sunucunun {"hata":{...}} zarfı. */
@Serializable
private data class HataZarfi(val hata: Hata)

/** Gövde {"hata":{...}} biçiminde değilse (HTML, boş, bozuk JSON) [BILINMEYEN_HATA] döner. */
fun hataGovdesiCoz(govde: String?): Hata {
    if (govde == null) return BILINMEYEN_HATA
    return try {
        KaanJson.decodeFromString(HataZarfi.serializer(), govde).hata
    } catch (e: IllegalArgumentException) { // SerializationException de buna dahil
        BILINMEYEN_HATA
    }
}

enum class HataTepkisi { GIRISE_DON, KOTA, BILGI, MESGUL, YAS_DOGRULAMA, BAGLANTI, YALNIZ_MESAJ }

/** Hata koduna göre arayüzün vereceği tepki; bilinmeyen kod yalnız mesaj gösterir. */
fun tepki(kod: String): HataTepkisi = when (kod) {
    "giris_gerekli" -> HataTepkisi.GIRISE_DON
    "kota_doldu" -> HataTepkisi.KOTA
    "dinleniyor", "bakimda", "hazir_degil" -> HataTepkisi.BILGI
    "mesgul" -> HataTepkisi.MESGUL
    "yas_dogrulama" -> HataTepkisi.YAS_DOGRULAMA
    "baglanti_koptu" -> HataTepkisi.BAGLANTI
    else -> HataTepkisi.YALNIZ_MESAJ
}
