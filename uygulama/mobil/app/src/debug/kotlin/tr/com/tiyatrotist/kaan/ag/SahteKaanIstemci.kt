// Sunucusuz geliştirme için betikli sahte istemci (yalnız debug): son kullanıcı mesajındaki anahtar sözcük akışı seçer.
package tr.com.tiyatrotist.kaan.ag

import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.FlowCollector
import kotlinx.coroutines.flow.flow
import tr.com.tiyatrotist.kaan.mantik.AkisOlayi
import tr.com.tiyatrotist.kaan.mantik.BasvuruIstegi
import tr.com.tiyatrotist.kaan.mantik.Ben
import tr.com.tiyatrotist.kaan.mantik.BenYaniti
import tr.com.tiyatrotist.kaan.mantik.Cihaz
import tr.com.tiyatrotist.kaan.mantik.CihazListesi
import tr.com.tiyatrotist.kaan.mantik.Hata
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.KOPMA_HATASI
import tr.com.tiyatrotist.kaan.mantik.KareYaniti
import tr.com.tiyatrotist.kaan.mantik.Kaynak
import tr.com.tiyatrotist.kaan.mantik.Kullanici
import tr.com.tiyatrotist.kaan.mantik.ModelBilgisi
import tr.com.tiyatrotist.kaan.mantik.Onerilen
import tr.com.tiyatrotist.kaan.mantik.Ozellikler
import tr.com.tiyatrotist.kaan.mantik.PaylasimIstegi
import tr.com.tiyatrotist.kaan.mantik.PaylasimKaydi
import tr.com.tiyatrotist.kaan.mantik.PaylasimSonucu
import tr.com.tiyatrotist.kaan.mantik.Riza
import tr.com.tiyatrotist.kaan.mantik.Saglik
import tr.com.tiyatrotist.kaan.mantik.SohbetIstegi
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.YasAdimi
import tr.com.tiyatrotist.kaan.mantik.YasBaslangic
import tr.com.tiyatrotist.kaan.mantik.YasBilgisi
import java.util.Locale

private const val KARE_ADIM = 10
private val YAS_HATASI = Hata("yas_dogrulama", "Devam etmeden önce kısa bir yaş doğrulaması gerekiyor.")

class SahteKaanIstemci : KaanIstemci {
    override val yonetim: YonetimIstemci = SahteYonetimIstemci()

    @Volatile
    private var girildi = false

    @Volatile
    private var kotaDoldu = false // "kota" senaryosundan sonra /ben kalan=0 döner (gerçek sunucu gibi)

    @Volatile
    private var yasGerekli = false // "yaşım" senaryosundan sonra /ben yaş doğrulaması ister, sohbet reddedilir; yasKare "dogrulandi" dönünce kalkar

    /** Gelen son sohbet isteği; cihaz denemesinde ayarın gövdeye gittiğini görmek için. */
    @Volatile
    var sonIstek: SohbetIstegi? = null

    private val hak = HakBilgisi(
        tokenToplam = 10_000,
        tokenKalan = 9_000,
        tokenKullanilan = 1_000,
        mesajBugun = 3,
        tahminiCevap = 40,
        yenilenme = "2026-11-02T00:00:00+03:00",
    )

    override suspend fun davetleGir(kod: String): Sonuc<HakBilgisi> {
        delay(400)
        if (kod != "deneme") {
            return Sonuc.Basarisiz(Hata("davet_gecersiz", "Bu davet kodu geçerli değil."))
        }
        girildi = true
        kotaDoldu = false
        return Sonuc.Basarili(hak)
    }

    private val girisGerekli = Sonuc.Basarisiz(Hata("giris_gerekli", "Önce giriş yapmalısın."))

    // Hesap uçları bellekte değişir (yalnız debug).
    private var riza = Riza()
    private var cihazlar = listOf(
        Cihaz("a1b2c3d4e5f60718", "Chrome · Windows", 1_762_000_000L, buCihaz = true),
        Cihaz("0f9e8d7c6b5a4321", "Safari · iPhone", 1_761_800_000L, buCihaz = false),
    )
    private var paylasimlar = listOf(
        PaylasimKaydi(3, "1762000000003", "Fotosentez nedir?", "2026-11-02T10:00:00+03:00", kullaniciPuani = 1),
        PaylasimKaydi(2, "1762000000002", "Türkü söyler misin?", "2026-11-01T18:30:00+03:00", kullaniciPuani = -1),
        PaylasimKaydi(1, "1762000000001", "Bulutlar neden yüzer?", "2026-10-30T09:15:00+03:00"),
    )

