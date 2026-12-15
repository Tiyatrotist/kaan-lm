// Kullanıcı ayarlarını "ayarlar" SharedPreferences'ta saklayan ve StateFlow olarak sunan depo.
package tr.com.tiyatrotist.kaan.depo

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import tr.com.tiyatrotist.kaan.mantik.CevapAyari
import tr.com.tiyatrotist.kaan.mantik.OtomatikOkuma
import tr.com.tiyatrotist.kaan.mantik.Tema
import tr.com.tiyatrotist.kaan.mantik.duzelt

data class AyarDegerleri(
    val tema: Tema = Tema.SISTEM,
    val otomatikOkuma: OtomatikOkuma = OtomatikOkuma.SESLE_SORUNCA,
    val okumaHizi: Float = 1.0f,
    val hemenGonder: Boolean = false,
    val sahteSunucu: Boolean = false,
    val cevap: CevapAyari = CevapAyari(),
)

class AyarDeposu(context: Context) {
    private val tercihler = context.applicationContext.getSharedPreferences("ayarlar", Context.MODE_PRIVATE)
    private val _degerler = MutableStateFlow(oku())
    val degerler: StateFlow<AyarDegerleri> = _degerler.asStateFlow()

    /** Sunucudan en son gelen kalıcı uyarı; çevrimdışı açılışta da gösterilsin diye saklanır (ayarlardan ayrı). */
    var sonUyari: String
        get() = tercihler.getString("sonUyari", null).orEmpty()
        set(v) = tercihler.edit().putString("sonUyari", v).apply()

    /** Rıza penceresi bu cihazda bu hesap için gösterildi mi (kapatılsa da bir daha çıkmaz). Ayarlardan ayrı, hesap kimliğine bağlı. */
    fun rizaSoruldu(kullaniciId: String): Boolean = tercihler.getBoolean("rizaSoruldu_$kullaniciId", false)

    fun rizaSorulduYaz(kullaniciId: String) = tercihler.edit().putBoolean("rizaSoruldu_$kullaniciId", true).apply()

    /** Yeni değeri akışa ve tercihlere yazar; okuma hızı 0.5–2.0 aralığına, cevap ayarı sınırlarına sıkıştırılır. */
    fun guncelle(degistir: (AyarDegerleri) -> AyarDegerleri) {
        _degerler.update { eski ->
            val yeni = degistir(eski).let { it.copy(okumaHizi = it.okumaHizi.coerceIn(HIZ_ALT, HIZ_UST), cevap = it.cevap.duzelt()) }
            yaz(yeni)
            yeni
        }
    }

    private fun oku(): AyarDegerleri {
        val v = AyarDegerleri()
        return AyarDegerleri(
            tema = enumOku("tema", v.tema),
            otomatikOkuma = enumOku("otomatikOkuma", v.otomatikOkuma),
            okumaHizi = tercihler.getFloat("okumaHizi", v.okumaHizi).coerceIn(HIZ_ALT, HIZ_UST),
            hemenGonder = tercihler.getBoolean("hemenGonder", v.hemenGonder),
            sahteSunucu = tercihler.getBoolean("sahteSunucu", v.sahteSunucu),
            cevap = CevapAyari(
                sicaklik = if (tercihler.contains("sicaklik")) tercihler.getFloat("sicaklik", 0f) else null,
                enFazlaToken = tercihler.getInt("enFazlaToken", v.cevap.enFazlaToken),
                kaynakli = tercihler.getBoolean("kaynakli", v.cevap.kaynakli),
            ).duzelt(),
        )
    }

    private fun yaz(a: AyarDegerleri) {
        val e = tercihler.edit()
            .putString("tema", a.tema.name)
            .putString("otomatikOkuma", a.otomatikOkuma.name)
            .putFloat("okumaHizi", a.okumaHizi)
            .putBoolean("hemenGonder", a.hemenGonder)
            .putBoolean("sahteSunucu", a.sahteSunucu)
            .putInt("enFazlaToken", a.cevap.enFazlaToken)
            .putBoolean("kaynakli", a.cevap.kaynakli)
        val t = a.cevap.sicaklik
        if (t == null) e.remove("sicaklik") else e.putFloat("sicaklik", t) // anahtar yok = modelin önerisi
        e.apply()
    }

    /** Saklanan ad bilinmiyorsa varsayılan döner. */
    private inline fun <reified T : Enum<T>> enumOku(anahtar: String, varsayilan: T): T =
        tercihler.getString(anahtar, null)?.let { ad -> enumValues<T>().firstOrNull { it.name == ad } } ?: varsayilan

    private companion object {
        const val HIZ_ALT = 0.5f
        const val HIZ_UST = 2.0f
    }
}
