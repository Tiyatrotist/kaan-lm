// Kaan sunucusuyla konuşan istemcinin arayüzü; gerçek (OkHttp) ve sahte (yalnız debug) uygulamaları var.
package tr.com.tiyatrotist.kaan.ag

import kotlinx.coroutines.flow.Flow
import tr.com.tiyatrotist.kaan.mantik.AkisOlayi
import tr.com.tiyatrotist.kaan.mantik.BasvuruIstegi
import tr.com.tiyatrotist.kaan.mantik.BenYaniti
import tr.com.tiyatrotist.kaan.mantik.CihazListesi
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.KareYaniti
import tr.com.tiyatrotist.kaan.mantik.ModelBilgisi
import tr.com.tiyatrotist.kaan.mantik.PaylasimIstegi
import tr.com.tiyatrotist.kaan.mantik.PaylasimKaydi
import tr.com.tiyatrotist.kaan.mantik.PaylasimSonucu
import tr.com.tiyatrotist.kaan.mantik.Saglik
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.SohbetIstegi
import tr.com.tiyatrotist.kaan.mantik.YasBaslangic

interface KaanIstemci {
    /** Yönetici paneli uçları (/yonetim/...); yetki sunucuda denetlenir. */
    val yonetim: YonetimIstemci

    /** POST /oturum/davet {"kod": kod}; başarıda oturum çerezi kavanoza yazılır. */
    suspend fun davetleGir(kod: String): Sonuc<HakBilgisi>

    /** GET /ben: hesap bilgisi ve günlük hak. */
    suspend fun ben(): Sonuc<BenYaniti>

    suspend fun cihazlar(): Sonuc<CihazListesi>

    suspend fun cihazCikar(id: String): Sonuc<Unit>

    suspend fun rizaGonder(degerlendirme: Boolean, egitim: Boolean): Sonuc<Unit>

    suspend fun paylas(i: PaylasimIstegi): Sonuc<PaylasimSonucu>

    suspend fun paylasimlar(): Sonuc<List<PaylasimKaydi>>

    suspend fun paylasimSil(id: Long): Sonuc<Unit>

    suspend fun tumPaylasimlariSil(): Sonuc<Unit>

    /** POST /basvuru (oturumsuz); başarıda sunucunun `mesaj` metni. */
    suspend fun basvur(i: BasvuruIstegi): Sonuc<String>

    /** POST /basvuru/dogrula {"jeton"}; başarıda `durum` ("bekliyor", "onaylandi"...). */
    suspend fun basvuruDogrula(jeton: String): Sonuc<String>

    /** POST /oturum/cikis ve çerezleri sil; istek hatası yutulur. */
    suspend fun cikis()

    suspend fun saglik(): Sonuc<Saglik>

    suspend fun model(): Sonuc<ModelBilgisi>

    /** POST /yas/baslat {"riza":true}: yaş doğrulama oturumu açar. */
    suspend fun yasBaslat(): Sonuc<YasBaslangic>

    /** POST /yas/kare?o=oturum (image/jpeg); gövde 1000 B–400 KB dışındaysa göndermeden `gecersiz_kare` döner. */
    suspend fun yasKare(oturum: String, jpeg: ByteArray): Sonuc<KareYaniti>

    /** Soğuk akış; toplayıcı iptal edilince bağlantı kapanır. */
    fun sohbet(istek: SohbetIstegi): Flow<AkisOlayi>

    /** Kavanozda süresi geçmemiş çerez var mı (ağsız). */
    fun oturumVar(): Boolean
}
