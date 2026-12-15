// Hesap modelleri (/v1/ben, cihaz listesi) ve "son kullanım" metninin testleri.
package tr.com.tiyatrotist.kaan.mantik

import java.time.ZoneId
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class HesapTest {
    @Test
    fun ben_cozulur_hak_ile() {
        val y = benCoz(
            """{"kullanici":{"id":"u1","ad":"Ayşe","durum":"etkin","rol":"yonetici"},"beta_acik":true,
            "riza":{"degerlendirme":true,"egitim":false,"onaylandi":true},"yas":{"durum":"gerekli","gerekli":true},
            "token_toplam":1000,"token_kalan":400,"token_kullanilan":600,"mesaj_bugun":3,"tahmini_cevap":5,"yenilenme":"x","paylasim_sayisi":7}""",
        )
        assertEquals("Ayşe", y.ben.kullanici.ad)
        assertEquals("yonetici", y.ben.kullanici.rol)
        assertTrue(y.ben.riza.degerlendirme && y.ben.riza.onaylandi && !y.ben.riza.egitim)
        assertTrue(y.ben.yas.gerekli)
        assertEquals(7, y.ben.paylasimSayisi)
        assertEquals(400, y.hak.tokenKalan)
        assertEquals(5, y.hak.tahminiCevap)
    }

    @Test
    fun eksik_alanlar_varsayilan() {
        val y = benCoz("""{"kullanici":{"id":"u2"},"token_toplam":10,"token_kalan":10,"token_kullanilan":0}""")
        assertNull(y.ben.kullanici.ad)
        assertEquals("etkin", y.ben.kullanici.durum)
        assertEquals("kullanici", y.ben.kullanici.rol)
        assertFalse(y.ben.riza.onaylandi)
        assertFalse(y.ben.yas.gerekli)
        assertNull(y.ben.yas.durum)
        assertEquals(0, y.ben.paylasimSayisi)
        val c = KaanJson.decodeFromString<CihazListesi>("""{"cihazlar":[{"id":"a","cihaz":"Chrome","son_kullanim":5,"bu_cihaz":true,"olusturma":1}]}""")
        assertEquals(3, c.sinir)
        assertTrue(c.cihazlar.single().buCihaz)
        assertTrue(c.kodlaGiris)
        val g = KaanJson.decodeFromString<CihazListesi>("""{"sinir":5,"kodla_giris":false,"cihazlar":[]}""")
        assertFalse(g.kodlaGiris)
        assertEquals(5, g.sinir)
    }

    @Test
    fun son_kullanim_metinleri() {
        val bolge = ZoneId.of("Europe/Istanbul")
        val simdi = 1_762_000_000L // 2025-11-01 12:26 UTC (15:26 İstanbul)
        assertEquals("şimdi", sonKullanimMetni(simdi - 3599, simdi, bolge))
        assertEquals("şimdi", sonKullanimMetni(simdi + 60, simdi, bolge)) // saat farkı: negatif de şimdi
        assertEquals("bugün", sonKullanimMetni(simdi - 3600, simdi, bolge))
        assertEquals("bugün", sonKullanimMetni(simdi - 86399, simdi, bolge))
        assertEquals("dün", sonKullanimMetni(simdi - 86400, simdi, bolge))
        assertEquals("dün", sonKullanimMetni(simdi - 2 * 86400 + 1, simdi, bolge))
        assertEquals("30 Ekim", sonKullanimMetni(simdi - 2 * 86400, simdi, bolge))
        assertEquals("1 Ocak", sonKullanimMetni(1_735_689_600L, simdi, bolge)) // 2025-01-01 03:00 İstanbul
        assertEquals("31 Aralık", sonKullanimMetni(1_735_689_600L, simdi, ZoneId.of("UTC-05:00")))
    }
}
