// Dışa aktarma testleri; beklenen metinler sitedeki disaaktar.js'in Node ile üretilmiş çıktısıdır.
package tr.com.tiyatrotist.kaan.mantik

import java.time.ZoneId
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class DisaAktarTest {
    private val istanbul = ZoneId.of("Europe/Istanbul")
    private val an = 1793709045000L // 2026-11-03T12:30:45Z

    private fun sohbet(baslik: String = "Işık ve Gölge", vararg m: SohbetMesaji) =
        Sohbet(id = "s1", baslik = baslik, olusturma = an, guncelleme = an, durum = SohbetDurumu(m.toList()))

    private val mesajlar = arrayOf(
        SohbetMesaji(1, "kullanici", "Hamlet kimdir?"),
        SohbetMesaji(
            2, "asistan", "Hamlet, Shakespeare'in bir oyunudur.\n\nDanimarka prensidir.",
            kaynaklar = listOf(Kaynak("Hamlet", "Vikipedi"), Kaynak("", "")), tur = "bilgi",
        ),
        SohbetMesaji(3, "kullanici", "Teşekkürler \"Kaan\" \\ ok"),
        SohbetMesaji(4, "asistan", "", durum = MesajDurumu.BEKLIYOR),
    )

    @Test
    fun md_bicimi_sitedekiyle_ayni() {
        val beklenen = """
            # Işık ve Gölge

            _3 Kasım 2026 15:30_

            **Sen:**

            Hamlet kimdir?

            **Kaan:**

            Hamlet, Shakespeare'in bir oyunudur.

            Danimarka prensidir.

            _Kaynaklar:_

            1. Hamlet (Vikipedi)
            2. Başlıksız (Kaynak)

            **Sen:**

            Teşekkürler "Kaan" \ ok

            ---

            _Kaan küçük bir yapay zekâ modelidir; verdiği bilgiler yanlış olabilir._
        """.trimIndent() + "\n"
        assertEquals(beklenen, markdownMetni(sohbet(m = mesajlar), istanbul))
    }

    @Test
    fun json_gecerli_ve_alanlar() {
        val beklenen = """
            {
              "baslik": "Işık ve Gölge",
              "olusturma": "2026-11-03T12:30:45.000Z",
              "mesajlar": [
                {
                  "rol": "kullanici",
                  "icerik": "Hamlet kimdir?"
                },
                {
                  "rol": "asistan",
                  "icerik": "Hamlet, Shakespeare'in bir oyunudur.\n\nDanimarka prensidir.",
                  "tur": "bilgi",
                  "kaynaklar": [
                    {
                      "baslik": "Hamlet",
                      "kaynak": "Vikipedi"
                    },
                    {
                      "baslik": "",
                      "kaynak": ""
                    }
                  ]
                },
                {
                  "rol": "kullanici",
                  "icerik": "Teşekkürler \"Kaan\" \\ ok"
                }
              ]
            }
        """.trimIndent()
        assertEquals(beklenen, jsonMetni(sohbet(m = mesajlar)))
    }

    @Test
    fun bos_cevap_atlanir() {
        val s = sohbet(m = mesajlar)
        assertEquals(1, Regex("""\*\*Kaan:\*\*""").findAll(markdownMetni(s, istanbul)).count())
        assertEquals(3, Regex(""""rol"""").findAll(jsonMetni(s)).count())
        val bos = sohbet(m = arrayOf(SohbetMesaji(1, "kullanici", "a"), SohbetMesaji(2, "asistan", "", durum = MesajDurumu.HATALI)))
        assertFalse(markdownMetni(bos, istanbul).contains("**Kaan:**"))
        assertFalse(jsonMetni(bos).contains("asistan"))
        assertTrue(jsonMetni(bos).contains("\"rol\": \"kullanici\""))
    }

    @Test
    fun dosya_adi_turkce_ve_sinir() {
        assertEquals("kaan-isik-ve-golge.md", dosyaAdi("Işık ve Gölge", "md"))
        val uzun = dosyaAdi("Işık ve Gölge Üzerine Çok Uzun Bir Başlık Denemesi Burada", "json")
        assertEquals("kaan-isik-ve-golge-uzerine-cok-uzun-bir-basli.json", uzun)
        assertEquals(40, uzun.removePrefix("kaan-").removeSuffix(".json").length)
        assertEquals("kaan-istanbul-asik-imge-uc.md", dosyaAdi("İstanbul Âşık Îmge Ûç", "md"))
        assertEquals("kaan-sohbet.md", dosyaAdi("!!!", "md"))
    }
}
