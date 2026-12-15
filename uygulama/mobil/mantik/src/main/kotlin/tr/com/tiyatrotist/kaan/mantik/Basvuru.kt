// Beta başvurusu: /v1/basvuru istek modeli ve form denetimi (arayuz/basvuru/basvuru.js ile aynı koşullar ve metinler).
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** Boş ad/neden null kalır ve JSON'a yazılmaz; [webSitesi] bal küpü alanı hep boş gider. */
@Serializable
data class BasvuruIstegi(
    val eposta: String,
    val ad: String? = null,
    val neden: String? = null,
    val riza: Boolean = true,
    @SerialName("web_sitesi") val webSitesi: String = "",
)

@Serializable
data class BasvuruYaniti(val mesaj: String = "")

@Serializable
data class BasvuruDogrulaYaniti(val durum: String = "")

// HTML <input type=email> (WHATWG) geçerlilik deseni; site formu checkValidity() ile bunu kullanır.
// shortcut: IDN (ASCII dışı) alan adı punycode'a çevrilmez, reddedilir; sunucu da yalnız ASCII kabul eder.
private val EPOSTA_DESENI = Regex(
    "^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$",
)

/** Form hatası (site metniyle) ya da geçerliyse null. E-posta alanı 254 karakterle sınırlıdır (maxlength + sunucu). */
fun basvuruDenetle(eposta: String, riza: Boolean): String? {
    val e = eposta.trim()
    if (e.isEmpty() || e.length > 254 || !EPOSTA_DESENI.matches(e)) return "Geçerli bir e-posta adresi yaz."
    if (!riza) return "Devam etmek için onay kutusunu işaretle."
    return null
}

/** Alanları kırpar, boş ad/nedeni null yapar (sitenin trim'iyle aynı). */
fun basvuruIstegiKur(eposta: String, ad: String, neden: String) =
    BasvuruIstegi(eposta.trim(), ad.trim().ifEmpty { null }, neden.trim().ifEmpty { null })
