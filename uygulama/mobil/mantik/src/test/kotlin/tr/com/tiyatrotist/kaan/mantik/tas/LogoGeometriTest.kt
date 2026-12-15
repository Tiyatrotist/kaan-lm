// Logo geometrisi, K kol açıları ve harf giriş eğrisi testleri.
package tr.com.tiyatrotist.kaan.mantik.tas

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class LogoGeometriTest {
    private fun yakin(beklenen: Float, gercek: Float, tol: Float = 1e-3f) =
        assertTrue(kotlin.math.abs(beklenen - gercek) <= tol, "beklenen $beklenen, gerçek $gercek")

    @Test
    fun bekle_kollar_kapali() {
        assertEquals(0f to 0f, kKolAcilari(KDurumu.BEKLE, 12345))
    }

    @Test
    fun dusun_yarim_periyotta_en_acik() {
        val (ust, alt) = kKolAcilari(KDurumu.DUSUN, 800)
        yakin(-12f, ust); yakin(12f, alt)
    }

    @Test
    fun yaz_yarim_periyotta_en_acik() {
        val (ust, alt) = kKolAcilari(KDurumu.YAZ, 400)
        yakin(-15f, ust); yakin(15f, alt)
    }

    @Test
    fun hata_sabit() {
        assertEquals(-16f to 16f, kKolAcilari(KDurumu.HATA, 0))
        assertEquals(-16f to 16f, kKolAcilari(KDurumu.HATA, 999))
    }

    @Test
    fun harf_girisi_bitince_tam() {
        for (i in 0..3) {
            val g = harfGirisi(i, 950L + 110L * i)
            yakin(0f, g.yOfset); yakin(1f, g.olcek); yakin(1f, g.alfa)
        }
    }

    @Test
    fun ilk_harf_basta_gorunmez() {
        assertEquals(0f, harfGirisi(0, 0).alfa)
    }

    @Test
    fun giris_egrisi_uclari() {
        yakin(0f, girisEgrisi(0f), 1e-6f)
        yakin(1f, girisEgrisi(1f), 1e-6f)
        assertTrue(girisEgrisi(0.7f) > 1f, "geri-yay hedefi aşmalı")
    }

    @Test
    fun n_cokgeninin_sinirlari() {
        val n = LogoGeometri.harfler()[3].dolgu.single().noktalar
        yakin(0f, n.minOf { it.x }, 0.5f); yakin(70f, n.maxOf { it.x }, 0.5f)
        yakin(38f, n.minOf { it.y }, 0.5f); yakin(100f, n.maxOf { it.y }, 0.5f)
    }

    @Test
    fun k_kollari_pivot_cevresinde_doner_ve_dinlenmede_degismez() {
        val duz = LogoGeometri.kCokgenleri(0f, 0f)
        val acik = LogoGeometri.kCokgenleri(-16f, 16f)
        assertEquals(3, duz.size)
        assertEquals(duz[0], acik[0]) // gövde dönmez
        // pivot (24,62) üstündeki bir nokta kımıldamaz; kol ucu kımıldar
        assertTrue(duz[1].noktalar[0] != acik[1].noktalar[0])
        val p = LogoGeometri.kolPivotu
        val r = { c: Cokgen -> c.noktalar.maxOf { kotlin.math.hypot(it.x - p.x, it.y - p.y) } }
        yakin(r(duz[1]), r(acik[1]), 1e-2f)
    }

    @Test
    fun a_harfinde_elmas_delik_vardir() {
        val h = LogoGeometri.harfler()
        assertEquals(4, h.size)
        assertEquals(1, h[1].delik.size)
        assertTrue(h[0].delik.isEmpty() && h[3].delik.isEmpty())
    }
}
