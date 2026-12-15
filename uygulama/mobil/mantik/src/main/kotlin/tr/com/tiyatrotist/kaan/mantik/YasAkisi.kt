// Yaş doğrulama akışı (kapi/yas.py): uç modelleri ve durum geçişleri; kamera/ağ içermez.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class YasAdimi(val kod: String, val metin: String)

@Serializable
data class YasBaslangic(
    val oturum: String,
    val adimlar: List<YasAdimi>,
    val sure: Int = 90,
    @SerialName("kalan_deneme") val kalanDeneme: Int? = null,
)

/** [adim] sunucunun o anki adım sırası (0 tabanlı); bitince adım sayısına eşit olabilir. [oran] o adımdaki ilerleme, 0..1. */
@Serializable
data class KareYaniti(
    val adim: Int? = null,
    val yuz: Boolean = false,
    val ipucu: String? = null,
    val bitti: Boolean = false,
    val oran: Float = 0f,
    val sonuc: String? = null,
    @SerialName("kalan_deneme") val kalanDeneme: Int? = null,
)

sealed interface YasDurumu {
    data object Riza : YasDurumu
    data object Basliyor : YasDurumu
    data class Adim(val sira: Int, val metin: String, val ipucu: String?, val oran: Float) : YasDurumu
    data object Dogrulandi : YasDurumu
    /** [ipucu]: son karenin ipucu (ör. "Süre doldu."). */
    data class Basarisiz(val kalanDeneme: Int?, val ipucu: String? = null) : YasDurumu
    data class Hata(val mesaj: String, val yenidenDenenebilir: Boolean) : YasDurumu
}

private fun adimDurumu(b: YasBaslangic, sira: Int, ipucu: String?, oran: Float): YasDurumu {
    val s = sira.coerceIn(0, b.adimlar.lastIndex)
    return YasDurumu.Adim(s, b.adimlar[s].metin, ipucu, oran)
}

fun yasBasladi(b: YasBaslangic): YasDurumu = adimDurumu(b, 0, null, 0f)

/** Sıra sunucudan gelir (adım ilerleyince kare yanıtı yeni sırayı taşır); gelmezse mevcut sıra korunur. */
fun kareSonrasi(d: YasDurumu, b: YasBaslangic, y: KareYaniti): YasDurumu {
    if (y.bitti) {
        return if (y.sonuc == "dogrulandi") YasDurumu.Dogrulandi else YasDurumu.Basarisiz(y.kalanDeneme, y.ipucu)
    }
    val sira = y.adim ?: (d as? YasDurumu.Adim)?.sira ?: 0
    return adimDurumu(b, sira, y.ipucu, y.oran)
}

/** `gecersiz_kare` tek karenin kaybıdır: null = durum değişmez. Diğer hatalar akışı keser; yalnız `oturum_yok` yeniden başlatılabilir. */
fun yasHatasi(h: Hata): YasDurumu? =
    if (h.kod == "gecersiz_kare") null else YasDurumu.Hata(h.mesaj, h.kod == "oturum_yok")

/** Halkanın doluluğu (site gibi): (adım sırası + adımdaki oran) / adım sayısı, 0..1. */
fun yasIlerlemesi(sira: Int, oran: Float, adimSayisi: Int): Float =
    if (adimSayisi <= 0) 0f else ((sira + oran) / adimSayisi).coerceIn(0f, 1f)

/** Başarısız sonuç metni (oturum.js yasBitti); [kalanDeneme] bilinmiyorsa hak sayısı söylenmez. */
fun yasBasarisizMetni(kalanDeneme: Int?): String = when {
    kalanDeneme == 0 -> "Yüzünden 18 yaşından büyük olduğunu doğrulayamadık ve bugünkü hakkın doldu. Yarın yeniden deneyebilirsin."
    else -> "Yüzünden 18 yaşından büyük olduğunu doğrulayamadık. Işığın iyi olduğu bir yerde, yüzün dairenin içini dolduracak şekilde yeniden dene" +
        (if (kalanDeneme != null) " (bugün $kalanDeneme hakkın kaldı)." else ".")
}
