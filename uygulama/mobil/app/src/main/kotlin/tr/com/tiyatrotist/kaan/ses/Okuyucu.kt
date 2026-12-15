// Cihaz içi Türkçe sesle cümle cümle sesli okuma: TextToSpeech sarmalayıcısı. Ağ gerektiren ses asla seçilmez (KVKK).
package tr.com.tiyatrotist.kaan.ses

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import java.util.Locale
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

enum class OkuyucuDurumu { HAZIRLANIYOR, HAZIR, VERI_YOK, CEVRIMDISI_SES_YOK }

private val TR = Locale("tr", "TR")

/** Çağrılar ana iş parçacığında yapılır; söyleyiş geri çağrıları bağlayıcı (binder) iş parçacığından gelir. */
class Okuyucu(context: Context) {
    private val context = context.applicationContext
    private val _durum = MutableStateFlow(OkuyucuDurumu.HAZIRLANIYOR)
    val durum: StateFlow<OkuyucuDurumu> = _durum.asStateFlow()
    private val _okuyor = MutableStateFlow(false)
    val okuyor: StateFlow<Boolean> = _okuyor.asStateFlow()

    private val kilit = Any()
    private val bekleyenler = mutableSetOf<String>() // sus() sonrası geç gelen onDone eski kimliği bulamaz, sayaç eksiye düşmez
    private val sayac = AtomicInteger()
    private val sesYoneticisi = this.context.getSystemService(AudioManager::class.java)
    private var odak: AudioFocusRequest? = null
    private var tts: TextToSpeech? = null
    private var baslatildi = false // TextToSpeech motoru ayağa kalktı mı
    @Volatile private var hiz = 1.0f

    private val ozellikler = AudioAttributes.Builder()
        .setUsage(AudioAttributes.USAGE_ASSISTANT)
        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
        .build()

    private val ilerleme = object : UtteranceProgressListener() {
        override fun onStart(utteranceId: String?) = Unit
        override fun onDone(utteranceId: String?) = bitti(utteranceId)
        override fun onStop(utteranceId: String?, interrupted: Boolean) = bitti(utteranceId)
        override fun onError(utteranceId: String?, errorCode: Int) = bitti(utteranceId)

        @Deprecated("Deprecated in Java")
        override fun onError(utteranceId: String?) = bitti(utteranceId)
    }

    init {
        tts = TextToSpeech(this.context) { kod ->
            if (kod == TextToSpeech.SUCCESS) {
                baslatildi = true
                sesSec()
            } else {
                _durum.value = OkuyucuDurumu.CEVRIMDISI_SES_YOK
            }
        }
    }

    /** Türkçe dili ve en iyi çevrimdışı sesi seçer; bulunamazsa durum buna göre kalır. */
    private fun sesSec() {
        val t = tts ?: return
        t.setOnUtteranceProgressListener(ilerleme)
        t.setAudioAttributes(ozellikler)
        if (t.setLanguage(TR) == TextToSpeech.LANG_MISSING_DATA) {
            _durum.value = OkuyucuDurumu.VERI_YOK
            return
        }
        val ses = try { // bazı motorlarda voices/features null ya da istisna olabilir
            t.voices.orEmpty()
                .filter {
                    it.locale.language == "tr" && !it.isNetworkConnectionRequired &&
                        TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED !in it.features.orEmpty()
                }
                .maxByOrNull { it.quality }
        } catch (e: RuntimeException) {
            null
        }
        if (ses == null || t.setVoice(ses) != TextToSpeech.SUCCESS) {
            _durum.value = OkuyucuDurumu.CEVRIMDISI_SES_YOK
            return
        }
        t.setSpeechRate(hiz)
        _durum.value = OkuyucuDurumu.HAZIR
    }

    /** Ses verisi indirildikten sonra (ayarlar açılınca) seçimi yeniden dener. */
    fun yenile() {
        if (baslatildi && (_durum.value == OkuyucuDurumu.VERI_YOK || _durum.value == OkuyucuDurumu.CEVRIMDISI_SES_YOK)) sesSec()
    }

    fun hizAyarla(hiz: Float) {
        this.hiz = hiz
        if (_durum.value == OkuyucuDurumu.HAZIR) tts?.setSpeechRate(hiz)
    }

    fun sirayaEkle(cumle: String) {
        val t = tts ?: return
        if (_durum.value != OkuyucuDurumu.HAZIR || cumle.isBlank()) return
        val kimlik = "k${sayac.getAndIncrement()}"
        synchronized(kilit) {
            if (bekleyenler.isEmpty()) odakIste()
            bekleyenler += kimlik
            _okuyor.value = true
        }
        if (t.speak(cumle, TextToSpeech.QUEUE_ADD, null, kimlik) != TextToSpeech.SUCCESS) bitti(kimlik)
    }

    fun sus() {
        tts?.stop()
        synchronized(kilit) {
            bekleyenler.clear()
            _okuyor.value = false
            odakBirak()
        }
    }

    fun veriIndir() {
        try {
            context.startActivity(Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (e: ActivityNotFoundException) { // veri yükleyici yok: durum satırı olduğu gibi kalır
        }
    }

    fun kapat() {
        sus()
        tts?.shutdown()
        tts = null
    }

    private fun bitti(kimlik: String?) = synchronized(kilit) {
        if (kimlik != null && bekleyenler.remove(kimlik) && bekleyenler.isEmpty()) {
            _okuyor.value = false
            odakBirak()
        }
    }

    private fun odakIste() {
        val istek = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
            .setAudioAttributes(ozellikler)
            .build()
        sesYoneticisi.requestAudioFocus(istek)
        odak = istek
    }

    private fun odakBirak() {
        odak?.let { sesYoneticisi.abandonAudioFocusRequest(it) }
        odak = null
    }
}
