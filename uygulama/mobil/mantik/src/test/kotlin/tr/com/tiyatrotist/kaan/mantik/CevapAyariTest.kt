// CevapAyari: sınırlama/yuvarlama ve efor ön ayarı eşleşmesi testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class CevapAyariTest {
    @Test
    fun duzelt_sinirlar() {
        assertEquals(CevapAyari(1.5f, 300), CevapAyari(9f, 999).duzelt())
        assertEquals(CevapAyari(0f, 20), CevapAyari(-1f, 1).duzelt())
        assertEquals(0.7f, CevapAyari(0.72f).duzelt().sicaklik)
        assertEquals(0.75f, CevapAyari(0.73f).duzelt().sicaklik)
        assertEquals(130, CevapAyari(enFazlaToken = 125).duzelt().enFazlaToken)
        assertEquals(120, CevapAyari(enFazlaToken = 124).duzelt().enFazlaToken)
        assertEquals(300, CevapAyari(enFazlaToken = 298).duzelt().enFazlaToken)
        assertNull(CevapAyari().duzelt().sicaklik)
    }

    @Test
    fun efor_eslesir_ve_ozel() {
        assertEquals(Efor.HIZLI, CevapAyari(enFazlaToken = 60).efor())
        assertEquals(Efor.DENGELI, CevapAyari().efor())
        assertEquals(Efor.AYRINTILI, CevapAyari(enFazlaToken = 240).efor())
        assertNull(CevapAyari(sicaklik = 0.7f).efor())
        assertNull(CevapAyari(enFazlaToken = 100).efor())
        assertEquals("Hızlı", Efor.HIZLI.etiket)
        assertEquals("Önerilen; yaklaşık 15 sn", Efor.DENGELI.aciklama)
    }
}
