// Hesap ekranının modelleri: /v1/ben, oturum açık cihazlar ve "son kullanım" metni (oturum.js ile aynı).
package tr.com.tiyatrotist.kaan.mantik

import java.time.Instant
import java.time.ZoneId
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Kullanici(val id: String = "", val ad: String? = null, val durum: String = "etkin", val rol: String = "kullanici")

@Serializable
data class Riza(val degerlendirme: Boolean = false, val egitim: Boolean = false, val onaylandi: Boolean = false)

@Serializable
data class YasBilgisi(val durum: String? = null, val gerekli: Boolean = false)

@Serializable
data class Ben(
    val kullanici: Kullanici = Kullanici(),
    val riza: Riza = Riza(),
    val yas: YasBilgisi = YasBilgisi(),
    @SerialName("paylasim_sayisi") val paylasimSayisi: Int = 0,
)

data class BenYaniti(val ben: Ben, val hak: HakBilgisi)

/** /v1/ben gövdesi: hak alanları üst düzeyde olduğundan aynı JSON iki kez çözülür. */
fun benCoz(json: String): BenYaniti = BenYaniti(KaanJson.decodeFromString<Ben>(json), KaanJson.decodeFromString<HakBilgisi>(json))

@Serializable
data class Cihaz(
    val id: String,
    val cihaz: String,
    @SerialName("son_kullanim") val sonKullanim: Long,
    @SerialName("bu_cihaz") val buCihaz: Boolean,
)

/** [kodlaGiris]: false ise hesap grup davetiyesiyle açılmıştır (ipucu metni değişir). */
@Serializable
data class CihazListesi(
    val sinir: Int = 3,
    @SerialName("kodla_giris") val kodlaGiris: Boolean = true,
    val cihazlar: List<Cihaz> = emptyList(),
)

private val AYLAR = listOf("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")

/** oturum.js gunAd: <1 sa "şimdi", <24 sa "bugün", <48 sa "dün", sonrası "1 Kasım" (yıl yok). */
fun sonKullanimMetni(sn: Long, simdi: Long, bolge: ZoneId): String {
    val fark = simdi - sn
    return when {
        fark < 3600 -> "şimdi"
        fark < 86400 -> "bugün"
        fark < 2 * 86400 -> "dün"
        else -> Instant.ofEpochSecond(sn).atZone(bolge).let { "${it.dayOfMonth} ${AYLAR[it.monthValue - 1]}" }
    }
}
