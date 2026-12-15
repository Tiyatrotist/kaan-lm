// Gelen niyet çözümleme testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class GelenNiyetTest {
    private val alan = "kaan.tiyatrotist.com.tr"

    @Test
    fun davet_baglantisi() {
        assertEquals(GelenNiyet.Davet("abcd1234"), baglantiCoz("https", alan, "/", mapOf("davet" to " abcd1234 ")))
        assertEquals(GelenNiyet.Davet("abcd1234"), baglantiCoz("https", alan, "", mapOf("davet" to "abcd1234")))
        assertNull(baglantiCoz("https", alan, "/baska", mapOf("davet" to "abcd1234")))
        assertNull(baglantiCoz("https", alan, "/", emptyMap()))
        assertNull(baglantiCoz("https", alan, "/", mapOf("davet" to "a".repeat(65))))
    }

    @Test
    fun dogrula_baglantisi() {
        val jeton = "j".repeat(32)
        assertEquals(GelenNiyet.Dogrula(jeton), baglantiCoz("https", alan, "/basvuru/", mapOf("dogrula" to jeton)))
        assertEquals(GelenNiyet.Dogrula(jeton), baglantiCoz("https", alan, "/basvuru", mapOf("dogrula" to jeton)))
        assertNull(baglantiCoz("https", alan, "/basvuru/", mapOf("dogrula" to "j".repeat(15))))
        assertNull(baglantiCoz("https", alan, "/basvuru/", mapOf("dogrula" to "j".repeat(101))))
        assertNull(baglantiCoz("https", alan, "/", mapOf("dogrula" to jeton)))
    }

    @Test
    fun yabanci_alan_reddedilir() {
        assertNull(baglantiCoz("https", "kaan.tiyatrotist.com.tr.kotu.example", "/", mapOf("davet" to "abcd1234")))
        assertNull(baglantiCoz("https", "example.com", "/", mapOf("davet" to "abcd1234")))
        assertNull(baglantiCoz("https", null, "/", mapOf("davet" to "abcd1234")))
    }

    @Test
    fun http_reddedilir() {
        assertNull(baglantiCoz("http", alan, "/", mapOf("davet" to "abcd1234")))
        assertNull(baglantiCoz(null, alan, "/", mapOf("davet" to "abcd1234")))
    }

    @Test
    fun kisa_kod_reddedilir() {
        assertNull(baglantiCoz("https", alan, "/", mapOf("davet" to "abc")))
        assertNull(baglantiCoz("https", alan, "/", mapOf("davet" to "   abc  ")))
    }

    @Test
    fun soru_metni_kirpilir_ve_sinirlanir() {
        assertNull(soruMetni(null))
        assertNull(soruMetni("  \n "))
        assertEquals("merhaba", soruMetni("  merhaba \n"))
        assertEquals(2000, soruMetni("a".repeat(3000))!!.length)
    }

    @Test
    fun bekleyen_metin_giristen_sonra() {
        assertEquals(null to "soru", bekleyenMetniUygula(false, "soru"))
        assertEquals("soru" to null, bekleyenMetniUygula(true, "soru"))
        assertEquals(null to null, bekleyenMetniUygula(true, null))
        assertEquals(null to null, bekleyenMetniUygula(false, null))
    }
}