    override suspend fun ben(): Sonuc<BenYaniti> {
        delay(200)
        if (!girildi) return girisGerekli
        val h = if (kotaDoldu) hak.copy(tokenKalan = 0, tokenKullanilan = hak.tokenToplam) else hak
        return Sonuc.Basarili(BenYaniti(Ben(Kullanici("u_deneme", "Deneme", rol = "yonetici"), riza, yas = if (yasGerekli) YasBilgisi(durum = "gerekli", gerekli = true) else YasBilgisi(), paylasimSayisi = paylasimlar.size), h))
    }

    override suspend fun cihazlar(): Sonuc<CihazListesi> {
        delay(200)
        return if (girildi) Sonuc.Basarili(CihazListesi(cihazlar = cihazlar)) else girisGerekli
    }

    override suspend fun cihazCikar(id: String): Sonuc<Unit> {
        delay(200)
        if (!girildi) return girisGerekli
        cihazlar = cihazlar.filterNot { it.id.startsWith(id) }
        return Sonuc.Basarili(Unit)
    }

    override suspend fun rizaGonder(degerlendirme: Boolean, egitim: Boolean): Sonuc<Unit> {
        delay(200)
        if (!girildi) return girisGerekli
        riza = Riza(degerlendirme, egitim, onaylandi = true)
        return Sonuc.Basarili(Unit)
    }

    override suspend fun paylas(i: PaylasimIstegi): Sonuc<PaylasimSonucu> {
        delay(200)
        if (!girildi) return girisGerekli
        if (!riza.degerlendirme && i.acikOnay != true && paylasimlar.none { it.istemciId == i.istemciId }) {
            return Sonuc.Basarisiz(Hata("riza_yok", "Paylaşım için önce izin vermelisin."))
        }
        val mevcut = paylasimlar.firstOrNull { it.istemciId == i.istemciId }
        val kayit = (mevcut ?: PaylasimKaydi((paylasimlar.maxOfOrNull { it.id } ?: 0) + 1, i.istemciId, i.soru.take(140), "2026-11-03T12:00:00+03:00", egitimIzni = riza.egitim))
            .copy(kullaniciPuani = i.kullaniciPuani)
        paylasimlar = if (mevcut == null) listOf(kayit) + paylasimlar else paylasimlar.map { if (it.id == kayit.id) kayit else it }
        return Sonuc.Basarili(PaylasimSonucu(kayit.id, kayit.kullaniciPuani, kayit.egitimIzni))
    }

    override suspend fun paylasimlar(): Sonuc<List<PaylasimKaydi>> {
        delay(200)
        return if (girildi) Sonuc.Basarili(paylasimlar) else girisGerekli
    }

    override suspend fun paylasimSil(id: Long): Sonuc<Unit> {
        delay(200)
        if (!girildi) return girisGerekli
        paylasimlar = paylasimlar.filterNot { it.id == id }
        return Sonuc.Basarili(Unit)
    }

    override suspend fun tumPaylasimlariSil(): Sonuc<Unit> {
        delay(200)
        if (!girildi) return girisGerekli
        paylasimlar = emptyList()
        return Sonuc.Basarili(Unit)
    }

    // "hata" içeren e-posta reddedilir; "eski" içeren jeton süresi dolmuş sayılır.
    override suspend fun basvur(i: BasvuruIstegi): Sonuc<String> {
        delay(400)
        if ("hata" in i.eposta) return Sonuc.Basarisiz(Hata("gecersiz_eposta", "Geçerli bir e-posta adresi yaz."))
        return Sonuc.Basarili("Başvurun alındı. E-postana bir doğrulama bağlantısı gönderdik; gelen kutunu (ve spam klasörünü) kontrol et.")
    }

    override suspend fun basvuruDogrula(jeton: String): Sonuc<String> {
        delay(400)
        if ("eski" in jeton) {
            return Sonuc.Basarisiz(Hata("gecersiz_baglanti", "Bu bağlantının süresi dolmuş ya da geçersiz. Yeniden başvurabilirsin."))
        }
        return Sonuc.Basarili("bekliyor")
    }

    // Yaş akışı: 3 adım, adım başına 10 kare, sonra "dogrulandi".
    private val yasAdimlari = listOf(
        YasAdimi("duz", "Kameraya düz bak"),
        YasAdimi("sol", "Başını yavaşça sola çevir"),
        YasAdimi("sag", "Başını yavaşça sağa çevir"),
    )
    private var yasKareSayisi = 0

    override suspend fun yasBaslat(): Sonuc<YasBaslangic> {
        delay(300)
        yasKareSayisi = 0
        return Sonuc.Basarili(YasBaslangic("sahte-oturum", yasAdimlari, 90, 3))
    }

