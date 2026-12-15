// Cihaz içi konuşma tanıma: tek SpeechRecognizer, olaylar SesDurumu'na akar. Ses buluta gitmez; ses ve metin loglanmaz.
package tr.com.tiyatrotist.kaan.ses

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognitionSupport
import android.speech.RecognitionSupportCallback
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import androidx.core.content.ContextCompat
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.math.roundToInt
import tr.com.tiyatrotist.kaan.mantik.SesDurumu
import tr.com.tiyatrotist.kaan.mantik.SesHatasi
import tr.com.tiyatrotist.kaan.mantik.SesOlayi
import tr.com.tiyatrotist.kaan.mantik.isle
import tr.com.tiyatrotist.kaan.mantik.duzeyOlcekle
import tr.com.tiyatrotist.kaan.mantik.sesHatasi
import kotlin.coroutines.resume

enum class PaketDurumu { KURULU, INDIRILEBILIR, INDIRILIYOR, DESTEKLENMIYOR }

private const val PAKET_ZAMAN_ASIMI_MS = 5_000L

/** Tüm çağrılar ana iş parçacığında yapılır. Bulut yedeği yoktur: cihaz içi tanıma yoksa özellik kapanır. */
class Dinleyici(context: Context) {
    private val context = context.applicationContext
    private val _durum = MutableStateFlow<SesDurumu>(SesDurumu.Bosta)
    val durum: StateFlow<SesDurumu> = _durum.asStateFlow()

    private var taniyiciNesnesi: SpeechRecognizer? = null

    private val niyet = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
        putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
        putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
        putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
    }

    private fun olay(o: SesOlayi) = _durum.update { it.isle(o) }

    /** Dinleyici geri çağrıları: iptal/bitişten sonra geç gelen hata, düzey ve kısmi sonuç sayfayı yeniden açmasın. */
    private fun gelen(o: SesOlayi) {
        val d = _durum.value
        val bitmis = d is SesDurumu.Bosta || d is SesDurumu.Bitti
        if (bitmis && (o is SesOlayi.HataOldu || o is SesOlayi.Duzey || o is SesOlayi.KismiSonuc)) return
        olay(o)
    }

    /** Hazırlık zaman aşımı: `onReadyForSpeech` gelmediyse hata olarak sayılır. */
    fun hazirlikZamanAsimi() {
        if (_durum.value !is SesDurumu.Hazirlaniyor) return
        taniyiciNesnesi?.destroy() // hiç hazır olmayan örnek büyük olasılıkla ölü; sonraki deneme yenisini kursun
        taniyiciNesnesi = null
        olay(SesOlayi.HataOldu(SesHatasi.DIGER))
    }

    private fun ilkSonuc(b: Bundle?): String? =
        b?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()

    private val dinleyici = object : RecognitionListener {
        override fun onReadyForSpeech(params: Bundle?) = gelen(SesOlayi.Hazir)
        override fun onBeginningOfSpeech() = Unit
        // Düzey 0,1 adıma yuvarlanır: aynı değer StateFlow'da atlanır, ekran her geri çağrıda yeniden çizilmez.
        override fun onRmsChanged(rmsdB: Float) {
            val adim = (duzeyOlcekle(rmsdB) * 10).roundToInt() / 10f
            gelen(SesOlayi.Duzey(adim * 12f - 2f))
        }
        override fun onBufferReceived(buffer: ByteArray?) = Unit
        override fun onEndOfSpeech() = gelen(SesOlayi.KonusmaBitti)
        override fun onError(error: Int) {
            // 5 CLIENT, 11 SERVER_DISCONNECTED: örnek ölü; bir sonraki denemede yenisi kurulsun.
            if (error == SpeechRecognizer.ERROR_CLIENT || error == SpeechRecognizer.ERROR_SERVER_DISCONNECTED) {
                taniyiciNesnesi?.destroy()
                taniyiciNesnesi = null
            }
            gelen(SesOlayi.HataOldu(sesHatasi(error)))
        }
        override fun onResults(results: Bundle?) = gelen(SesOlayi.Sonuc(ilkSonuc(results).orEmpty()))
        override fun onPartialResults(partialResults: Bundle?) {
            ilkSonuc(partialResults)?.let { gelen(SesOlayi.KismiSonuc(it)) }
        }
        override fun onEvent(eventType: Int, params: Bundle?) = Unit
    }

    /** Yalnız cihaz içi tanıyıcı kurulur; `createSpeechRecognizer` (bulut olabilir) kullanılmaz. */
    private fun taniyici(): SpeechRecognizer = taniyiciNesnesi ?: SpeechRecognizer.createOnDeviceSpeechRecognizer(context).also {
        it.setRecognitionListener(dinleyici)
        taniyiciNesnesi = it
    }

    /** Bazı cihazlar geri çağrıyı hiç çağırmaz: zaman aşımında KURULU varsayılır, gerçek hata `basla()` akışından gelir. */
    suspend fun paketDurumu(): PaketDurumu {
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(context)) return PaketDurumu.DESTEKLENMIYOR
        return withTimeoutOrNull(PAKET_ZAMAN_ASIMI_MS) {
            suspendCancellableCoroutine { devam ->
                taniyici().checkRecognitionSupport(
                    niyet,
                    ContextCompat.getMainExecutor(context),
                    object : RecognitionSupportCallback {
                        override fun onSupportResult(destek: RecognitionSupport) {
                            val d = when {
                                destek.installedOnDeviceLanguages.any(::turkce) -> PaketDurumu.KURULU
                                destek.pendingOnDeviceLanguages.any(::turkce) -> PaketDurumu.INDIRILIYOR
                                destek.supportedOnDeviceLanguages.any(::turkce) -> PaketDurumu.INDIRILEBILIR
                                else -> PaketDurumu.DESTEKLENMIYOR
                            }
                            devam.resume(d)
                        }

                        override fun onError(error: Int) = devam.resume(PaketDurumu.KURULU)
                    },
                )
            }
        } ?: PaketDurumu.KURULU
    }

    private fun turkce(dil: String) = dil.startsWith("tr", ignoreCase = true)

    fun paketIndir() {
        if (SpeechRecognizer.isOnDeviceRecognitionAvailable(context)) taniyici().triggerModelDownload(niyet)
    }

    fun basla() {
        if (_durum.value is SesDurumu.Hazirlaniyor || _durum.value is SesDurumu.Dinliyor || _durum.value is SesDurumu.Cozuluyor) return
        olay(SesOlayi.Basla)
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(context)) {
            olay(SesOlayi.HataOldu(SesHatasi.DESTEK_YOK))
            return
        }
        try {
            taniyici().startListening(niyet)
        } catch (e: SecurityException) {
            olay(SesOlayi.HataOldu(SesHatasi.IZIN_YOK))
        } catch (e: RuntimeException) {
            olay(SesOlayi.HataOldu(SesHatasi.DIGER))
        }
    }

    /** Konuşmayı bitirir; sonuç `onResults` ile gelir. */
    fun bitir() {
        taniyiciNesnesi?.stopListening()
    }

    fun iptal() {
        taniyiciNesnesi?.cancel()
        olay(SesOlayi.Iptal)
    }

    fun kapat() {
        taniyiciNesnesi?.destroy()
        taniyiciNesnesi = null
        olay(SesOlayi.Iptal)
    }
}
