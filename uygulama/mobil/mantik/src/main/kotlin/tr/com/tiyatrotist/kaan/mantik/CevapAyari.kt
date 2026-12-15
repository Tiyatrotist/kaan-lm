// Kullanıcının cevap ayarı (sıcaklık, uzunluk, kaynaklı arama) ve Hızlı/Dengeli/Ayrıntılı ön ayarları.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.Serializable

/** [sicaklik] null = modelin önerisi. */
@Serializable
data class CevapAyari(val sicaklik: Float? = null, val enFazlaToken: Int = 120, val kaynakli: Boolean = false)

/** Ön ayarlar yalnız cevap uzunluğunu seçer; sıcaklık modelin önerisine kalır (efor.js). */
enum class Efor(val etiket: String, val aciklama: String, val token: Int) {
    HIZLI("Hızlı", "Kısa ve çabuk cevap, yaklaşık 8 sn", 60),
    DENGELI("Dengeli", "Önerilen; yaklaşık 15 sn", 120),
    AYRINTILI("Ayrıntılı", "Uzun cevap, yaklaşık 30 sn", 240),
}

/** Sıcaklık 0–1,5 ve 0,05 adımlı; token 20–300 ve 10 adımlı. */
fun CevapAyari.duzelt(): CevapAyari = copy(
    sicaklik = sicaklik?.coerceIn(0f, 1.5f)?.let { Math.round(it * 20) / 20f },
    enFazlaToken = (((enFazlaToken.coerceIn(20, 300) + 5) / 10) * 10).coerceIn(20, 300),
)

/** Ayar bir ön ayara uyuyorsa o; yoksa null ("Özel"). */
fun CevapAyari.efor(): Efor? = Efor.entries.firstOrNull { sicaklik == null && it.token == enFazlaToken }

/** Sunucuya gidecek gövde; [kaynakli] yalnız anahtar görünür ve açıksa true, aksi halde alan hiç yazılmaz. */
fun istekKur(mesajlar: List<Mesaj>, ayar: CevapAyari, kaynakliGorunur: Boolean): SohbetIstegi =
    SohbetIstegi(
        mesajlar,
        sicaklik = ayar.sicaklik,
        enFazlaToken = ayar.enFazlaToken,
        kaynakli = if (kaynakliGorunur && ayar.kaynakli) true else null,
    )
