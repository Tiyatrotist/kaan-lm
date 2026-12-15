// Yaş doğrulama durum geçişlerinin ve modellerinin testleri.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class YasAkisiTest {
    private val b = YasBaslangic(
        "o1",
        listOf(YasAdimi("duz", "Kameraya düz bak"), YasAdimi("sol", "Başını yavaşça sola çevir"), YasAdimi("sag", "Başını yavaşça sağa çevir")),
        kalanDeneme = 3,
    )

    @Test
    fun baslayinca_ilk_adim() {
        assertEquals(YasDurumu.Adim(0, "Kameraya düz bak", null, 0f), yasBasladi(b))
    }

    @Test
    fun oran_ve_ipucu_yansir() {
        val d = kareSonrasi(yasBasladi(b), b, KareYaniti(adim = 1, yuz = true, ipucu = "Kameraya biraz yaklaş.", oran = 0.4f))
        assertEquals(YasDurumu.Adim(1, "Başını yavaşça sola çevir", "Kameraya biraz yaklaş.", 0.4f), d)
        // adım alanı yoksa mevcut sıra korunur
        assertEquals(YasDurumu.Adim(1, "Başını yavaşça sola çevir", null, 0.7f), kareSonrasi(d, b, KareYaniti(oran = 0.7f)))
    }

    @Test
    fun sonuc_dogrulandi() {
        assertEquals(YasDurumu.Dogrulandi, kareSonrasi(yasBasladi(b), b, KareYaniti(adim = 3, bitti = true, oran = 1f, sonuc = "dogrulandi")))
    }

    @Test
    fun sonuc_basarisiz_kalan_deneme() {
        assertEquals(YasDurumu.Basarisiz(2), kareSonrasi(yasBasladi(b), b, KareYaniti(bitti = true, sonuc = "basarisiz", kalanDeneme = 2)))
        assertEquals(YasDurumu.Basarisiz(null), kareSonrasi(yasBasladi(b), b, KareYaniti(bitti = true)))
    }

    @Test
    fun basarisiz_son_ipucunu_tasir() {
        assertEquals(
            YasDurumu.Basarisiz(0, "Süre doldu."),
            kareSonrasi(yasBasladi(b), b, KareYaniti(bitti = true, sonuc = "basarisiz", kalanDeneme = 0, ipucu = "Süre doldu.")),
        )
    }

    @Test
    fun ilerleme_adim_arti_oran_bolu_adim_sayisi() {
        assertEquals(0.5f, yasIlerlemesi(1, 0.5f, 3), 1e-6f)
        assertEquals(0f, yasIlerlemesi(0, 0f, 3))
        assertEquals(1f, yasIlerlemesi(3, 0f, 3)) // adım sayısına eşit sıra
        assertEquals(1f, yasIlerlemesi(2, 2f, 3)) // taşma sıkıştırılır
        assertEquals(0f, yasIlerlemesi(0, 0.5f, 0))
    }

    @Test
    fun basarisiz_metni() {
        assertEquals(
            "Yüzünden 18 yaşından büyük olduğunu doğrulayamadık. Işığın iyi olduğu bir yerde, yüzün dairenin içini dolduracak şekilde yeniden dene (bugün 2 hakkın kaldı).",
            yasBasarisizMetni(2),
        )
        assertEquals(
            "Yüzünden 18 yaşından büyük olduğunu doğrulayamadık ve bugünkü hakkın doldu. Yarın yeniden deneyebilirsin.",
            yasBasarisizMetni(0),
        )
        assertEquals(
            "Yüzünden 18 yaşından büyük olduğunu doğrulayamadık. Işığın iyi olduğu bir yerde, yüzün dairenin içini dolduracak şekilde yeniden dene.",
            yasBasarisizMetni(null),
        )
    }

    @Test
    fun gecersiz_kare_durumu_bozmaz() {
        assertNull(yasHatasi(Hata("gecersiz_kare", "Kare okunamadı.")))
    }

    @Test
    fun deneme_bitti_hata() {
        val m = "Bugünkü doğrulama hakkın doldu. Yarın yeniden deneyebilirsin."
        assertEquals(YasDurumu.Hata(m, false), yasHatasi(Hata("deneme_bitti", m)))
        assertEquals(YasDurumu.Hata("x", false), yasHatasi(Hata("riza_gerekli", "x")))
        assertEquals(YasDurumu.Hata("y", false), yasHatasi(Hata("gecersiz_durum", "y")))
    }

    @Test
    fun oturum_yok_yeniden_denenebilir() {
        assertEquals(YasDurumu.Hata("Doğrulama süresi doldu. Yeniden başlat.", true), yasHatasi(Hata("oturum_yok", "Doğrulama süresi doldu. Yeniden başlat.")))
    }

    @Test
    fun sunucu_govdesi_cozulur() {
        val y = KaanJson.decodeFromString(
            KareYaniti.serializer(),
            """{"adim":2,"yuz":true,"bitti":false,"oran":0.33,"ipucu":"x","olcum":{"yatay":0.1}}""",
        )
        assertEquals(KareYaniti(adim = 2, yuz = true, ipucu = "x", oran = 0.33f), y)
        val s = KaanJson.decodeFromString(YasBaslangic.serializer(), """{"oturum":"o","adimlar":[{"kod":"duz","metin":"m"}],"sure":90,"kalan_deneme":3}""")
        assertEquals(YasBaslangic("o", listOf(YasAdimi("duz", "m")), 90, 3), s)
    }
}
