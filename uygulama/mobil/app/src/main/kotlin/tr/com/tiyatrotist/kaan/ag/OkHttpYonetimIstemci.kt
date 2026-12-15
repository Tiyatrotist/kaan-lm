// YonetimIstemci'nin OkHttp uygulaması: OkHttpKaanIstemci'nin istemcisini, çerez oturumunu ve JSON yardımcılarını paylaşır.
package tr.com.tiyatrotist.kaan.ag

import kotlinx.serialization.KSerializer
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import tr.com.tiyatrotist.kaan.mantik.Hata
import tr.com.tiyatrotist.kaan.mantik.KaanJson
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvuruKararIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvuruKarari
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvurularYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.DavetIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DavetYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeKaydi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeListesi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.Kontenjan
import tr.com.tiyatrotist.kaan.mantik.yonetim.KontenjanIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KontenjanYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullaniciDegisikligi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullanicilarYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OlcumYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OzetYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.VarsayilanHakIstegi

class OkHttpYonetimIstemci(private val ana: OkHttpKaanIstemci) : YonetimIstemci {
    /** `{taban}/yonetim/{parçalar}`; parçalar (kimlik, kod özeti) URL güvenli eklenir. */
    private fun yol(vararg parca: String): HttpUrl =
        "${ana.tabanAdres}/yonetim".toHttpUrl().newBuilder().apply { parca.forEach { addPathSegments(it) } }.build()

    private fun yolKimlikli(ad: String, kimlik: String): HttpUrl =
        "${ana.tabanAdres}/yonetim/$ad".toHttpUrl().newBuilder().addPathSegment(kimlik).build()

    private fun <T> post(url: HttpUrl, s: KSerializer<T>, govde: T): Request =
        postJson(url, KaanJson.encodeToString(s, govde))

    private fun postJson(url: HttpUrl, json: String): Request =
        Request.Builder().url(url).post(json.toRequestBody(ana.jsonTuru)).build()

    /** Başarı gövdesindeki bayrak (`tamam`/`silindi`) açıkça false ise kayıt yoktur; liste yenilensin diye hata sayılır. */
    private suspend fun bayrakliCagir(istek: Request, alan: String): Sonuc<Unit> {
        val s = ana.cagirIsle(istek) { (KaanJson.parseToJsonElement(it) as? JsonObject)?.get(alan)?.jsonPrimitive?.booleanOrNull != false }
        return when (s) {
            is Sonuc.Basarisiz -> s
            is Sonuc.Basarili -> if (s.deger) Sonuc.Basarili(Unit) else Sonuc.Basarisiz(Hata("bulunamadi", "Kayıt bulunamadı; liste yenileniyor."))
        }
    }

    override suspend fun liste(durum: String, surum: String?, tur: String?, once: Long?, sinir: Int): Sonuc<DegerlendirmeListesi> {
        val url = yol("liste").newBuilder().addQueryParameter("durum", durum).apply {
            if (!surum.isNullOrEmpty()) addQueryParameter("surum", surum)
            if (!tur.isNullOrEmpty()) addQueryParameter("tur", tur)
            if (once != null && once > 0) addQueryParameter("once", once.toString())
            addQueryParameter("sinir", sinir.toString())
        }.build()
        return ana.cagir(Request.Builder().url(url).build(), DegerlendirmeListesi.serializer())
    }

    override suspend fun degerlendir(id: Long, istek: DegerlendirmeIstegi): Sonuc<DegerlendirmeKaydi> =
        ana.cagirIsle(postJson(yolKimlikli("degerlendir", id.toString()), istek.govde())) {
            KaanJson.decodeFromString(DegerlendirmeYaniti.serializer(), it).kayit
        }

    override suspend fun ozet(): Sonuc<OzetYaniti> =
        ana.cagir(Request.Builder().url(yol("ozet")).build(), OzetYaniti.serializer())

    override suspend fun olcumler(): Sonuc<OlcumYaniti> =
        ana.cagir(Request.Builder().url(yol("olcumler")).build(), OlcumYaniti.serializer())

    override suspend fun senaryoCsv(): Sonuc<ByteArray> =
        ana.baytCagir(Request.Builder().url(yol("senaryo-adaylari.csv")).build())

    override suspend fun kullanicilar(): Sonuc<KullanicilarYaniti> =
        ana.cagir(Request.Builder().url(yol("kullanicilar")).build(), KullanicilarYaniti.serializer())

    override suspend fun kullaniciDegistir(id: String, degisiklik: KullaniciDegisikligi): Sonuc<Unit> =
        bayrakliCagir(postJson(yolKimlikli("kullanici", id), degisiklik.govde()), "tamam")

    override suspend fun kullaniciSil(id: String): Sonuc<Unit> =
        bayrakliCagir(Request.Builder().url(yolKimlikli("kullanici", id)).delete().build(), "silindi")

    override suspend fun davetOlustur(istek: DavetIstegi): Sonuc<List<String>> =
        ana.cagirIsle(post(yol("davet"), DavetIstegi.serializer(), istek)) {
            KaanJson.decodeFromString(DavetYaniti.serializer(), it).kodlar
        }

    override suspend fun davetIptal(kodOzet: String): Sonuc<Unit> =
        bayrakliCagir(Request.Builder().url(yolKimlikli("davet", kodOzet)).delete().build(), "silindi")

    override suspend fun varsayilanHak(token: Int): Sonuc<Unit> =
        ana.bosCagir(post(yol("ayar"), VarsayilanHakIstegi.serializer(), VarsayilanHakIstegi(token)))

    override suspend fun basvurular(): Sonuc<BasvurularYaniti> =
        ana.cagir(Request.Builder().url(yol("basvurular")).build(), BasvurularYaniti.serializer())

    override suspend fun basvuruKarar(id: String, karar: String, bildir: Boolean): Sonuc<BasvuruKarari> =
        ana.cagirIsle(post(yolKimlikli("basvuru", id), BasvuruKararIstegi.serializer(), BasvuruKararIstegi(karar, bildir))) {
            KaanJson.decodeFromString(BasvuruKarari.serializer(), it)
        }

    override suspend fun kontenjan(n: Int): Sonuc<Kontenjan> =
        ana.cagirIsle(post(yol("basvuru-kontenjan"), KontenjanIstegi.serializer(), KontenjanIstegi(n))) {
            KaanJson.decodeFromString(KontenjanYaniti.serializer(), it).kontenjan
        }

    override suspend fun basvuruSil(id: String): Sonuc<Unit> =
        bayrakliCagir(Request.Builder().url(yolKimlikli("basvuru", id)).delete().build(), "silindi")
}
