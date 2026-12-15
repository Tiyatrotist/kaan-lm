// Başvuru form denetimi ve istek gövdesi testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class BasvuruTest {
    private val EPOSTA_HATASI = "Geçerli bir e-posta adresi yaz."

    @Test
    fun eposta_denetimi() {
        assertEquals(EPOSTA_HATASI, basvuruDenetle("", true))
        assertEquals(EPOSTA_HATASI, basvuruDenetle("   ", true))
        assertEquals(EPOSTA_HATASI, basvuruDenetle("ad", true))
        assertEquals(EPOSTA_HATASI, basvuruDenetle("ad@", true))
        assertEquals(EPOSTA_HATASI, basvuruDenetle("a b@alan.com", true))
        assertEquals(EPOSTA_HATASI, basvuruDenetle("ad@alan..com", true))
        assertNull(basvuruDenetle("ad@alan.com", true))
        assertNull(basvuruDenetle("  ad@alan.com  ", true)) // site trim eder
        assertNull(basvuruDenetle("a@b", true)) // tarayıcının email denetimi noktasız alan adını kabul eder; sunucu reddeder
        assertNull(basvuruDenetle("a".repeat(248) + "@b.com", true)) // 254
        assertEquals(EPOSTA_HATASI, basvuruDenetle("a".repeat(249) + "@b.com", true)) // 255
    }

    @Test
    fun riza_zorunlu() {
        assertEquals("Devam etmek için onay kutusunu işaretle.", basvuruDenetle("ad@alan.com", false))
        assertEquals(EPOSTA_HATASI, basvuruDenetle("", false)) // önce e-posta denetlenir
    }

    @Test
    fun bos_alanlar_gonderilmez() {
        val j = KaanJson.encodeToString(BasvuruIstegi.serializer(), basvuruIstegiKur(" ad@alan.com ", "  ", ""))
        assertFalse("\"ad\"" in j)
        assertFalse("\"neden\"" in j)
        assertTrue("\"eposta\":\"ad@alan.com\"" in j)
        assertTrue("\"riza\":true" in j)
        assertTrue("\"web_sitesi\":\"\"" in j)
        val dolu = KaanJson.encodeToString(BasvuruIstegi.serializer(), basvuruIstegiKur("ad@alan.com", " Ali ", " ödev "))
        assertTrue("\"ad\":\"Ali\"" in dolu && "\"neden\":\"ödev\"" in dolu)
    }
}
