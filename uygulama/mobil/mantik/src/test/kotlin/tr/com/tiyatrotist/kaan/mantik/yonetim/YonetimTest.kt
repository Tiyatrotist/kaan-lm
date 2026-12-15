// Yönetim modelleri (sunucu yanıt biçimleri) ve yardımcıları: etiketler, göreli zaman, kayıt sonrası seçim, kart eylemleri.
package tr.com.tiyatrotist.kaan.mantik.yonetim

import tr.com.tiyatrotist.kaan.mantik.KaanJson
import java.time.ZoneId
import java.time.ZonedDateTime
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class YonetimTest {
    private val ist = ZoneId.of("Europe/Istanbul")
    private val simdi = ZonedDateTime.of(2026, 11, 3, 12, 0, 0, 0, ist).toEpochSecond()

    private fun kayit(id: Long, durum: String = "yeni") = DegerlendirmeKaydi(id = id, zaman = "2026-11-03T10:00:00+03:00", soru = "s$id", cevap = "c$id", durum = durum)

    @Test
    fun degerlendirme_listesi_cozulur() {
        val json = """{"kayitlar":[{"id":7,"zaman":"2026-11-03T10:15:00+03:00","kullanici_ozeti":"ab12cd","istemci_id":"x1",
          "model_surum":"v0.3.2","ayar":{"sicaklik":0.7,"top_k":50,"kaynakli":true,"bilinmeyen":1},
          "baglam":[{"rol":"kullanici","icerik":"selam"},{"rol":"asistan","icerik":"merhaba"},{"rol":"kullanici","icerik":"nasılsın"}],
          "soru":"nasılsın","cevap":"iyiyim","tur":null,"kaynaklar":[{"baslik":"Ankara","kaynak":"Vikipedi"}],
          "kullanici_puani":-1,"egitim_izni":true,"durum":"degerlendirildi","dogruluk":1,"dogallik":4,
          "hata_etiketleri":["uydurma","tekrar"],"ideal_cevap":"iyiyim, sen?","not":"kısa","degerlendiren":"kurucu",
          "degerlendirme_zamani":"2026-11-03T11:00:00+03:00","senaryo_kategori":"gunluk","senaryo_notu":"sıcak olsun",
          "otomatik":{"dongu":false,"tekrar_3gram":0.125},"kullanici_id":"u1","kullanici_ad":"Ayşe"},
          {"id":6,"zaman":"z","soru":"q","cevap":"a","durum":"yeni","egitim_izni":false,"otomatik":{},"kullanici_id":null,"kullanici_ad":null}],
          "toplam":42,"secenekler":{"surumler":["v0.3.2","v0.3"],"turler":["-","model"],"etiketler":["uydurma"],"senaryo_kategorileri":["gunluk"]}}"""
        val l = KaanJson.decodeFromString<DegerlendirmeListesi>(json)
        assertEquals(42, l.toplam)
        assertEquals(listOf("v0.3.2", "v0.3"), l.secenekler.surumler)
        assertEquals(listOf("-", "model"), l.secenekler.turler)
        val k = l.kayitlar[0]
        assertEquals(7L, k.id)
        assertEquals(-1, k.kullaniciPuani)
        assertEquals(1, k.dogruluk)
        assertEquals("kısa", k.notu)
        assertEquals(true, k.ayar.kaynakli)
        assertEquals(0.7, k.ayar.sicaklik)
        assertEquals(3, k.baglam.size)
        assertEquals(listOf("uydurma", "tekrar"), k.hataEtiketleri)
        assertEquals("Ankara", k.kaynaklar[0].baslik)
        assertEquals(0.125, k.otomatik.tekrar3gram)
        assertEquals("Ayşe", k.kullaniciAd)
        val bos = l.kayitlar[1]
        assertNull(bos.otomatik.dongu) // otomatik {} olabilir
        assertNull(bos.otomatik.tekrar3gram)
        assertNull(bos.kullaniciId)
        assertNull(bos.dogruluk)
        assertTrue(bos.hataEtiketleri.isEmpty())
    }

    @Test
    fun degerlendirme_istegi_butun_alanlari_yazar() {
        val g = DegerlendirmeIstegi("degerlendirildi", 2, null, listOf("tekrar"), null, "not", "gunluk", null).govde()
        assertTrue(g.contains("\"durum\":\"degerlendirildi\""))
        assertTrue(g.contains("\"dogruluk\":2"))
        assertTrue(g.contains("\"dogallik\":null"))
        assertTrue(g.contains("\"hata_etiketleri\":[\"tekrar\"]"))
        assertTrue(g.contains("\"ideal_cevap\":null"))
        assertTrue(g.contains("\"not\":\"not\""))
        assertTrue(g.contains("\"senaryo_kategori\":\"gunluk\""))
        assertTrue(g.contains("\"senaryo_notu\":null"))
    }

    @Test
    fun degerlendirme_istegi_metinleri_kirpar_bosu_null_yapar() {
        val g = DegerlendirmeIstegi("atlandi", idealCevap = "  merhaba \n", notu = "   ", senaryoNotu = "").govde()
        assertTrue(g.contains("\"ideal_cevap\":\"merhaba\""))
        assertTrue(g.contains("\"not\":null"))
        assertTrue(g.contains("\"senaryo_notu\":null"))
    }

    @Test
    fun ozet_yaniti_cozulur() {
        val json = """{"surumler":[{"surum":"v0.3.2","toplam":10,"degerlendirilen":6,"bekleyen":4,"dogru":3,"kismen":2,"yanlis":1,
          "degerlendirilemez":0,"dogallik_ort":3.5,"begeni":2,"begenmeme":1,"ideal":4,"egitim_izinli":5,"oran":0.6667,
          "turler":[{"tur":"-","toplam":10,"degerlendirilen":6,"bekleyen":4,"dogru":3,"kismen":2,"yanlis":1,"degerlendirilemez":0,
          "dogallik_ort":null,"begeni":0,"begenmeme":0,"ideal":0,"egitim_izinli":0,"oran":null}]}],
          "etiketler":{"uydurma":3,"tekrar":0},"formul":"(doğru + 0,5 × kısmen) / (doğru + kısmen + yanlış); 9 hariç"}"""
        val o = KaanJson.decodeFromString<OzetYaniti>(json)
        val s = o.surumler.single()
        assertEquals("v0.3.2", s.surum)
        assertEquals(0.6667, s.oran)
        assertEquals(3.5, s.dogallikOrt)
        assertEquals(4, s.bekleyen)
        assertEquals("-", s.turler.single().tur)
        assertNull(s.turler.single().oran)
        assertEquals(3, o.etiketler["uydurma"])
        assertTrue(o.formul.startsWith("(doğru"))
    }

    @Test
    fun olcum_yaniti_cozulur() {
        val json = """{"test":[{"dosya":"a.json","etiket":"yasakli_v0.3.2","model":"kaan-kucuk-v0.3.2","surum":"v0.3.2","kosu_sayisi":3,
          "ek_ayar":{"tekrar_yasagi":3},"ozet":{"dongu_orani":0.0,"ort_token":11.5},"kategori_dongu":{"duygu":0},
          "aciklama":"birleşik","tarih":"2026-11-02T10:00","birlesik":true},
          {"dosya":"b.json","etiket":"b","model":"m","surum":"?","kosu_sayisi":1,"ek_ayar":{},"ozet":{},"kategori_dongu":{},"tarih":"t","birlesik":false}],
          "gercek":[{"surum":"v0.3.2","cevap_sayisi":12,"ozet":{"dongu_orani":0.1,"tekrar_3gram":0.05}},{"surum":"?","cevap_sayisi":1,"ozet":null}],
          "olcu_modulu":true,"kategoriler":["duygu"],"aciklama":{"dongu_orani":"Döngüye giren cevap oranı (düşük iyi)"}}"""
        val o = KaanJson.decodeFromString<OlcumYaniti>(json)
        assertEquals(2, o.test.size)
        assertTrue(o.test[0].birlesik)
        assertEquals(3, o.test[0].kosuSayisi)
        assertEquals(11.5, olcuDegeri(o.test[0].ozet, "ort_token"))
        assertNull(olcuDegeri(o.test[0].ozet, "yok"))
        assertFalse(o.test[1].birlesik)
        assertEquals(12, o.gercek[0].cevapSayisi)
        assertEquals(0.05, olcuDegeri(o.gercek[0].ozet, "tekrar_3gram"))
        assertNull(o.gercek[1].ozet)
        assertTrue(o.olcuModulu)
    }

    @Test
    fun kullanicilar_yaniti_cozulur() {
        val json = """{"kullanicilar":[{"id":"u1","ad":"Ayşe","rol":"yonetici","durum":"etkin","ben":true,"olusturma":1760000000,
          "son_gorulme":1762000000,"kodla_giris":true,"cihaz":2,
          "hak":{"token_toplam":8000,"token_kalan":7000,"token_kullanilan":1000,"mesaj_bugun":5,"tahmini_cevap":50,"yenilenme":"2026-11-04T00:00:00+03:00"},
          "ozel_hak":false,"son7":[{"gun":"2026-11-03","token":120,"mesaj":2}],"toplam_mesaj":30,"toplam_token":4000,
          "riza":{"degerlendirme":true,"egitim":false,"onaylandi":true},"paylasim":3,"degerlendirilen":2,"begeni":1,"begenmeme":0,
          "kaan_dogruluk":0.75,"puan_uyumu":null,"puan_ornek":0},
          {"id":"u2","ad":null,"rol":"kullanici","durum":"askida","ben":false,"olusturma":1,"son_gorulme":null,"kodla_giris":false,"cihaz":0,
          "hak":{"token_toplam":100,"token_kalan":100,"token_kullanilan":0},"ozel_hak":true,"son7":[],"toplam_mesaj":0,"toplam_token":0,
          "riza":{"degerlendirme":false,"egitim":false,"onaylandi":false},"paylasim":0,"degerlendirilen":0,"begeni":0,"begenmeme":0,
          "kaan_dogruluk":null,"puan_uyumu":null,"puan_ornek":0}],
          "davetler":[{"kod_ozet":"abc123","notu":null,"kalan":1,"token_gunluk":null,"rol":null,"olusturma":1762000000,"son_kullanim":null}],
          "gunler":["2026-11-03"],"varsayilan_token":8000,"beta_acik":true}"""
        val y = KaanJson.decodeFromString<KullanicilarYaniti>(json)
        assertEquals(2, y.kullanicilar.size)
        val u = y.kullanicilar[0]
        assertTrue(u.ben)
        assertEquals(7000, u.hak.tokenKalan)
        assertEquals(120, u.son7[0].token)
        assertEquals(0.75, u.kaanDogruluk)
        assertNull(u.puanUyumu)
        assertTrue(u.riza.onaylandi)
        assertNull(y.kullanicilar[1].ad)
        assertNull(y.kullanicilar[1].sonGorulme)
        assertTrue(y.kullanicilar[1].ozelHak)
        assertEquals("abc123", y.davetler[0].kodOzet)
        assertNull(y.davetler[0].tokenGunluk)
        assertEquals(8000, y.varsayilanToken)
        assertTrue(y.betaAcik)
        assertEquals(listOf("2026-11-03"), y.gunler)
    }

    @Test
    fun basvurular_yaniti_cozulur() {
        val json = """{"basvurular":[{"id":"b1","ad":"Can","eposta":"can@alan.com","neden":null,"durum":"onaylandi","olusturma":1762000000,
          "dogrulama":1762000100,"karar":1762000200,"davet_kullanildi":0},
          {"id":"b2","ad":null,"eposta":"x@y.com","neden":"merak","durum":"bekliyor","olusturma":1762000300,"dogrulama":1762000400,"karar":null,"davet_kullanildi":null},
          {"id":"b3","ad":"Su","eposta":"s@y.com","neden":null,"durum":"onaylandi","olusturma":1,"dogrulama":null,"karar":2,"davet_kullanildi":1}],
          "sayilar":{"bekliyor":1,"dogrulanmadi":0,"onaylandi":2,"reddedildi":0},
          "kontenjan":{"sinir":20,"etkin":5,"acik_davet":1,"dolu":6,"bugun_onay":1},"posta_bugun":2,"posta_siniri":50,"posta_hazir":true}"""
        val y = KaanJson.decodeFromString<BasvurularYaniti>(json)
        assertEquals(3, y.basvurular.size)
        assertEquals(false, y.basvurular[0].davetKullanildiMi)
        assertNull(y.basvurular[1].davetKullanildiMi)
        assertEquals(true, y.basvurular[2].davetKullanildiMi)
        assertNull(y.basvurular[1].karar)
        assertEquals(1, y.sayilar["bekliyor"])
        assertEquals(6, y.kontenjan.dolu)
        assertEquals(20, y.kontenjan.sinir)
        assertEquals(50, y.postaSiniri)
        assertTrue(y.postaHazir)
    }

    @Test
    fun goreli_zaman() {
        assertEquals("hiç", goreliZaman(null, simdi, ist))
        assertEquals("hiç", goreliZaman(0, simdi, ist))
        assertEquals("şimdi", goreliZaman(simdi - 119, simdi, ist))
        assertEquals("2 dk önce", goreliZaman(simdi - 120, simdi, ist))
        assertEquals("50 dk önce", goreliZaman(simdi - 3000, simdi, ist))
        assertEquals("2 sa önce", goreliZaman(simdi - 7200, simdi, ist))
        assertEquals("1 Kas", goreliZaman(simdi - 2 * 86400, simdi, ist))
        assertEquals("31 Eki", goreliZaman(simdi - 3 * 86400, simdi, ist))
    }

    @Test
    fun dogruluksuz_degerlendirilemez() {
        val i = DegerlendirmeIstegi(durum = "degerlendirildi", dogruluk = null)
        assertEquals("Önce doğruluğu seç.", degerlendirmeDenetle(i))
        assertNull(degerlendirmeDenetle(i.copy(dogruluk = 9)))
    }

    @Test
    fun atla_dogruluk_istemez() {
        assertNull(degerlendirmeDenetle(DegerlendirmeIstegi(durum = "atlandi")))
        assertNull(degerlendirmeDenetle(DegerlendirmeIstegi(durum = "yeni")))
    }

    @Test
    fun kayit_sonrasi_yerinde() {
        val liste = listOf(kayit(3), kayit(2), kayit(1))
        val guncel = kayit(2, "degerlendirildi")
        val (yeni, secili) = kaydedildiktenSonra(liste, 1, guncel, "hepsi")
        assertEquals(guncel, yeni[1])
        assertEquals(3, yeni.size)
        assertEquals(2, secili) // sonraki
        // süzgeç aynı durumdaysa da yerinde kalır; sonuncuda kendisinde kalır
        val (y2, s2) = kaydedildiktenSonra(listOf(kayit(5, "atlandi"), kayit(4, "atlandi")), 1, kayit(4, "atlandi"), "atlandi")
        assertEquals(2, y2.size)
        assertEquals(1, s2)
    }

    @Test
    fun kayit_sonrasi_listeden_cikar() {
        val liste = listOf(kayit(3), kayit(2), kayit(1))
        val guncel = kayit(2, "degerlendirildi")
        val (yeni, secili) = kaydedildiktenSonra(liste, 1, guncel, "yeni")
        assertEquals(listOf(3L, 1L), yeni.map { it.id })
        assertEquals(1, secili) // aynı sıra = sıradaki kayıt
        val (y2, s2) = kaydedildiktenSonra(liste, 2, kayit(1, "atlandi"), "yeni")
        assertEquals(listOf(3L, 2L), y2.map { it.id })
        assertEquals(1, s2) // sonuncuydu: önceki
    }

    @Test
    fun son_kayit_sonrasi_null() {
        val (yeni, secili) = kaydedildiktenSonra(listOf(kayit(1)), 0, kayit(1, "degerlendirildi"), "yeni")
        assertTrue(yeni.isEmpty())
        assertNull(secili)
    }

    private fun kullanici(ben: Boolean, durum: String = "etkin") = YonetimKullanici(id = "u", rol = "kullanici", durum = durum, ben = ben, olusturma = 1)

    @Test
    fun kendi_kartinda_tehlikeli_is_yok() {
        assertEquals(setOf(KartEylemi.HAK), kartEylemleri(kullanici(ben = true)))
        assertEquals(setOf(KartEylemi.HAK, KartEylemi.ASKIYA_AL, KartEylemi.ROL, KartEylemi.SIL), kartEylemleri(kullanici(false)))
        assertEquals(setOf(KartEylemi.HAK, KartEylemi.ETKINLESTIR, KartEylemi.ROL, KartEylemi.SIL), kartEylemleri(kullanici(false, "askida")))
    }

    @Test
    fun hak_null_varsayilana_doner() {
        assertTrue(KullaniciDegisikligi.hak(null).govde().contains("\"token_gunluk\":null"))
        assertEquals("{\"token_gunluk\":500}", KullaniciDegisikligi.hak(500).govde())
        // yalnız verilen anahtarlar gider
        assertEquals("{\"durum\":\"askida\"}", KullaniciDegisikligi.durum("askida").govde())
        assertEquals("{\"rol\":\"yonetici\"}", KullaniciDegisikligi.rol("yonetici").govde())
    }

    @Test
    fun davet_istegi_yazilir() {
        val g = KaanJson.encodeToString(DavetIstegi.serializer(), DavetIstegi(kullanim = 3, notu = "abim", yonetici = true))
        assertTrue(g.contains("\"adet\":1"))
        assertTrue(g.contains("\"kullanim\":3"))
        assertTrue(g.contains("\"notu\":\"abim\""))
        assertTrue(g.contains("\"yonetici\":true"))
        assertFalse(g.contains("token_gunluk"))
    }

    @Test
    fun davet_baglantisi() {
        assertEquals("https://kaan.tiyatrotist.com.tr/?davet=KAAN-ABCD-EFGH", davetBaglantisi("KAAN-ABCD-EFGH"))
    }

    @Test
    fun oran_metni() {
        assertEquals("—", oranMetni(null))
        assertEquals("%67", oranMetni(0.6667))
        assertEquals("%50", oranMetni(0.5))
        assertEquals("%0", oranMetni(0.0))
    }

    @Test
    fun etiket_eslemeleri() {
        assertEquals("Bekliyor", DURUM_ETIKETI["yeni"])
        assertEquals("Kaynaksız", turAdi(null))
        assertEquals("Kaynaksız", turAdi("-"))
        assertEquals("Kaynak cümlesi", turAdi("kaynak_cumlesi"))
        assertEquals("zzz", turAdi("zzz"))
        assertEquals("Değerlendirilemez", DOGRULUK[9])
        assertEquals(9, HATA_ETIKETLERI.size)
        assertEquals(10, SENARYO_KATEGORILERI.size)
        assertEquals("Kaynak yokken cevapladı", HATA_ETIKETLERI["kaynak_yok_ama_cevapladi"])
        assertEquals("onay bekliyor", BASVURU_DURUMU["bekliyor"])
    }

    @Test
    fun sayi_alani() {
        assertEquals(null to true, sayiAlani("  ", 0))
        assertEquals(0 to true, sayiAlani("0", 0))
        assertEquals(null to false, sayiAlani("0", 1))
        assertEquals(1_000_000 to true, sayiAlani("1000000", 0))
        assertEquals(null to false, sayiAlani("1000001", 0))
        assertEquals(null to false, sayiAlani("99999999999", 0))
        assertEquals(null to false, sayiAlani("12a", 0))
        assertEquals(99 to true, sayiAlani(" 99 ", 1))
        assertEquals(null to false, sayiAlani("99", 100))
    }

    @Test
    fun olcu_metni() {
        assertEquals("—", olcuMetni(null, true))
        assertEquals("%12,5", olcuMetni(0.125, true))
        assertEquals("%0", olcuMetni(0.0, true))
        assertEquals("%100", olcuMetni(1.0, true))
        assertEquals("42,4", olcuMetni(42.37, false))
        assertEquals("0,1", olcuMetni(0.125, false))
        assertEquals(listOf("dongu_orani", "tekrar_3gram", "distinct_2", "tekrar_eden_ayni_cevap", "ort_token"), OLCULER.map { it.ad })
        assertEquals("0,5", dogallikMetni(0.5))
        assertEquals("3,667", dogallikMetni(3.6666))
        assertEquals("—", dogallikMetni(null))
    }

    @Test
    fun surum_sirasi_yeniden_eskiye() {
        val s = listOf("v0.3", "?", "v0.10", "v0.3.2", "v0.9").sortedWith(DOGAL_SIRA.reversed())
        assertEquals(listOf("v0.10", "v0.9", "v0.3.2", "v0.3", "?"), s)
    }

    @Test
    fun basvuru_yardimcilari() {
        assertEquals(3, kontenjanDegeri(" 3 "))
        assertEquals(10_000, kontenjanDegeri("10000"))
        assertNull(kontenjanDegeri("0"))
        assertNull(kontenjanDegeri("10001"))
        assertNull(kontenjanDegeri(""))
        assertEquals(0, bosYer(5, 7))
        assertEquals(2, bosYer(5, 3))
        assertEquals("", topluUyari(2, 2))
        assertEquals("Seçilen 3 kişi, boş yer 2: fazlası kontenjana takılır.", topluUyari(3, 2))
        assertEquals("2 kişiye davet kodu e-postayla gönderildi.", topluOzeti(2, null))
        assertEquals("1 kişiye davet gönderildi; durdu → Ali: gönderilemedi", topluOzeti(1, "Ali: gönderilemedi"))
    }
}
