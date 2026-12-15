// KaanIstemci'nin OkHttp uygulaması: çerez oturumu, JSON çağrıları ve SSE sohbet akışı. Mesaj içeriği ve çerez asla loglanmaz.
package tr.com.tiyatrotist.kaan.ag

import android.content.Context
import android.os.Build
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.buffer
import kotlinx.coroutines.flow.callbackFlow
import kotlin.coroutines.resume
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.serialization.KSerializer
import kotlinx.serialization.Serializable
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.sse.EventSource
import okhttp3.sse.EventSourceListener
import okhttp3.sse.EventSources
import tr.com.tiyatrotist.kaan.BuildConfig
import tr.com.tiyatrotist.kaan.mantik.AkisOlayi
import tr.com.tiyatrotist.kaan.mantik.BILINMEYEN_HATA
import tr.com.tiyatrotist.kaan.mantik.BasvuruDogrulaYaniti
import tr.com.tiyatrotist.kaan.mantik.BasvuruIstegi
import tr.com.tiyatrotist.kaan.mantik.BasvuruYaniti
import tr.com.tiyatrotist.kaan.mantik.BenYaniti
import tr.com.tiyatrotist.kaan.mantik.CihazListesi
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.Hata
import tr.com.tiyatrotist.kaan.mantik.KOPMA_HATASI
import tr.com.tiyatrotist.kaan.mantik.KareYaniti
import tr.com.tiyatrotist.kaan.mantik.KaanJson
import tr.com.tiyatrotist.kaan.mantik.ModelBilgisi
import tr.com.tiyatrotist.kaan.mantik.PaylasimIstegi
import tr.com.tiyatrotist.kaan.mantik.PaylasimKaydi
import tr.com.tiyatrotist.kaan.mantik.PaylasimSonucu
import tr.com.tiyatrotist.kaan.mantik.Saglik
import tr.com.tiyatrotist.kaan.mantik.SohbetIstegi
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.YasBaslangic
import tr.com.tiyatrotist.kaan.mantik.benCoz
import tr.com.tiyatrotist.kaan.mantik.hataGovdesiCoz
import tr.com.tiyatrotist.kaan.mantik.olayCoz
import java.io.IOException
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

@Serializable
private data class DavetIstegi(val kod: String)

@Serializable
private data class RizaIstegi(val degerlendirme: Boolean, val egitim: Boolean)

@Serializable
private data class DogrulaIstegi(val jeton: String)

@Serializable
private data class YasIstegi(val riza: Boolean = true)

@Serializable
private data class PaylasimListesi(val kayitlar: List<PaylasimKaydi> = emptyList())

private const val YAS_KARE_EN_AZ = 1_000
private const val YAS_KARE_EN_COK = 400_000

