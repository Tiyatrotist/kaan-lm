// API modellerinin JSON okuma/yazma davranışının testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class ApiModelleriTest {
    @Test
    fun hak_ust_duzeyden_okunur() { // /v1/ben gövdesi: kullanici + riza + yas + hak alanları yan yana
        val h = KaanJson.decodeFromString(
            HakBilgisi.serializer(),
            """{"kullanici":{"id":"k_1"},"token_toplam":6000,"token_kalan":4500,
            "token_kullanilan":1500,"mesaj_bugun":9,"tahmini_cevap":30,"yenilenme":"2026-11-02T00:00:00+03:00","riza":{}}""",
        )
        assertEquals(4500, h.tokenKalan)
    }

    private fun istekJson(i: SohbetIstegi) = KaanJson.encodeToString(SohbetIstegi.serializer(), i)
    private val selam = listOf(Mesaj("kullanici", "Merhaba"))

    @Test
    fun istek_govdesi_sitedeki_alanlar() {
        val j = istekJson(SohbetIstegi(selam))
        assertEquals(
            """{"mesajlar":[{"rol":"kullanici","icerik":"Merhaba"}],"akis":true,"top_k":50,"top_p":0.95,""" +
                """"tekrar_cezasi":1.15,"en_fazla_token":120}""",
            j,
        )
        assertFalse("sicaklik" in j || "kaynakli" in j || "\"model\"" in j)
        // görünmez anahtar açık olsa da gönderilmez; görünür+açıkken true
        assertFalse("kaynakli" in istekJson(istekKur(selam, CevapAyari(kaynakli = true), kaynakliGorunur = false)))
        assertFalse("kaynakli" in istekJson(istekKur(selam, CevapAyari(kaynakli = false), kaynakliGorunur = true)))
        val k = istekJson(istekKur(selam, CevapAyari(sicaklik = 0.7f, enFazlaToken = 60, kaynakli = true), true))
        assertTrue("\"kaynakli\":true" in k && "\"sicaklik\":0.7" in k && "\"en_fazla_token\":60" in k)
    }

    @Test
    fun model_ozellikleri_cozulur() {
        val m = KaanJson.decodeFromString(
            ModelBilgisi.serializer(),
            """{"ad":"Kaan","surum":"1","parametre_sayisi":12345678,"baglam_uzunlugu":512,"onerilen":{"sicaklik":0.7},
            "ozellikler":{"kaynakli":true,"niyet_yonlendirici":false,"tekrar_yasagi":true},"yeni":1}""",
        )
        assertEquals(12345678L, m.parametreSayisi)
        assertEquals(512, m.baglamUzunlugu)
        assertEquals(0.7f, m.onerilen.sicaklik)
        assertTrue(m.ozellikler.tekrarYasagi && m.kaynakAnahtariGorunur())
        val e = KaanJson.decodeFromString(ModelBilgisi.serializer(), """{"ad":"Kaan"}""")
        assertFalse(e.kaynakAnahtariGorunur())
        assertEquals(null, e.onerilen.sicaklik)
        val y = KaanJson.decodeFromString(ModelBilgisi.serializer(), """{"ozellikler":{"kaynakli":true,"niyet_yonlendirici":true}}""")
        assertFalse(y.kaynakAnahtariGorunur())
        assertEquals(75L, KaanJson.decodeFromString(Saglik.serializer(), """{"durum":"hazir","calisma_sn":75}""").calismaSn)
    }

    @Test
    fun calisma_suresi_metni() { // sitedeki sureYaz (ayarlar.js) ile aynı
        assertEquals("1 dk", calismaSuresiMetni(75))
        assertEquals("1 dk", calismaSuresiMetni(60))
        assertEquals("59 sn", calismaSuresiMetni(59))
        assertEquals("1 sa 6 dk", calismaSuresiMetni(3960))
        assertEquals("1 gün 0 sa", calismaSuresiMetni(86400))
        assertEquals("2 gün 7 sa", calismaSuresiMetni(200000))
    }
}
