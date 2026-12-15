// Hata kodu eşlemesi ve hata gövdesi çözümünün testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals

class HataEslesmeTest {
    @Test
    fun eslemeler() {
        assertEquals(HataTepkisi.GIRISE_DON, tepki("giris_gerekli"))
        assertEquals(HataTepkisi.KOTA, tepki("kota_doldu"))
        listOf("dinleniyor", "bakimda", "hazir_degil").forEach { assertEquals(HataTepkisi.BILGI, tepki(it)) }
        assertEquals(HataTepkisi.MESGUL, tepki("mesgul"))
        assertEquals(HataTepkisi.YAS_DOGRULAMA, tepki("yas_dogrulama"))
        assertEquals(HataTepkisi.YALNIZ_MESAJ, tepki("davet_gecersiz"))
        assertEquals(HataTepkisi.YALNIZ_MESAJ, tepki("yeni_bir_kod"))
    }

    @Test
    fun baglanti_girise_dondurmez() {
        assertEquals(HataTepkisi.BAGLANTI, tepki("baglanti_koptu"))
    }

    @Test
    fun hata_govdesi() {
        assertEquals(
            Hata("kota_doldu", "Bugünkü kullanım hakkın doldu.", "2026-11-02T00:00:00+03:00"),
            hataGovdesiCoz("""{"hata":{"kod":"kota_doldu","mesaj":"Bugünkü kullanım hakkın doldu.","yenilenme":"2026-11-02T00:00:00+03:00"}}"""),
        )
        assertEquals(BILINMEYEN_HATA, hataGovdesiCoz("<html>502</html>"))
        assertEquals(BILINMEYEN_HATA, hataGovdesiCoz(null))
    }
}
