// Sunucusuz geliştirme için bellekte çalışan sahte yönetim istemcisi (yalnız debug): değiştiren çağrılar bellekteki veriye uygulanır.
package tr.com.tiyatrotist.kaan.ag

import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.Hata
import tr.com.tiyatrotist.kaan.mantik.Mesaj
import tr.com.tiyatrotist.kaan.mantik.Riza
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.yonetim.Basvuru
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvuruKarari
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvurularYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.Davet
import tr.com.tiyatrotist.kaan.mantik.yonetim.DavetIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeKaydi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeListesi
import tr.com.tiyatrotist.kaan.mantik.yonetim.GunKullanimi
import tr.com.tiyatrotist.kaan.mantik.yonetim.Kontenjan
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullaniciDegisikligi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullanicilarYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.ListeSecenekleri
import tr.com.tiyatrotist.kaan.mantik.yonetim.OlcumYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OtomatikOlcu
import tr.com.tiyatrotist.kaan.mantik.yonetim.OzetYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.SENARYO_KATEGORILERI
import tr.com.tiyatrotist.kaan.mantik.yonetim.HATA_ETIKETLERI
import tr.com.tiyatrotist.kaan.mantik.yonetim.SurumOzeti
import tr.com.tiyatrotist.kaan.mantik.yonetim.YonetimKullanici
import java.time.LocalDate

class SahteYonetimIstemci : YonetimIstemci {
    private val kilit = Any()

    private fun kayit(id: Long, durum: String = "yeni", tur: String? = "model", surum: String = "v0.3.2") = DegerlendirmeKaydi(
        id = id,
        zaman = "2026-11-03T1${id % 10}:00:00+03:00",
        kullaniciOzeti = "ab12cd",
        modelSurum = surum,
        baglam = listOf(Mesaj("kullanici", "Soru $id?")),
        soru = "Soru $id?",
        cevap = "Sahte cevap $id.",
        tur = tur,
        durum = durum,
        otomatik = OtomatikOlcu(dongu = false, tekrar3gram = 0.0),
        kullaniciId = "u2",
        kullaniciAd = "Ayşe",
    )

    private var kayitlar = listOf(
        kayit(5), kayit(4, tur = null), kayit(3, "degerlendirildi").copy(dogruluk = 2, dogallik = 4),
        kayit(2, "atlandi", surum = "v0.3"), kayit(1, surum = "v0.3"),
    )

    private fun hak(toplam: Int, kullanilan: Int) = HakBilgisi(toplam, toplam - kullanilan, kullanilan, mesajBugun = 3, tahminiCevap = (toplam - kullanilan) / 140)

    private val gunler = (6 downTo 0).map { LocalDate.now().minusDays(it.toLong()).toString() }

    private fun kullanici(id: String, ad: String, rol: String, durum: String, ben: Boolean = false, ozel: Int? = null) = YonetimKullanici(
        id = id, ad = ad, rol = rol, durum = durum, ben = ben, olusturma = 1_760_000_000, sonGorulme = 1_762_000_000, kodlaGiris = true, cihaz = 1,
        hak = hak(ozel ?: 8_000, 1_000), ozelHak = ozel != null, son7 = gunler.map { GunKullanimi(it, 400, 3) },
        toplamMesaj = 40, toplamToken = 5_600, riza = Riza(degerlendirme = true, egitim = false, onaylandi = true),
        paylasim = 3, degerlendirilen = 2, begeni = 1, begenmeme = 1, kaanDogruluk = 0.75, puanUyumu = 0.5, puanOrnek = 2,
    )

    private var kullanicilar = listOf(
        kullanici("u1", "kurucu", "yonetici", "etkin", ben = true),
        kullanici("u2", "Ayşe", "kullanici", "etkin", ozel = 20_000),
        kullanici("u3", "Can", "kullanici", "askida"),
    )

    private var davetler = listOf(
        Davet("ozet-a1", "abim", 1, null, null, 1_762_000_000),
        Davet("ozet-b2", "grup", 5, 4_000, null, 1_761_000_000),
    )

    private var varsayilanToken = 8_000
    private var davetSayaci = 0

    private var basvurular = listOf(
        Basvuru("b1", "Deniz", "deniz@ornek.com", "Merak ettim.", "bekliyor", 1_762_000_300, 1_762_000_400),
        Basvuru("b2", null, "dogrulanmamis@ornek.com", null, "dogrulanmadi", 1_762_000_200),
        Basvuru("b3", "Ece", "ece@ornek.com", null, "onaylandi", 1_761_000_000, 1_761_000_100, 1_761_000_200, davetKullanildi = 0),
        Basvuru("b4", "Fatih", "fatih@ornek.com", "Deneyeceğim.", "reddedildi", 1_760_000_000, 1_760_000_100, 1_760_000_200),
    )

    private var kontenjanSiniri = 20

