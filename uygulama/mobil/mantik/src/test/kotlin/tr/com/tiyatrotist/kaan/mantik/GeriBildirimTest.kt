// Geri bildirim (paylaşım) isteğinin kurulumu, sınırları ve JSON biçiminin testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class GeriBildirimTest {
    private fun k(id: Long, m: String) = SohbetMesaji(id, "kullanici", m)
    private fun a(id: Long, m: String, durum: MesajDurumu = MesajDurumu.TAMAM) = SohbetMesaji(id, "asistan", m, durum = durum)
    private fun istek(d: SohbetDurumu, id: Long, puan: Int? = 1, onay: Boolean = false) = paylasimIstegi(d, id, puan, "kaan-1", onay)

    @Test
    fun paylasim_baglam_en_cok_6() {
        val mesajlar = (1L..10L).map { if (it % 2 == 1L) k(it, "s$it") else a(it, "c$it") } + listOf(k(11, "son soru"), a(12, "son cevap"))
        val r = istek(SohbetDurumu(mesajlar), 12)!!
        assertEquals("son soru", r.soru)
        assertEquals("son cevap", r.cevap)
        assertEquals("12", r.istemciId)
        // gerçek asistan kimliği (epoch ms) sunucunun istemci_id kalıbına uyar
        assertTrue(Regex("[A-Za-z0-9_-]{4,64}").matches(istek(SohbetDurumu(listOf(k(1762000000000 - 1, "s"), a(1762000000000, "c"))), 1762000000000)!!.istemciId))
        // sözleşme: bağlam soruyu da içerir (son öğe), cevaptan önceki en çok 6 mesaj
        assertEquals(listOf("c6", "s7", "c8", "s9", "c10", "son soru").map { it }, r.baglam.map { it.icerik })
        assertEquals("kullanici", r.baglam.last().rol)
        // hatalı ve boş mesajlar bağlama girmez
        val d = SohbetDurumu(listOf(k(1, "a"), a(2, "", MesajDurumu.HATALI), a(3, "x", MesajDurumu.HATALI), k(4, "soru"), a(5, "cevap")))
        assertEquals(listOf("a", "soru"), istek(d, 5)!!.baglam.map { it.icerik })
    }

    @Test
    fun paylasim_sinirlari() {
        val kaynaklar = (1..10).map { Kaynak("b".repeat(300) + it, "K".repeat(60)) }
        val d = SohbetDurumu(
            listOf(k(1, "u".repeat(2000)), a(2, "c".repeat(5000)).copy(kaynaklar = kaynaklar, tur = "bilgi")),
        )
        val r = istek(d, 2)!!
        assertEquals(2000, r.soru.length)
        assertEquals(4000, r.cevap.length)
        assertEquals(8, r.kaynaklar.size)
        assertEquals(200, r.kaynaklar[0].baslik.length)
        assertEquals(40, r.kaynaklar[0].kaynak.length)
        assertTrue(r.baglam.all { it.icerik.length <= 2000 })
        assertEquals("bilgi", r.tur)
        assertEquals("kaan-1", r.modelSurum)
    }

    @Test
    fun ayar_sabitlerle_kurulur() {
        val d = SohbetDurumu(listOf(k(1, "s"), a(2, "c").copy(ayar = CevapAyari(0.7f, 240, true), kaynakliIstendi = true)))
        val o = KaanJson.encodeToJsonElement(PaylasimIstegi.serializer(), istek(d, 2)!!).jsonObject["ayar"]!!.jsonObject
        assertEquals("0.7", o["sicaklik"].toString())
        assertEquals("50", o["top_k"].toString())
        assertEquals("0.95", o["top_p"].toString())
        assertEquals("1.15", o["tekrar_cezasi"].toString())
        assertEquals("240", o["en_fazla_token"].toString())
        assertEquals("true", o["kaynakli"].toString())
        assertFalse("tekrar_yasagi" in o)
        // künyesiz eski mesaj: varsayılan ayar, sıcaklık yok
        val eski = SohbetDurumu(listOf(k(1, "s"), a(2, "c")))
        val e = KaanJson.encodeToJsonElement(PaylasimIstegi.serializer(), istek(eski, 2)!!).jsonObject["ayar"]!!.jsonObject
        assertFalse("sicaklik" in e)
        assertEquals("120", e["en_fazla_token"].toString())
        assertEquals("false", e["kaynakli"].toString())
    }

    @Test
    fun bekleyen_cevap_paylasilamaz() {
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "", MesajDurumu.BEKLIYOR))), 2))
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "yarım", MesajDurumu.AKIYOR))), 2))
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "   "))), 2))
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "x", MesajDurumu.HATALI))), 2))
        assertNull(istek(SohbetDurumu(listOf(a(2, "başta asistan"))), 2))
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "c"), a(3, "iki asistan"))), 3))
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "c"))), 99)) // olmayan id
        assertNull(istek(SohbetDurumu(listOf(k(1, "s"), k(2, "c"))), 2)) // asistan değil
        assertNotNull(istek(SohbetDurumu(listOf(k(1, "s"), a(2, "c"))), 2))
    }

    @Test
    fun puan_geri_alinir() {
        assertNull(puanDegistir(1, 1))
        assertNull(puanDegistir(-1, -1))
        assertEquals(-1, puanDegistir(1, -1))
        assertEquals(1, puanDegistir(null, 1))
    }

    @Test
    fun acik_onay_yalniz_istenince() {
        val d = SohbetDurumu(listOf(k(1, "s"), a(2, "c")))
        fun json(onay: Boolean, puan: Int?) = KaanJson.encodeToString(PaylasimIstegi.serializer(), istek(d, 2, puan, onay)!!)
        assertFalse("acik_onay" in json(false, 1))
        assertTrue(""""acik_onay":true""" in json(true, 1))
        // sunucu eksik anahtarı null sayar (g.get): puan yoksa alan hiç yazılmaz
        assertFalse("kullanici_puani" in json(false, null))
        assertTrue(""""kullanici_puani":-1""" in json(false, -1))
        val o: JsonObject = KaanJson.encodeToJsonElement(PaylasimIstegi.serializer(), istek(d, 2)!!).jsonObject
        assertTrue(o["baglam"] is JsonArray)
    }

    @Test
    fun sonuc_ve_kayit_cozulur() {
        val s = KaanJson.decodeFromString<PaylasimSonucu>("""{"id":5,"kullanici_puani":null,"egitim_izni":true}""")
        assertEquals(5L, s.id)
        assertNull(s.kullaniciPuani)
        assertTrue(s.egitimIzni)
        val l = KaanJson.decodeFromString<PaylasimKaydi>("""{"id":1,"zaman":"z","istemci_id":"12","soru":"s","kullanici_puani":1,"egitim_izni":false}""")
        assertEquals("12", l.istemciId)
        assertEquals(1, l.kullaniciPuani)
        val eski = KaanJson.decodeFromString<SohbetMesaji>("""{"id":1,"rol":"asistan","metin":"x"}""")
        assertNull(eski.puan)
        assertNull(eski.paylasimId)
    }

    @Test
    fun otomatik_yalniz_onayli_ve_acikken() {
        fun ben(d: Boolean, onay: Boolean, yas: Boolean = false) = Ben(riza = Riza(d, false, onay), yas = YasBilgisi(gerekli = yas))
        assertTrue(otomatikPaylasim(ben(true, true)))
        assertFalse(otomatikPaylasim(ben(true, false))) // "Devam et" öncesi varsayılan hiçbir şey göndermez
        assertFalse(otomatikPaylasim(ben(false, true)))
        assertFalse(otomatikPaylasim(ben(true, true, yas = true)))
        assertFalse(otomatikPaylasim(null))
    }

    @Test
    fun satir_yalniz_biten_dolu_cevapta() {
        assertTrue(geriBildirimGorunur(a(2, "c"), null))
        assertFalse(geriBildirimGorunur(a(2, "c", MesajDurumu.AKIYOR), null))
        assertFalse(geriBildirimGorunur(a(2, " "), null))
        assertFalse(geriBildirimGorunur(k(1, "s"), null))
        assertFalse(geriBildirimGorunur(a(2, "c"), Ben(yas = YasBilgisi(gerekli = true))))
    }

    @Test
    fun paylasim_yazilir_ve_temizlenir() {
        val d = SohbetDurumu(listOf(k(1, "s"), a(2, "c"), k(3, "s2"), a(4, "c2")))
        val y = d.paylasimYaz(2, 1, 77)
        assertEquals(1, y.mesajlar[1].puan)
        assertEquals(77L, y.mesajlar[1].paylasimId)
        assertNull(y.mesajlar[3].paylasimId)
        assertEquals(d, y.paylasimYaz(2, null, null))
        val arsiv = SohbetArsivi(aktif = "x", sohbetler = listOf(Sohbet("x", olusturma = 0, guncelleme = 0, durum = y.paylasimYaz(4, null, 78))))
        assertNull(arsiv.paylasimlariTemizle(setOf("2")).sohbetler[0].durum.mesajlar[1].paylasimId)
        assertEquals(78L, arsiv.paylasimlariTemizle(setOf("2")).sohbetler[0].durum.mesajlar[3].paylasimId)
        assertTrue(arsiv.paylasimlariTemizle(null).sohbetler[0].durum.mesajlar.all { it.paylasimId == null })
    }

    @Test
    fun paylasim_zamani_site_bicimi() {
        val istanbul = java.time.ZoneId.of("Europe/Istanbul")
        assertEquals("3 Kas 12:00", paylasimZamani("2026-11-03T12:00:00+03:00", istanbul))
        assertEquals("3 Kas 12:00", paylasimZamani("2026-11-03T09:00:00Z", istanbul))
        assertEquals("bozuk", paylasimZamani("bozuk", istanbul))
    }
}
