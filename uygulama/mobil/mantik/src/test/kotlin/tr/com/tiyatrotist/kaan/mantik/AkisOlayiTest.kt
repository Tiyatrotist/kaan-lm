// Akış olayı çözücünün (olayCoz) testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class AkisOlayiTest {
    @Test
    fun kaynaklar() = assertEquals(
        AkisOlayi.Kaynaklar(listOf(Kaynak("Fotosentez", "Vikipedi"))),
        olayCoz("""{"kaynaklar":[{"baslik":"Fotosentez","metin":"uzun alıntı","kaynak":"Vikipedi"}]}"""),
    )

    @Test
    fun sira() = assertEquals(AkisOlayi.Sira(2), olayCoz("""{"sira":2}"""))

    @Test
    fun parca() = assertEquals(AkisOlayi.Parca(" ışık"), olayCoz("""{"parca":" ışık"}"""))

    @Test
    fun bitti_bilinmeyen_alanlarla() = assertEquals(
        AkisOlayi.Bitti("dur", "yeni_tur", "bilgi", null),
        olayCoz("""{"bitti":true,"token_sayisi":40,"sure_ms":5100,"bitis_nedeni":"dur","tur":"yeni_tur","niyet":"bilgi","gorevli":null,"model":"v0.3.3","gelecek":1}"""),
    )

    @Test
    fun akis_ici_hata() = assertEquals(
        AkisOlayi.HataOlayi(Hata("mesgul", "Kaan şu an çok yoğun.")),
        olayCoz("""{"hata":{"kod":"mesgul","mesaj":"Kaan şu an çok yoğun."}}"""),
    )

    @Test
    fun taninmayan() {
        assertNull(olayCoz("""{"baska":1}"""))
        assertNull(olayCoz("bozuk{"))
    }

    @Test
    fun nesne_olmayan_ve_yanlis_tip() {
        assertNull(olayCoz("[1,2]"))
        assertNull(olayCoz("5"))
        assertNull(olayCoz("""{"sira":{"x":1}}"""))
        assertNull(olayCoz("""{"parca":5}"""))
        assertNull(olayCoz("""{"kaynaklar":"yok"}"""))
    }

    @Test
    fun bitti_true_degilse_uretilmez() {
        assertNull(olayCoz("""{"bitti":false}"""))
        assertEquals(AkisOlayi.Parca("a"), olayCoz("""{"bitti":false,"parca":"a"}"""))
    }

    @Test
    fun oncelik_sirasi() {
        assertEquals(AkisOlayi.Sira(1), olayCoz("""{"sira":1,"bitti":true,"parca":"a"}"""))
        assertEquals(AkisOlayi.Bitti(null, null, null, null), olayCoz("""{"bitti":true,"parca":"a"}"""))
    }
}