    private fun kontenjanHesapla() = kullanicilar.count { it.durum == "etkin" }.let { etkin ->
        val acik = basvurular.count { it.durum == "onaylandi" && it.davetKullanildi == 0 }
        Kontenjan(sinir = kontenjanSiniri, etkin = etkin, acikDavet = acik, dolu = etkin + acik, bugunOnay = 0)
    }

    private fun ozetSatiri(surum: String, toplam: Int, dogru: Int, kismen: Int, yanlis: Int, tur: String? = null) = SurumOzeti(
        surum = surum, tur = tur ?: "", toplam = toplam, degerlendirilen = dogru + kismen + yanlis, bekleyen = toplam - dogru - kismen - yanlis,
        dogru = dogru, kismen = kismen, yanlis = yanlis, dogallikOrt = 3.5, begeni = 2, begenmeme = 1, ideal = 1, egitimIzinli = 1,
        oran = (dogru + 0.5 * kismen) / (dogru + kismen + yanlis),
    )

    override suspend fun liste(durum: String, surum: String?, tur: String?, once: Long?, sinir: Int): Sonuc<DegerlendirmeListesi> = synchronized(kilit) {
        val uyan = kayitlar.filter {
            (durum == "hepsi" || it.durum == durum) && (surum.isNullOrEmpty() || it.modelSurum == surum) &&
                (tur.isNullOrEmpty() || (it.tur ?: "-") == tur)
        }.sortedByDescending { it.id }
        val sayfa = uyan.filter { once == null || once <= 0 || it.id < once }.take(sinir.coerceIn(1, 100))
        Sonuc.Basarili(
            DegerlendirmeListesi(
                sayfa, uyan.size,
                ListeSecenekleri(
                    surumler = kayitlar.mapNotNull { it.modelSurum }.distinct().sortedDescending(),
                    turler = kayitlar.map { it.tur ?: "-" }.distinct().sorted(),
                    etiketler = HATA_ETIKETLERI.keys.toList(),
                    senaryoKategorileri = SENARYO_KATEGORILERI.keys.toList(),
                ),
            ),
        )
    }

    override suspend fun degerlendir(id: Long, istek: DegerlendirmeIstegi): Sonuc<DegerlendirmeKaydi> = synchronized(kilit) {
        val k = kayitlar.find { it.id == id } ?: return Sonuc.Basarisiz(Hata("bulunamadi", "Kayıt bulunamadı (kullanıcı silmiş olabilir)."))
        val yeni = k.copy(
            durum = istek.durum, dogruluk = istek.dogruluk, dogallik = istek.dogallik, hataEtiketleri = istek.hataEtiketleri.distinct().sorted(),
            idealCevap = istek.idealCevap, notu = istek.notu, degerlendiren = "kurucu", degerlendirmeZamani = "2026-11-03T12:00:00+03:00",
            senaryoKategori = istek.senaryoKategori, senaryoNotu = istek.senaryoNotu.takeIf { istek.senaryoKategori != null },
        )
        kayitlar = kayitlar.map { if (it.id == id) yeni else it }
        Sonuc.Basarili(yeni)
    }

    override suspend fun ozet(): Sonuc<OzetYaniti> = Sonuc.Basarili(
        OzetYaniti(
            surumler = listOf(
                ozetSatiri("v0.3.2", 12, 5, 3, 1).copy(turler = listOf(ozetSatiri("", 12, 5, 3, 1, tur = "model"))),
                ozetSatiri("v0.3", 6, 2, 1, 2).copy(turler = listOf(ozetSatiri("", 6, 2, 1, 2, tur = "-"))),
            ),
            etiketler = HATA_ETIKETLERI.keys.mapIndexed { i, e -> e to i }.toMap(),
            formul = "(doğru + 0,5 × kısmen) / (doğru + kısmen + yanlış); 9 hariç",
        ),
    )

    override suspend fun olcumler(): Sonuc<OlcumYaniti> = Sonuc.Basarili(OlcumYaniti(olcuModulu = true, kategoriler = SENARYO_KATEGORILERI.keys.toList()))

    override suspend fun senaryoCsv(): Sonuc<ByteArray> =
        Sonuc.Basarili("﻿kategori,yazar,k1,a1,k2,a2,k3,a3,k4,beklenen_not\ngunluk,beta,Nasılsın?,,,,,,,Sıcak bir cevap\n".toByteArray(Charsets.UTF_8))

    override suspend fun kullanicilar(): Sonuc<KullanicilarYaniti> = synchronized(kilit) {
        Sonuc.Basarili(KullanicilarYaniti(kullanicilar, davetler, gunler, varsayilanToken, betaAcik = true))
    }

