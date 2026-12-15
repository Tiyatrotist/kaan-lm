// Sohbet arşivinin (yeni, başlık, ad, silme, gruplama, arama, aktif üretim yalıtımı) testleri.
package tr.com.tiyatrotist.kaan.mantik

import java.time.ZoneId
import java.time.ZonedDateTime
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class SohbetArsiviTest {
    private val ist = ZoneId.of("Europe/Istanbul")
    private fun an(g: Int, s: Int, d: Int) = ZonedDateTime.of(2026, 11, g, s, d, 0, 0, ist).toInstant().toEpochMilli()
    private fun sohbet(id: String, baslik: String, guncelleme: Long, sabit: Boolean = false) =
        Sohbet(id, baslik, olusturma = guncelleme, guncelleme = guncelleme, sabit = sabit)

    @Test
    fun yeni_sohbet_bos_varsa_onu_acar() {
        val a = SohbetArsivi().yeniSohbet("a", 1)
        assertEquals("a", a.aktif)
        val b = a.yeniSohbet("b", 2)
        assertEquals(1, b.sohbetler.size)
        assertEquals("a", b.aktif)
        val dolu = a.durumuGuncelle("a", 3) { it.gonder("selam", false, 1) }.yeniSohbet("c", 4)
        assertEquals(listOf("c", "a"), dolu.sohbetler.map { it.id })
        assertEquals("c", dolu.aktif)
    }

    @Test
    fun ilk_mesaj_baslik_olur() {
        val a = SohbetArsivi().yeniSohbet("a", 1).durumuGuncelle("a", 5) { it.gonder("  Merhaba dünya\nikinci satır", false, 1) }
        assertEquals("Merhaba dünya", a.sohbetler[0].baslik)
        assertEquals(5, a.sohbetler[0].guncelleme)
    }

    @Test
    fun uzun_baslik_38_ve_uc_nokta() {
        assertEquals("a".repeat(37) + "…", otomatikBaslik(SohbetDurumu().gonder("a".repeat(50), false, 1)))
        assertEquals("a".repeat(36) + "…", otomatikBaslik(SohbetDurumu().gonder("a".repeat(36) + " " + "b".repeat(20), false, 1)))
        assertEquals("a".repeat(38), otomatikBaslik(SohbetDurumu().gonder("a".repeat(38), false, 1)))
        assertEquals(YENI_SOHBET, otomatikBaslik(SohbetDurumu()))
    }

    @Test
    fun elle_ad_ezilmez() {
        val a = SohbetArsivi().yeniSohbet("a", 1).yenidenAdlandir("a", "  Benim adım ")
            .durumuGuncelle("a", 2) { it.gonder("soru", false, 1) }
        assertEquals("Benim adım", a.sohbetler[0].baslik)
        assertEquals("b".repeat(60), SohbetArsivi().yeniSohbet("a", 1).yenidenAdlandir("a", "b".repeat(80)).sohbetler[0].baslik)
    }

    @Test
    fun bos_ad_otomatige_doner() {
        val a = SohbetArsivi().yeniSohbet("a", 1).durumuGuncelle("a", 2) { it.gonder("soru", false, 1) }
            .yenidenAdlandir("a", "Ad").yenidenAdlandir("a", "   ")
        assertEquals("soru", a.sohbetler[0].baslik)
        assertEquals(false, a.sohbetler[0].elleAd)
    }

    @Test
    fun aktif_silinince_en_yeni_aktif() {
        val a = SohbetArsivi(1, "x", listOf(sohbet("x", "x", 10), sohbet("y", "y", 30, sabit = true), sohbet("z", "z", 20)))
        assertEquals("y", a.sil("x").aktif)
        assertEquals("x", a.sil("y").aktif)
        val sabitAktif = a.copy(aktif = "y")
        assertEquals("z", sabitAktif.sil("y").aktif)
    }

    @Test
    fun son_sohbet_silinince_aktif_null() {
        val a = SohbetArsivi().yeniSohbet("a", 1).sil("a")
        assertNull(a.aktif)
        assertEquals(0, a.sohbetler.size)
        assertNull(SohbetArsivi().yeniSohbet("a", 1).tumunuSil().aktif)
    }

    @Test
    fun gruplar_bugun_dun_hafta_eski() {
        val simdi = an(10, 12, 0)
        val l = listOf(
            sohbet("bugun", "b", an(10, 0, 5)),
            sohbet("dun", "d", an(9, 23, 55)),
            sohbet("hafta2", "h", an(8, 10, 0)),
            sohbet("hafta7", "h", an(3, 10, 0)),
            sohbet("eski", "e", an(2, 10, 0)),
        )
        val g = gruplar(l, simdi, ist)
        assertEquals(listOf(Grup.BUGUN, Grup.DUN, Grup.HAFTA, Grup.ESKI), g.map { it.first })
        assertEquals(listOf("bugun"), g[0].second.map { it.id })
        assertEquals(listOf("dun"), g[1].second.map { it.id })
        assertEquals(listOf("hafta2", "hafta7"), g[2].second.map { it.id })
        assertEquals(listOf("eski"), g[3].second.map { it.id })
    }

    @Test
    fun sabitler_ayri_grupta_ve_basta() {
        val simdi = an(10, 12, 0)
        val g = gruplar(listOf(sohbet("n", "n", an(10, 11, 0)), sohbet("s", "s", an(1, 1, 0), sabit = true)), simdi, ist)
        assertEquals(listOf(Grup.SABIT, Grup.BUGUN), g.map { it.first })
        assertEquals(listOf("s"), g[0].second.map { it.id })
        assertEquals(listOf("n"), g[1].second.map { it.id })
    }

    @Test
    fun ara_turkce_buyuk_kucuk() {
        val l = listOf(sohbet("1", "ışık hızı", 1), sohbet("2", "İstanbul gezisi", 2), sohbet("3", "diğer", 3))
        assertEquals(listOf("1"), l.ara("IŞIK").map { it.id })
        assertEquals(listOf("2", "3"), l.ara("i").map { it.id })
        assertEquals(listOf("1"), l.ara("I").map { it.id })
        assertEquals(listOf("2"), l.ara("İSTANBUL").map { it.id })
        assertEquals(3, l.ara("").size)
    }

    @Test
    fun olaylar_yalniz_aktif_uretime() {
        val a = SohbetArsivi().yeniSohbet("A", 1).durumuGuncelle("A", 2) { it.gonder("soru", false, 1) }
            .let { it.copy(sohbetler = it.sohbetler + sohbet("B", "b", 3)) }
            .durumuGuncelle("B", 3) { it.gonder("soru b", false, 1) }
        val ab = a.durumuGuncelle("B", 9) { it.olay(AkisOlayi.Parca("x")) }
        assertEquals(a.sohbetler.first { it.id == "A" }, ab.sohbetler.first { it.id == "A" })
        assertEquals("x", ab.sohbetler.first { it.id == "B" }.durum.mesajlar.last().metin)
        val aa = a.durumuGuncelle("A", 9) { it.olay(AkisOlayi.Parca("y")) }
        assertEquals("y", aa.sohbetler.first { it.id == "A" }.durum.mesajlar.last().metin)
        assertEquals(a.sohbetler.first { it.id == "B" }, aa.sohbetler.first { it.id == "B" })
        // üretmeyen sohbete olay hiçbir şeyi değiştirmez
        val bos = SohbetArsivi().yeniSohbet("A", 1)
        assertEquals(bos, bos.durumuGuncelle("A", 9) { it.olay(AkisOlayi.Parca("z")) })
    }

    @Test
    fun arsiv_json_gidis_donus() {
        val a = SohbetArsivi().yeniSohbet("A", 1).durumuGuncelle("A", 2) { it.gonder("soru", true, 1) }
            .let { it.copy(sohbetler = it.sohbetler + sohbet("B", "b", 3, sabit = true)) }
        assertEquals(2, a.sohbetler.size)
        assertEquals(a, KaanJson.decodeFromString(SohbetArsivi.serializer(), KaanJson.encodeToString(SohbetArsivi.serializer(), a)))
    }

    @Test
    fun eski_alanlar_eksik_cozulur() {
        assertEquals(SohbetArsivi(), KaanJson.decodeFromString(SohbetArsivi.serializer(), "{}"))
        val s = KaanJson.decodeFromString(Sohbet.serializer(), """{"id":"x","olusturma":1,"guncelleme":2}""")
        assertEquals(Sohbet("x", olusturma = 1, guncelleme = 2), s)
        assertEquals(YENI_SOHBET, s.baslik)
    }

    @Test
    fun sallanan_aktif_onarilir() {
        val l = listOf(sohbet("x", "x", 10), sohbet("y", "y", 30), sohbet("z", "z", 20))
        assertEquals("y", SohbetArsivi(1, "yok", l).onar().aktif)
        assertEquals("z", SohbetArsivi(1, "z", l).onar().aktif)
        assertNull(SohbetArsivi(1, "yok").onar().aktif)
    }

    @Test
    fun eski_sohbet_tasinir() {
        val eski = SohbetDurumu().gonder("ilk soru", false, 1).olay(AkisOlayi.Bitti(null, null, null, null)).gonder("ikinci", false, 3)
        val a = eskiDurumdanArsiv(eski, "x", 9)
        assertEquals(1, a.sohbetler.size)
        assertEquals("x", a.aktif)
        assertEquals(eski.mesajlar, a.sohbetler[0].durum.mesajlar)
        assertEquals("ilk soru", a.sohbetler[0].baslik)
        assertEquals(9, a.sohbetler[0].guncelleme)
    }

    @Test
    fun bos_eski_durum_bos_arsiv() {
        assertEquals(SohbetArsivi(), eskiDurumdanArsiv(SohbetDurumu(), "x", 9))
    }

    @Test
    fun bozuk_eski_dosya() {
        // Mantık düzeyi: çağıran bozuk dosya için boş durum verir.
        assertNull(eskiDurumdanArsiv(SohbetDurumu(), "x", 9).aktif)
    }
}
