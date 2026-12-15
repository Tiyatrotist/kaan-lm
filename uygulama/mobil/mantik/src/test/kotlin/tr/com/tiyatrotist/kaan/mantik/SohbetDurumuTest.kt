// Sohbet durumu geçişlerinin (gönder, olay, durdur, yenidenUret, istekMesajlari, onarım) testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class SohbetDurumuTest {
    @Test
    fun akis_sirasi() {
        var d = SohbetDurumu().gonder("Fotosentez nedir?", sesle = true, id = 1)
        assertTrue(d.uretiyor)
        d = d.olay(AkisOlayi.Kaynaklar(listOf(Kaynak("Fotosentez")))).olay(AkisOlayi.Sira(1)).olay(AkisOlayi.Sira(0))
        assertNull(d.sira)
        d = d.olay(AkisOlayi.Parca("Bitkiler")).olay(AkisOlayi.Parca(" besin üretir.")).olay(AkisOlayi.Bitti("dur", "model", "bilgi", "bilig"))
        val son = d.mesajlar.last()
        assertEquals("Bitkiler besin üretir.", son.metin)
        assertEquals(MesajDurumu.TAMAM, son.durum)
        assertEquals("bilig", son.gorevli)
        assertTrue(son.sesle)
        assertFalse(d.uretiyor)
    }

    @Test
    fun sira_sifirdan_buyukse_tutulur() =
        assertEquals(2, SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Sira(2)).sira)

    @Test
    fun kirpildi_isaretlenir() =
        assertTrue(SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Kirpildi).mesajlar.last().kirpildi)

    @Test
    fun durdur_kismi_metni_tutar() {
        val d = SohbetDurumu().gonder("Merhaba", false, 1).olay(AkisOlayi.Parca("Mer")).durdur()
        assertEquals(MesajDurumu.DURDURULDU, d.mesajlar.last().durum)
        assertEquals("Mer", d.mesajlar.last().metin)
    }

    @Test
    fun durdurulduktan_sonra_gelen_olay_etkisiz() {
        val d = SohbetDurumu().gonder("Merhaba", false, 1).olay(AkisOlayi.Parca("Mer")).durdur()
        assertEquals(d, d.olay(AkisOlayi.Parca("x")))
        assertEquals("Mer", d.olay(AkisOlayi.Parca("x")).mesajlar.last().metin)
    }

    @Test
    fun kopma() = assertEquals(
        MesajDurumu.KOPTU,
        SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.HataOlayi(KOPMA_HATASI)).mesajlar.last().durum,
    )

    @Test
    fun bos_hatali_cevap_gecmise_girmez() {
        val d = SohbetDurumu().gonder("Merhaba", false, 1).olay(AkisOlayi.HataOlayi(Hata("kota_doldu", "Doldu.")))
        assertEquals(MesajDurumu.HATALI, d.mesajlar.last().durum)
        assertEquals(listOf(Mesaj("kullanici", "Merhaba")), d.istekMesajlari())
    }

    @Test
    fun destek_sorusu_aynen_geri_gider() {
        val d = SohbetDurumu().gonder("kötü hissediyorum", false, 1).olay(AkisOlayi.Parca("Ne oldu? Ne kadar kötü?"))
            .olay(AkisOlayi.Bitti("dur", "kural", "destek", null)).gonder("biraz", false, 3)
        assertEquals(
            listOf(Mesaj("kullanici", "kötü hissediyorum"), Mesaj("asistan", "Ne oldu? Ne kadar kötü?"), Mesaj("kullanici", "biraz")),
            d.istekMesajlari(),
        )
    }

    @Test
    fun istek_son_20_ve_2000_sinir() {
        var d = SohbetDurumu()
        repeat(15) { i -> d = d.gonder("soru $i", false, i * 2L).olay(AkisOlayi.Parca("cevap $i")).olay(AkisOlayi.Bitti("dur", null, null, null)) }
        d = d.gonder("x".repeat(2500), false, 100)
        val m = d.istekMesajlari()
        assertEquals(19, m.size) // 20'nin başındaki asistan düşer
        assertEquals(2000, m.last().icerik.length)
        assertEquals("kullanici", m.last().rol)
    }

    @Test
    fun istekMesajlari_cevapsiz_kullanici_atlanir() {
        val d = SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Parca("cevap a")).olay(AkisOlayi.Bitti("dur", null, null, null))
            .gonder("b", false, 3).olay(AkisOlayi.HataOlayi(Hata("kota_doldu", "Doldu.")))
            .gonder("c", false, 5)
        assertEquals(
            listOf(Mesaj("kullanici", "a"), Mesaj("asistan", "cevap a"), Mesaj("kullanici", "c")),
            d.istekMesajlari(),
        )
    }

    @Test
    fun istekMesajlari_ilk_mesaj_asistan_olamaz() {
        var d = SohbetDurumu()
        repeat(10) { i -> d = d.gonder("soru $i", false, i * 2L).olay(AkisOlayi.Parca("cevap $i")).olay(AkisOlayi.Bitti("dur", null, null, null)) }
        d = d.gonder("yeni", false, 100)
        val m = d.istekMesajlari() // 21 mesajın son 20'si asistanla başlar; o düşer
        assertEquals(19, m.size)
        assertEquals("kullanici", m.first().rol)
        assertEquals("yeni", m.last().icerik)
    }

    @Test
    fun yenidenUret() {
        val d = SohbetDurumu().gonder("Merhaba", true, 1).olay(AkisOlayi.Parca("Selam")).olay(AkisOlayi.Bitti("dur", null, null, null))
        assertNull(SohbetDurumu().gonder("a", false, 1).yenidenUret(5))
        val y = d.yenidenUret(5)!!
        assertEquals(2, y.mesajlar.size)
        assertEquals(MesajDurumu.BEKLIYOR, y.mesajlar.last().durum)
        assertEquals(5L, y.mesajlar.last().id)
        assertTrue(y.mesajlar.last().sesle)
        assertEquals("", y.mesajlar.last().metin)
    }

    @Test
    fun yenidenUret_son_mesaj_asistan_degilse_null() {
        assertNull(SohbetDurumu().yenidenUret(5))
        val d = SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Bitti("dur", null, null, null))
        assertNull(d.copy(mesajlar = d.mesajlar.dropLast(1)).yenidenUret(5))
    }

    @Test
    fun yuklemeSonrasiOnar() {
        val d = SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Parca("ya")).yuklemeSonrasiOnar()
        assertEquals(MesajDurumu.KOPTU, d.mesajlar.last().durum)
        assertFalse(d.uretiyor)
    }

    @Test
    fun json_gidis_donus() {
        val d = SohbetDurumu().gonder("a", true, 1)
        assertEquals(d, KaanJson.decodeFromString(SohbetDurumu.serializer(), KaanJson.encodeToString(SohbetDurumu.serializer(), d)))
    }

    @Test
    fun duzenle_sonrasini_siler_ve_bekleyen_ekler() {
        var d = SohbetDurumu().gonder("ilk", true, 1).olay(AkisOlayi.Parca("a")).olay(AkisOlayi.Bitti("dur", "model", "bilgi", "bilig"))
        d = d.gonder("ikinci", true, 3).olay(AkisOlayi.Parca("b")).olay(AkisOlayi.Bitti("dur", "model", "bilgi", "bilig"))
        assertTrue(d.mesajlar.last().sesle)
        val e = d.sonSoruyuDuzenle("  ikinci düzeltildi  ", 10)!!
        assertEquals(listOf(1L, 2L, 3L, 10L), e.mesajlar.map { it.id })
        assertEquals("ikinci düzeltildi", e.mesajlar[2].metin)
        assertEquals(MesajDurumu.BEKLIYOR, e.mesajlar.last().durum)
        assertTrue(e.mesajlar.last().sesle)
        assertEquals("ilk", e.mesajlar[0].metin)
        assertTrue(e.uretiyor)
    }

    @Test
    fun uretirken_duzenlenemez() {
        assertNull(SohbetDurumu().gonder("a", false, 1).sonSoruyuDuzenle("b", 5))
        assertNull(SohbetDurumu().sonSoruyuDuzenle("b", 5))
        val bitmis = SohbetDurumu().gonder("a", false, 1).olay(AkisOlayi.Parca("x")).durdur()
        assertNull(bitmis.sonSoruyuDuzenle("   ", 5))
    }

    private fun asistan(durum: MesajDurumu, kaynakli: Boolean = false, vararg k: Kaynak, bitis: String? = null, tur: String? = null, metin: String = "x") =
        SohbetMesaji(1, "asistan", metin, kaynaklar = k.toList(), durum = durum, kaynakliIstendi = kaynakli, bitisNedeni = bitis, tur = tur)

    @Test
    fun durum_yazilari() {
        assertEquals("sıradasın · 3. sıra", durumYazisi(asistan(MesajDurumu.BEKLIYOR), 3))
        assertEquals("sıradaki sensin…", durumYazisi(asistan(MesajDurumu.BEKLIYOR), 1))
        assertEquals("kaynaklar aranıyor…", durumYazisi(asistan(MesajDurumu.BEKLIYOR, true), null))
        assertEquals("sıradaki sensin…", durumYazisi(asistan(MesajDurumu.BEKLIYOR, true), 1))
        assertEquals("yazıyor…", durumYazisi(asistan(MesajDurumu.BEKLIYOR, true, Kaynak("A")), null))
        assertEquals("yazıyor…", durumYazisi(asistan(MesajDurumu.BEKLIYOR), null))
        assertEquals("yazıyor…", durumYazisi(asistan(MesajDurumu.AKIYOR, true), 2))
        assertNull(durumYazisi(asistan(MesajDurumu.TAMAM), null))
        assertEquals("yazıyor…", durumYazisi(asistan(MesajDurumu.BEKLIYOR, true), 0))
        assertEquals("yazıyor…", durumYazisi(asistan(MesajDurumu.BEKLIYOR), -1))
    }

    @Test
    fun notlar() {
        assertEquals(
            "Cevap uzunluk sınırında kesildi. Ayarlardan cevap uzunluğunu artırabilirsiniz.",
            cevapNotu(asistan(MesajDurumu.TAMAM, bitis = "uzunluk")),
        )
        assertEquals("Bu cevapta kaynak kullanılmadı.", cevapNotu(asistan(MesajDurumu.TAMAM, true)))
        assertNull(cevapNotu(asistan(MesajDurumu.TAMAM, true, tur = "kural")))
        assertNull(cevapNotu(asistan(MesajDurumu.TAMAM, true, Kaynak("A"))))
        assertNull(cevapNotu(asistan(MesajDurumu.TAMAM)))
    }

    @Test
    fun notlar_yalniz_dolu_tamam_mesajda() {
        assertNull(cevapNotu(asistan(MesajDurumu.TAMAM, bitis = "uzunluk", metin = "  ")))
        assertNull(cevapNotu(asistan(MesajDurumu.DURDURULDU, bitis = "uzunluk")))
        assertNull(cevapNotu(asistan(MesajDurumu.HATALI, true)))
    }

    @Test
    fun not_niyet_bilgi_kaynakli_sayilir_ve_hak_kirpmasi() {
        val bilgi = asistan(MesajDurumu.TAMAM).copy(niyet = "bilgi")
        assertEquals("Bu cevapta kaynak kullanılmadı.", cevapNotu(bilgi))
        val kirpik = asistan(MesajDurumu.TAMAM, bitis = "uzunluk").copy(kirpildi = true)
        assertEquals("Bugünkü hakkın azaldığı için cevap kısa kesildi; gece yarısı yenilenir.", cevapNotu(kirpik))
    }

    private fun hatali(kod: String, metin: String = "") =
        SohbetMesaji(7, "asistan", metin, sesle = true, durum = MesajDurumu.HATALI, hata = Hata(kod, "x"))

    @Test
    fun otomatik_yeniden_deneme_kosullari() {
        assertTrue(otomatikYenidenDenenir(hatali("mesgul"), false))
        assertTrue(otomatikYenidenDenenir(hatali("hazir_degil"), false))
        assertFalse(otomatikYenidenDenenir(hatali("mesgul"), true)) // sırada beklediyse denenmez
        assertFalse(otomatikYenidenDenenir(hatali("mesgul", "yarım"), false))
        assertFalse(otomatikYenidenDenenir(hatali("kota_doldu"), false))
        assertFalse(otomatikYenidenDenenir(asistan(MesajDurumu.KOPTU), false))
        assertEquals("Kaan hazırlanıyor, birazdan tekrar denenecek", yenidenDenemeNotu("hazir_degil"))
        assertEquals("Kaan başka bir isteğe cevap veriyor, birazdan tekrar denenecek", yenidenDenemeNotu("mesgul"))
    }

    @Test
    fun ayni_mesaj_yenilenir_ve_isaretlenir() {
        val d = SohbetDurumu(listOf(SohbetMesaji(6, "kullanici", "s"), hatali("mesgul")))
        val y = d.ayniMesajiYenile(7)!!
        assertEquals(listOf(6L, 7L), y.mesajlar.map { it.id })
        assertEquals(MesajDurumu.BEKLIYOR, y.mesajlar.last().durum)
        assertNull(y.mesajlar.last().hata)
        assertTrue(y.mesajlar.last().sesle)
        assertTrue(y.uretiyor)
        assertNull(d.ayniMesajiYenile(8)) // başka mesaj
        assertNull(y.ayniMesajiYenile(7)) // artık hatalı değil
        val ayar = CevapAyari(0.4f, 60, true)
        val i = y.istegiIsaretle(ayar, true).mesajlar.last()
        assertEquals(ayar, i.ayar)
        assertTrue(i.kaynakliIstendi)
        assertEquals(SohbetDurumu(listOf(SohbetMesaji(1, "kullanici", "a"))), SohbetDurumu(listOf(SohbetMesaji(1, "kullanici", "a"))).istegiIsaretle(ayar, true))
    }
}
