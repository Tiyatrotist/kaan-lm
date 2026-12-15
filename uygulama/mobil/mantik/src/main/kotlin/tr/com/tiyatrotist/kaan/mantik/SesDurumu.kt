// Ses girişinin durum makinesi: Android SpeechRecognizer olayları -> ekran durumu (saf, değişmez).
package tr.com.tiyatrotist.kaan.mantik

enum class SesHatasi { DUYULMADI, ZAMAN_ASIMI, IZIN_YOK, PAKET_YOK, DESTEK_YOK, MESGUL, DIGER }

fun SesHatasi.mesaj(): String = when (this) {
    SesHatasi.DUYULMADI -> "Seni duyamadım. Bir daha dener misin?"
    SesHatasi.ZAMAN_ASIMI -> "Bir şey duymadım."
    SesHatasi.IZIN_YOK -> "Mikrofon izni gerekli."
    SesHatasi.PAKET_YOK -> "Türkçe ses paketi yüklü değil."
    SesHatasi.DESTEK_YOK -> "Bu telefon Türkçe sesi cihaz içinde tanıyamıyor; yazarak devam edebilirsin."
    SesHatasi.MESGUL -> "Ses tanıma meşgul, birazdan dene."
    SesHatasi.DIGER -> "Ses tanınamadı."
}

/** SpeechRecognizer hata kodunu eşler (7 NO_MATCH, 6 SPEECH_TIMEOUT, 9 izin, 13 dil paketi, 12 dil desteği, 8 meşgul). */
fun sesHatasi(androidKodu: Int): SesHatasi = when (androidKodu) {
    7 -> SesHatasi.DUYULMADI
    6 -> SesHatasi.ZAMAN_ASIMI
    9 -> SesHatasi.IZIN_YOK
    13 -> SesHatasi.PAKET_YOK
    12 -> SesHatasi.DESTEK_YOK
    8 -> SesHatasi.MESGUL
    else -> SesHatasi.DIGER
}

/** Mikrofon rms dB değerini 0..1 aralığına ölçekler. */
fun duzeyOlcekle(rmsDb: Float): Float = ((rmsDb + 2f) / 12f).coerceIn(0f, 1f)

sealed interface SesDurumu {
    data object Bosta : SesDurumu
    data object Hazirlaniyor : SesDurumu
    data class Dinliyor(val araMetin: String = "", val duzey: Float = 0f) : SesDurumu
    data class Cozuluyor(val araMetin: String) : SesDurumu
    data class Bitti(val metin: String) : SesDurumu
    data class Hatali(val neden: SesHatasi) : SesDurumu
}

sealed interface SesOlayi {
    data object Basla : SesOlayi
    data object Hazir : SesOlayi
    data class KismiSonuc(val metin: String) : SesOlayi
    data class Duzey(val rmsDb: Float) : SesOlayi
    data object KonusmaBitti : SesOlayi
    data class Sonuc(val metin: String) : SesOlayi
    data class HataOldu(val neden: SesHatasi) : SesOlayi
    data object Iptal : SesOlayi
}

private fun sonucDurumu(metin: String): SesDurumu =
    if (metin.isBlank()) SesDurumu.Hatali(SesHatasi.DUYULMADI) else SesDurumu.Bitti(metin.trim())

/** Tanımsız (durum, olay) çifti durumu değiştirmez; Iptal ve HataOldu her durumda geçerlidir. */
fun SesDurumu.isle(o: SesOlayi): SesDurumu {
    if (o is SesOlayi.Iptal) return SesDurumu.Bosta
    if (o is SesOlayi.HataOldu) return SesDurumu.Hatali(o.neden)
    return when (this) {
        is SesDurumu.Bosta, is SesDurumu.Bitti, is SesDurumu.Hatali ->
            if (o is SesOlayi.Basla) SesDurumu.Hazirlaniyor else this
        is SesDurumu.Hazirlaniyor -> if (o is SesOlayi.Hazir) SesDurumu.Dinliyor() else this
        is SesDurumu.Dinliyor -> when (o) {
            is SesOlayi.KismiSonuc -> copy(araMetin = o.metin)
            is SesOlayi.Duzey -> copy(duzey = duzeyOlcekle(o.rmsDb))
            is SesOlayi.KonusmaBitti -> SesDurumu.Cozuluyor(araMetin)
            is SesOlayi.Sonuc -> sonucDurumu(o.metin)
            else -> this
        }
        is SesDurumu.Cozuluyor -> if (o is SesOlayi.Sonuc) sonucDurumu(o.metin) else this
    }
}
