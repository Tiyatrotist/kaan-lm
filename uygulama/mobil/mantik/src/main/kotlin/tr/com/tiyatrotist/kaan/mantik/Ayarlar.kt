// Kullanıcı ayarları için saf Kotlin türleri (tema seçimi vb.).
package tr.com.tiyatrotist.kaan.mantik

/** Uygulama teması: cihazı izle, hep açık ya da hep koyu. */
enum class Tema { SISTEM, ACIK, KOYU }

/** Asistan yanıtlarının sesli okunma tercihi. */
enum class OtomatikOkuma { SESLE_SORUNCA, HER_ZAMAN, KAPALI }

/** Yanıt otomatik okunmalı mı; [sesle] soru sesle sorulduysa true. */
fun okunmali(ayar: OtomatikOkuma, sesle: Boolean): Boolean = when (ayar) {
    OtomatikOkuma.SESLE_SORUNCA -> sesle
    OtomatikOkuma.HER_ZAMAN -> true
    OtomatikOkuma.KAPALI -> false
}