    override suspend fun kullaniciDegistir(id: String, degisiklik: KullaniciDegisikligi): Sonuc<Unit> = synchronized(kilit) {
        val k = kullanicilar.find { it.id == id } ?: return Sonuc.Basarisiz(Hata("bulunamadi", "Kayıt bulunamadı; liste yenileniyor."))
        if (k.ben && degisiklik.durum != null && degisiklik.durum != "etkin") {
            return Sonuc.Basarisiz(Hata("gecersiz_istek", "Kendi hesabını askıya alamazsın."))
        }
        if (k.ben && degisiklik.rol != null && degisiklik.rol != "yonetici") {
            return Sonuc.Basarisiz(Hata("gecersiz_istek", "Kendi yöneticiliğini kaldıramazsın (kilitlenirsin)."))
        }
        var y = k
        if (degisiklik.tokenGonder) {
            y = y.copy(ozelHak = degisiklik.tokenGunluk != null, hak = hak(degisiklik.tokenGunluk ?: varsayilanToken, y.hak.tokenKullanilan))
        }
        degisiklik.durum?.let { y = y.copy(durum = it) }
        degisiklik.rol?.let { y = y.copy(rol = it) }
        kullanicilar = kullanicilar.map { if (it.id == id) y else it }
        Sonuc.Basarili(Unit)
    }

    override suspend fun kullaniciSil(id: String): Sonuc<Unit> = synchronized(kilit) {
        val k = kullanicilar.find { it.id == id } ?: return Sonuc.Basarisiz(Hata("bulunamadi", "Kayıt bulunamadı; liste yenileniyor."))
        if (k.ben) return Sonuc.Basarisiz(Hata("gecersiz_istek", "Kendi hesabını buradan silemezsin."))
        kullanicilar = kullanicilar.filterNot { it.id == id }
        Sonuc.Basarili(Unit)
    }

    override suspend fun davetOlustur(istek: DavetIstegi): Sonuc<List<String>> = synchronized(kilit) {
        davetSayaci += 1
        davetler = listOf(Davet("ozet-yeni-$davetSayaci", istek.notu, istek.kullanim, istek.tokenGunluk, if (istek.yonetici) "yonetici" else null, 1_762_100_000)) + davetler
        Sonuc.Basarili(listOf("KAAN-TEST-0001"))
    }

    override suspend fun davetIptal(kodOzet: String): Sonuc<Unit> = synchronized(kilit) {
        davetler = davetler.filterNot { it.kodOzet == kodOzet }
        Sonuc.Basarili(Unit)
    }

    override suspend fun varsayilanHak(token: Int): Sonuc<Unit> = synchronized(kilit) {
        varsayilanToken = token
        Sonuc.Basarili(Unit)
    }

    override suspend fun basvurular(): Sonuc<BasvurularYaniti> = synchronized(kilit) {
        val sayilar = listOf("bekliyor", "dogrulanmadi", "onaylandi", "reddedildi").associateWith { d -> basvurular.count { it.durum == d } }
        Sonuc.Basarili(BasvurularYaniti(basvurular, sayilar, kontenjanHesapla(), postaBugun = 1, postaSiniri = 50, postaHazir = true))
    }

    override suspend fun basvuruKarar(id: String, karar: String, bildir: Boolean): Sonuc<BasvuruKarari> = synchronized(kilit) {
        val b = basvurular.find { it.id == id } ?: return Sonuc.Basarisiz(Hata("bulunamadi", "Başvuru bulunamadı."))
        if (karar !in listOf("onayla", "reddet")) return Sonuc.Basarisiz(Hata("gecersiz_istek", "Karar 'onayla' ya da 'reddet' olmalı."))
        if (b.durum !in listOf("bekliyor", "reddedildi") || (karar == "reddet" && b.durum != "bekliyor")) {
            return Sonuc.Basarisiz(Hata("gecersiz_durum", "Bu başvuru için bu karar verilemez."))
        }
        if (karar == "onayla") {
            val k = kontenjanHesapla()
            if (k.dolu >= k.sinir) {
                return Sonuc.Basarisiz(Hata("kontenjan_dolu", "Beta kontenjanı dolu (${k.dolu}/${k.sinir}). Kontenjanı artırıp tekrar dene."))
            }
        }
        val yeniDurum = if (karar == "onayla") "onaylandi" else "reddedildi"
        basvurular = basvurular.map { if (it.id == id) it.copy(durum = yeniDurum, karar = 1_762_100_000, davetKullanildi = if (karar == "onayla") 0 else null) else it }
        Sonuc.Basarili(BasvuruKarari(tamam = true, durum = yeniDurum, bildirildi = karar == "onayla" || bildir))
    }

    override suspend fun kontenjan(n: Int): Sonuc<Kontenjan> = synchronized(kilit) {
        kontenjanSiniri = n
        Sonuc.Basarili(kontenjanHesapla())
    }

    override suspend fun basvuruSil(id: String): Sonuc<Unit> = synchronized(kilit) {
        basvurular = basvurular.filterNot { it.id == id }
        Sonuc.Basarili(Unit)
    }
}
