// Yönetici paneli uçlarının arayüzü (/v1/yonetim/...); yanıtlar bellekte tutulur, önbellek yoktur.
package tr.com.tiyatrotist.kaan.ag

import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvuruKarari
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvurularYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.DavetIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeKaydi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeListesi
import tr.com.tiyatrotist.kaan.mantik.yonetim.Kontenjan
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullaniciDegisikligi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullanicilarYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OlcumYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OzetYaniti

interface YonetimIstemci {
    /** GET /yonetim/liste; [durum] "yeni"/"degerlendirildi"/"atlandi"/"hepsi", [tur] "-" kaynaksız, [once] bu kimlikten eskiler. */
    suspend fun liste(durum: String, surum: String? = null, tur: String? = null, once: Long? = null, sinir: Int = 30): Sonuc<DegerlendirmeListesi>

    /** POST /yonetim/degerlendir/{id}; başarıda güncel kayıt. */
    suspend fun degerlendir(id: Long, istek: DegerlendirmeIstegi): Sonuc<DegerlendirmeKaydi>

    suspend fun ozet(): Sonuc<OzetYaniti>

    suspend fun olcumler(): Sonuc<OlcumYaniti>

    /** GET /yonetim/senaryo-adaylari.csv; ham bayt (UTF-8 BOM dahil). */
    suspend fun senaryoCsv(): Sonuc<ByteArray>

    suspend fun kullanicilar(): Sonuc<KullanicilarYaniti>

    suspend fun kullaniciDegistir(id: String, degisiklik: KullaniciDegisikligi): Sonuc<Unit>

    suspend fun kullaniciSil(id: String): Sonuc<Unit>

    /** POST /yonetim/davet; başarıda yeni kodlar (yalnız bu yanıtta görünür). */
    suspend fun davetOlustur(istek: DavetIstegi): Sonuc<List<String>>

    suspend fun davetIptal(kodOzet: String): Sonuc<Unit>

    /** POST /yonetim/ayar {varsayilan_token}. */
    suspend fun varsayilanHak(token: Int): Sonuc<Unit>

    suspend fun basvurular(): Sonuc<BasvurularYaniti>

    /** POST /yonetim/basvuru/{id}; [karar] "onayla" ya da "reddet". */
    suspend fun basvuruKarar(id: String, karar: String, bildir: Boolean): Sonuc<BasvuruKarari>

    /** POST /yonetim/basvuru-kontenjan; başarıda güncel kontenjan. */
    suspend fun kontenjan(n: Int): Sonuc<Kontenjan>

    suspend fun basvuruSil(id: String): Sonuc<Unit>
}