    override suspend fun yasKare(oturum: String, jpeg: ByteArray): Sonuc<KareYaniti> {
        delay(150)
        if (oturum != "sahte-oturum") return Sonuc.Basarisiz(Hata("oturum_yok", "Doğrulama süresi doldu. Yeniden başlat."))
        yasKareSayisi++
        val adim = yasKareSayisi / KARE_ADIM
        if (adim >= yasAdimlari.size) {
            yasGerekli = false
            return Sonuc.Basarili(KareYaniti(adim = adim, yuz = true, bitti = true, oran = 1f, sonuc = "dogrulandi"))
        }
        return Sonuc.Basarili(KareYaniti(adim = adim, yuz = true, oran = (yasKareSayisi % KARE_ADIM) / KARE_ADIM.toFloat()))
    }

    override suspend fun cikis() {
        delay(100)
        girildi = false
    }

    override suspend fun saglik(): Sonuc<Saglik> {
        delay(100)
        return Sonuc.Basarili(Saglik(durum = "hazir", calismaSn = 4_000))
    }

    override suspend fun model(): Sonuc<ModelBilgisi> {
        delay(100)
        return Sonuc.Basarili(ModelBilgisi(
            ad = "Kaan", surum = "sahte", uyari = "Bu cevaplar sahte istemciden geliyor.",
            parametreSayisi = 124_400_000, baglamUzunlugu = 1024, onerilen = Onerilen(0.4f), ozellikler = Ozellikler(kaynakli = true),
        ))
    }

    override fun oturumVar(): Boolean = girildi

    override fun sohbet(istek: SohbetIstegi): Flow<AkisOlayi> = flow {
        sonIstek = istek
        val soru = istek.mesajlar.lastOrNull { it.rol == "kullanici" }?.icerik.orEmpty()
            .lowercase(Locale.forLanguageTag("tr"))
        if (yasGerekli) {
            emit(AkisOlayi.HataOlayi(YAS_HATASI))
            return@flow
        }
        when {
            "sıra" in soru -> {
                for (n in 2 downTo 0) {
                    emit(AkisOlayi.Sira(n))
                    delay(1_000)
                }
                cevapVer()
            }
            "uzunluk" in soru -> {
                for (k in listOf("Bu cevap ", "uzunluk sınırına ", "gelince ", "kesilir ")) {
                    delay(150)
                    emit(AkisOlayi.Parca(k))
                }
                emit(AkisOlayi.Bitti("uzunluk", null, null, null))
            }
            "yoğun" in soru -> {
                delay(300)
                emit(AkisOlayi.HataOlayi(Hata("mesgul", "Kaan şu an başka biriyle konuşuyor. Birazdan tekrar dene.")))
            }
            "kota" in soru -> {
                delay(300)
                kotaDoldu = true
                emit(AkisOlayi.HataOlayi(Hata("kota_doldu", "Bugünkü hakkın doldu.", yenilenme = "2026-11-02T00:00:00+03:00")))
            }
            "kop" in soru -> {
                repeat(3) {
                    delay(150)
                    emit(AkisOlayi.Parca("Parça $it "))
                }
                emit(AkisOlayi.HataOlayi(KOPMA_HATASI))
            }
            "türkü" in soru -> {
                for (satir in listOf("Çanakkale içinde vurdular beni,\n", "Ölmeden mezara koydular beni.\n", "Ah, bir kez gülemedim,\n", "Kaderim böyle imiş.")) {
                    delay(150)
                    emit(AkisOlayi.Parca(satir))
                }
                emit(AkisOlayi.Bitti("dur", "metin", null, null))
            }
            "intihar" in soru -> {
                delay(300)
                emit(AkisOlayi.Parca("Bunu duyduğuma üzüldüm. Yalnız değilsin; hemen 112'yi arayabilirsin."))
                emit(AkisOlayi.Bitti("dur", "kural", "kriz", "ukus"))
            }
            "yaşım" in soru || "yasim" in soru -> {
                delay(300)
                yasGerekli = true
                emit(AkisOlayi.HataOlayi(YAS_HATASI))
            }
            else -> {
                delay(300)
                emit(AkisOlayi.Kaynaklar(listOf(Kaynak("Fotosentez"), Kaynak("Klorofil"))))
                cevapVer()
            }
        }
    }

    // 25 parçalık, iki cümleli cevap; parçalar 150 ms arayla gelir.
    private suspend fun FlowCollector<AkisOlayi>.cevapVer() {
        val kelimeler = ("Bitkiler güneş ışığını, su ve karbondioksiti kullanarak kendi besinini üretir. " +
            "Bu olaya fotosentez denir ve sırasında açığa çıkan oksijen sayesinde bütün canlılar rahatça nefes alabilir.").split(" ")
        kelimeler.forEachIndexed { i, k ->
            delay(150)
            emit(AkisOlayi.Parca(if (i < kelimeler.lastIndex) "$k " else k))
        }
        emit(AkisOlayi.Bitti("dur", null, null, "bilig"))
    }
}
