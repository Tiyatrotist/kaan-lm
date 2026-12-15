// Ses durum makinesi, hata eşlemesi, düzey ölçeği ve okuma kararı testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class SesDurumuTest {
    @Test
    fun mutlu_yol() {
        var s: SesDurumu = SesDurumu.Bosta
        listOf(SesOlayi.Basla, SesOlayi.Hazir, SesOlayi.KismiSonuc("Ankara'nın"), SesOlayi.Duzey(10f), SesOlayi.KonusmaBitti)
            .forEach { s = s.isle(it) }
        assertEquals(SesDurumu.Cozuluyor("Ankara'nın"), s)
        assertEquals(SesDurumu.Bitti("Ankara'nın nüfusu kaç"), s.isle(SesOlayi.Sonuc(" Ankara'nın nüfusu kaç ")))
    }

    @Test
    fun bos_sonuc_duyulmadi() = assertEquals(
        SesDurumu.Hatali(SesHatasi.DUYULMADI),
        SesDurumu.Dinliyor().isle(SesOlayi.Sonuc("  ")),
    )

    @Test
    fun dinlerken_ikinci_basla_yok_sayilir() =
        assertEquals(SesDurumu.Dinliyor("a"), SesDurumu.Dinliyor("a").isle(SesOlayi.Basla))

    @Test
    fun iptal() = assertEquals(SesDurumu.Bosta, SesDurumu.Dinliyor("a").isle(SesOlayi.Iptal))

    @Test
    fun android_kodlari() {
        assertEquals(SesHatasi.DUYULMADI, sesHatasi(7))
        assertEquals(SesHatasi.PAKET_YOK, sesHatasi(13))
        assertEquals(SesHatasi.DIGER, sesHatasi(2))
    }

    @Test
    fun duzey() {
        assertEquals(0f, duzeyOlcekle(-5f))
        assertEquals(1f, duzeyOlcekle(20f))
        assertEquals(0.5f, duzeyOlcekle(4f))
    }

    @Test
    fun okuma_karari() {
        assertTrue(okunmali(OtomatikOkuma.SESLE_SORUNCA, true))
        assertFalse(okunmali(OtomatikOkuma.SESLE_SORUNCA, false))
        assertTrue(okunmali(OtomatikOkuma.HER_ZAMAN, false))
        assertFalse(okunmali(OtomatikOkuma.KAPALI, true))
    }
}
