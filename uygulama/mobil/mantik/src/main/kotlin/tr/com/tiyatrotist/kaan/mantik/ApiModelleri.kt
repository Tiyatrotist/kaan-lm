// Kaan sunucusu API'sinin istek/yanıt modelleri ve ortak JSON ayarı.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** Tüm API konuşmaları için ortak JSON: bilinmeyen alanlar yok sayılır, null alanlar yazılmaz, varsayılanlar yazılır. */
@OptIn(ExperimentalSerializationApi::class)
val KaanJson: Json = Json {
    ignoreUnknownKeys = true
    explicitNulls = false
    encodeDefaults = true
}

/** Sohbet mesajı; [rol] "kullanici" ya da "asistan". */
@Serializable
data class Mesaj(val rol: String, val icerik: String)

@Serializable
data class SohbetIstegi(
    val mesajlar: List<Mesaj>,
    val akis: Boolean = true,
    val sicaklik: Float? = null,
    @SerialName("top_k") val topK: Int = 50,
    @SerialName("top_p") val topP: Float = 0.95f,
    @SerialName("tekrar_cezasi") val tekrarCezasi: Float = 1.15f,
    @SerialName("en_fazla_token") val enFazlaToken: Int = 120,
    val kaynakli: Boolean? = null,
)

/** Yanıt kaynağı; sunucunun "metin" alanı bilerek atılır. */
@Serializable
data class Kaynak(val baslik: String, val kaynak: String = "Vikipedi")

@Serializable
data class Saglik(
    val durum: String,
    val mesgul: Boolean = false,
    val dinleniyor: Boolean = false,
    @SerialName("calisma_sn") val calismaSn: Long = 0,
)

/** Açık kalma süresi, ayarlar.js sureYaz ile aynı biçimde: "59 sn", "1 dk", "1 sa 6 dk", "2 gün 7 sa". */
fun calismaSuresiMetni(sn: Long): String {
    if (sn < 60) return "$sn sn"
    val dk = sn / 60
    if (dk < 60) return "$dk dk"
    val sa = dk / 60
    return if (sa < 24) "$sa sa ${dk % 60} dk" else "${sa / 24} gün ${sa % 24} sa"
}

@Serializable
data class Onerilen(val sicaklik: Float? = null)

@Serializable
data class Ozellikler(
    val kaynakli: Boolean = false,
    @SerialName("niyet_yonlendirici") val niyetYonlendirici: Boolean = false,
    @SerialName("tekrar_yasagi") val tekrarYasagi: Boolean = false,
)

@Serializable
data class ModelBilgisi(
    val ad: String = "Kaan",
    val surum: String = "",
    val uyari: String = "",
    @SerialName("parametre_sayisi") val parametreSayisi: Long = 0,
    @SerialName("baglam_uzunlugu") val baglamUzunlugu: Int = 0,
    val onerilen: Onerilen = Onerilen(),
    val ozellikler: Ozellikler = Ozellikler(),
)

/** Kaynaklı arama anahtarı yalnız model destekliyorsa ve niyet yönlendirici yoksa gösterilir. */
fun ModelBilgisi.kaynakAnahtariGorunur(): Boolean = ozellikler.kaynakli && !ozellikler.niyetYonlendirici

/** Kullanım hakkı; /v1/ben ve /v1/oturum/davet gövdesinin üst düzeyinden okunur. */
@Serializable
data class HakBilgisi(
    @SerialName("token_toplam") val tokenToplam: Int,
    @SerialName("token_kalan") val tokenKalan: Int,
    @SerialName("token_kullanilan") val tokenKullanilan: Int,
    @SerialName("mesaj_bugun") val mesajBugun: Int = 0,
    @SerialName("tahmini_cevap") val tahminiCevap: Int = 0,
    val yenilenme: String = "",
)

@Serializable
data class Hata(val kod: String, val mesaj: String, val yenilenme: String? = null)

/** İşlem sonucu: değer ya da hata. */
sealed interface Sonuc<out T> {
    data class Basarili<T>(val deger: T) : Sonuc<T>
    data class Basarisiz(val hata: Hata) : Sonuc<Nothing>
}
