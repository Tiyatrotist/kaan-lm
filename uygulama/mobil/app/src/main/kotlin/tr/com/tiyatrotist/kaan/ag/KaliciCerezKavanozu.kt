// Oturum çerezlerini "cerezler" SharedPreferences'ta saklayan CookieJar; yalnız API ana makinesine ait çerezleri tutar.
package tr.com.tiyatrotist.kaan.ag

import android.content.Context
import okhttp3.Cookie
import okhttp3.CookieJar
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrl
import tr.com.tiyatrotist.kaan.BuildConfig

class KaliciCerezKavanozu(
    context: Context,
    tabanAdres: String = BuildConfig.API_TABANI,
) : CookieJar {
    private val taban: HttpUrl = tabanAdres.toHttpUrl()
    private val tercihler = context.applicationContext.getSharedPreferences("cerezler", Context.MODE_PRIVATE)

    @Synchronized
    override fun saveFromResponse(url: HttpUrl, cookies: List<Cookie>) {
        if (url.host != taban.host) return
        val tum = oku().associateByTo(LinkedHashMap()) { anahtar(it) }
        cookies.forEach { tum[anahtar(it)] = it } // aynı ad/alan/yol yenisiyle ezilir
        yaz(tum.values.filter { it.expiresAt > simdi() }) // süresi geçmiş (silme) çerezleri atılır
    }

    @Synchronized
    override fun loadForRequest(url: HttpUrl): List<Cookie> {
        if (url.host != taban.host) return emptyList()
        return oku().filter { it.expiresAt > simdi() && it.matches(url) }
    }

    /** Süresi geçmemiş en az bir çerez var mı. */
    @Synchronized
    fun gecerliVar(): Boolean = oku().any { it.expiresAt > simdi() }

    @Synchronized
    fun temizle() {
        tercihler.edit().clear().apply()
    }

    private fun simdi() = System.currentTimeMillis()

    private fun anahtar(c: Cookie) = "${c.name};${c.domain};${c.path}"

    private fun oku(): List<Cookie> =
        tercihler.all.values.mapNotNull { (it as? String)?.let { s -> Cookie.parse(taban, s) } }

    private fun yaz(liste: List<Cookie>) {
        tercihler.edit().clear().apply {
            liste.forEach { putString(anahtar(it), it.toString()) }
        }.apply()
    }
}
