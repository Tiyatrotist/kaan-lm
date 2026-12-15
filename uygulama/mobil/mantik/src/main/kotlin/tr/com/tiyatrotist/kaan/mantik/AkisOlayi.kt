// Akış (SSE) yanıtındaki tek bir olayın data JSON'unu çözer; satır çerçevelemesi okhttp-sse'nindir.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.KSerializer
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.builtins.serializer
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject

sealed interface AkisOlayi {
    data class Kaynaklar(val liste: List<Kaynak>) : AkisOlayi
    data class Sira(val n: Int) : AkisOlayi
    data class Parca(val metin: String) : AkisOlayi
    data class Bitti(val bitisNedeni: String?, val tur: String?, val niyet: String?, val gorevli: String?) : AkisOlayi
    data class HataOlayi(val hata: Hata) : AkisOlayi

    /** İstemci üretir: yanıt başlığı X-Kapi-Kirpildi: 1. */
    data object Kirpildi : AkisOlayi
}

/** Alan yoksa ya da null ise null; yanlış tipteyse istisna fırlatır (çağıran yakalar). */
private fun <T : Any> JsonObject.alan(ad: String, s: KSerializer<T>): T? =
    this[ad]?.takeIf { it !is JsonNull }?.let { KaanJson.decodeFromJsonElement(s, it) }

/**
 * Önceliği hata, kaynaklar, sira, bitti, parca olan olayı çözer.
 * Tanınmayan, bozuk, nesne olmayan ya da alanı yanlış tipte gelen girdi için null döner (istisna yok).
 */
fun olayCoz(veri: String): AkisOlayi? {
    return try {
        val o = KaanJson.parseToJsonElement(veri) as? JsonObject ?: return null
        o.alan("hata", Hata.serializer())?.let { return AkisOlayi.HataOlayi(it) }
        o.alan("kaynaklar", ListSerializer(Kaynak.serializer()))?.let { return AkisOlayi.Kaynaklar(it) }
        o.alan("sira", Int.serializer())?.let { return AkisOlayi.Sira(it) }
        if (o.alan("bitti", Boolean.serializer()) == true) {
            return AkisOlayi.Bitti(
                o.alan("bitis_nedeni", String.serializer()),
                o.alan("tur", String.serializer()),
                o.alan("niyet", String.serializer()),
                o.alan("gorevli", String.serializer()),
            )
        }
        o.alan("parca", String.serializer())?.let { AkisOlayi.Parca(it) }
    } catch (e: RuntimeException) { // SerializationException dahil; ilkel serializer nesne/dizide kütüphane içinden IndexOutOfBounds da atar, sözleşme "asla istisna yok"
        null
    }
}