class OkHttpKaanIstemci(
    context: Context,
    internal val tabanAdres: String = BuildConfig.API_TABANI,
) : KaanIstemci {
    private val kavanoz = KaliciCerezKavanozu(context, tabanAdres)
    private val kullaniciAjani = "KaanAndroid/${BuildConfig.VERSION_NAME} (Android ${Build.VERSION.RELEASE})"

    private val istemci: OkHttpClient = OkHttpClient.Builder()
        .cookieJar(kavanoz)
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .writeTimeout(15, TimeUnit.SECONDS)
        .addInterceptor { zincir ->
            zincir.proceed(zincir.request().newBuilder().header("User-Agent", kullaniciAjani).build())
        }
        .build()

    // Akışta kapı 20 sn'de bir nabız (": canli") yollar; 90 sn sessizlik yarı açık bağlantıdır, onFailure KOPMA sayar.
    // Bağlantı havuzu ve çerez kavanozu istemciyle ortak.
    private val sohbetIstemcisi: OkHttpClient = istemci.newBuilder().readTimeout(90, TimeUnit.SECONDS).build()

    internal val jsonTuru = "application/json; charset=utf-8".toMediaType()

    override suspend fun davetleGir(kod: String): Sonuc<HakBilgisi> =
        cagir(
            Request.Builder().url("$tabanAdres/oturum/davet")
                .post(KaanJson.encodeToString(DavetIstegi.serializer(), DavetIstegi(kod)).toRequestBody(jsonTuru))
                .build(),
            HakBilgisi.serializer(),
        )

    override suspend fun ben(): Sonuc<BenYaniti> =
        cagirIsle(Request.Builder().url("$tabanAdres/ben").build(), ::benCoz)

    override suspend fun cihazlar(): Sonuc<CihazListesi> =
        cagir(Request.Builder().url("$tabanAdres/oturum/cihazlar").build(), CihazListesi.serializer())

    override suspend fun cihazCikar(id: String): Sonuc<Unit> =
        bosCagir(Request.Builder().url("$tabanAdres/oturum/cihaz/$id").delete().build())

    override suspend fun rizaGonder(degerlendirme: Boolean, egitim: Boolean): Sonuc<Unit> =
        bosCagir(
            Request.Builder().url("$tabanAdres/riza")
                .post(KaanJson.encodeToString(RizaIstegi.serializer(), RizaIstegi(degerlendirme, egitim)).toRequestBody(jsonTuru))
                .build(),
        )

    override suspend fun paylas(i: PaylasimIstegi): Sonuc<PaylasimSonucu> =
        cagir(
            Request.Builder().url("$tabanAdres/paylas")
                .post(KaanJson.encodeToString(PaylasimIstegi.serializer(), i).toRequestBody(jsonTuru))
                .build(),
            PaylasimSonucu.serializer(),
        )

    override suspend fun paylasimlar(): Sonuc<List<PaylasimKaydi>> =
        when (val s = cagir(Request.Builder().url("$tabanAdres/paylas").build(), PaylasimListesi.serializer())) {
            is Sonuc.Basarili -> Sonuc.Basarili(s.deger.kayitlar)
            is Sonuc.Basarisiz -> s
        }

    override suspend fun paylasimSil(id: Long): Sonuc<Unit> =
        bosCagir(Request.Builder().url("$tabanAdres/paylas/$id").delete().build())

    override suspend fun tumPaylasimlariSil(): Sonuc<Unit> =
        bosCagir(Request.Builder().url("$tabanAdres/paylas").delete().build())

    override suspend fun basvur(i: BasvuruIstegi): Sonuc<String> =
        cagirIsle(
            Request.Builder().url("$tabanAdres/basvuru")
                .post(KaanJson.encodeToString(BasvuruIstegi.serializer(), i).toRequestBody(jsonTuru))
                .build(),
        ) { KaanJson.decodeFromString(BasvuruYaniti.serializer(), it).mesaj }

    override suspend fun basvuruDogrula(jeton: String): Sonuc<String> =
        cagirIsle(
            Request.Builder().url("$tabanAdres/basvuru/dogrula")
                .post(KaanJson.encodeToString(DogrulaIstegi.serializer(), DogrulaIstegi(jeton)).toRequestBody(jsonTuru))
                .build(),
        ) { KaanJson.decodeFromString(BasvuruDogrulaYaniti.serializer(), it).durum }

    override suspend fun yasBaslat(): Sonuc<YasBaslangic> =
        cagir(
            Request.Builder().url("$tabanAdres/yas/baslat")
                .post(KaanJson.encodeToString(YasIstegi.serializer(), YasIstegi()).toRequestBody(jsonTuru))
                .build(),
            YasBaslangic.serializer(),
        )

    override suspend fun yasKare(oturum: String, jpeg: ByteArray): Sonuc<KareYaniti> {
        if (jpeg.size < YAS_KARE_EN_AZ || jpeg.size > YAS_KARE_EN_COK) return Sonuc.Basarisiz(Hata("gecersiz_kare", "Kare okunamadı."))
        val url = "$tabanAdres/yas/kare".toHttpUrl().newBuilder().addQueryParameter("o", oturum).build()
        return cagir(Request.Builder().url(url).post(jpeg.toRequestBody("image/jpeg".toMediaType())).build(), KareYaniti.serializer())
    }

    override suspend fun cikis() {
        try {
            withContext(Dispatchers.IO) {
                val istek = Request.Builder().url("$tabanAdres/oturum/cikis")
                    .post(ByteArray(0).toRequestBody(null)).build()
                istemci.newCall(istek).execute().close()
            }
        } catch (e: IOException) {
            // Çıkışta ağ hatası yutulur; yerel oturum yine de silinir.
        } finally {
            kavanoz.temizle()
        }
    }

    override suspend fun saglik(): Sonuc<Saglik> =
        cagir(Request.Builder().url("$tabanAdres/saglik").build(), Saglik.serializer())

    override suspend fun model(): Sonuc<ModelBilgisi> =
        cagir(Request.Builder().url("$tabanAdres/model").build(), ModelBilgisi.serializer())

    override val yonetim: YonetimIstemci by lazy { OkHttpYonetimIstemci(this) }

    override fun oturumVar(): Boolean = kavanoz.gecerliVar()

    override fun sohbet(istek: SohbetIstegi): Flow<AkisOlayi> = callbackFlow {
        val govde: RequestBody = KaanJson
            .encodeToString(SohbetIstegi.serializer(), istek)
            .toRequestBody(jsonTuru)
        val http = Request.Builder().url("$tabanAdres/sohbet").post(govde).build()
        val sonYayildi = AtomicBoolean(false) // Bitti ya da HataOlayi gitti mi

        val dinleyici = object : EventSourceListener() {
            override fun onOpen(eventSource: EventSource, response: Response) {
                if (response.header("X-Kapi-Kirpildi") == "1") trySend(AkisOlayi.Kirpildi)
            }

            override fun onEvent(eventSource: EventSource, id: String?, type: String?, data: String) {
                val olay = olayCoz(data) ?: return
                if (olay is AkisOlayi.Bitti || olay is AkisOlayi.HataOlayi) sonYayildi.set(true)
                trySend(olay)
            }

            override fun onFailure(eventSource: EventSource, t: Throwable?, response: Response?) {
                if (sonYayildi.compareAndSet(false, true)) {
                    val hata = if (response != null && !response.isSuccessful) {
                        hataGovdesiCoz(try { response.body?.string() } catch (e: IOException) { null })
                    } else {
                        KOPMA_HATASI
                    }
                    trySend(AkisOlayi.HataOlayi(hata))
                }
                close()
            }

            override fun onClosed(eventSource: EventSource) {
                // Bitti/hata gelmeden kapandıysa sohbet "yazıyor"da takılmasın.
                if (sonYayildi.compareAndSet(false, true)) trySend(AkisOlayi.HataOlayi(KOPMA_HATASI))
                close()
            }
        }

        val kaynak = EventSources.createFactory(sohbetIstemcisi).newEventSource(http, dinleyici)
        awaitClose { kaynak.cancel() }
    }.buffer(Channel.UNLIMITED) // yavaş toplayıcıda Bitti/HataOlayi düşmesin

    internal suspend fun <T> cagir(istek: Request, s: KSerializer<T>): Sonuc<T> =
        cagirIsle(istek) { KaanJson.decodeFromString(s, it) }

    /** Küçük başarı gövdesi (örn. {"silinen":1}) yok sayılır; hata zarfı yine eşlenir. */
    internal suspend fun bosCagir(istek: Request): Sonuc<Unit> = cagirIsle(istek) { }

    /** İsteği çalıştırır; 2xx gövdesini [coz] ile çözer, diğerlerinde sunucu hata zarfını okur. */
    internal suspend fun <T> cagirIsle(istek: Request, coz: (String) -> T): Sonuc<T> =
        cagirYanit(istek) { coz(it.body?.string().orEmpty()) }

    /** Yanıt gövdesi ham bayt olarak (örn. CSV; BOM korunur). */
    internal suspend fun baytCagir(istek: Request): Sonuc<ByteArray> =
        cagirYanit(istek) { it.body?.bytes() ?: ByteArray(0) }

    private suspend fun <T> cagirYanit(istek: Request, oku: (Response) -> T): Sonuc<T> = withContext(Dispatchers.IO) {
        // İptalde çağrı kesilir: bloklayan execute/okuma IOException ile döner, sonuç yok sayılır.
        suspendCancellableCoroutine<Sonuc<T>> { k ->
            val cagri = istemci.newCall(istek)
            k.invokeOnCancellation { cagri.cancel() }
            k.resume(
                try {
                    cagri.execute().use { yanit ->
                        if (!yanit.isSuccessful) return@use Sonuc.Basarisiz(hataGovdesiCoz(yanit.body?.string()))
                        try {
                            Sonuc.Basarili(oku(yanit))
                        } catch (e: IllegalArgumentException) { // SerializationException dahil
                            Sonuc.Basarisiz(BILINMEYEN_HATA)
                        }
                    }
                } catch (e: IOException) {
                    Sonuc.Basarisiz(KOPMA_HATASI)
                },
            )
        }
    }
}
