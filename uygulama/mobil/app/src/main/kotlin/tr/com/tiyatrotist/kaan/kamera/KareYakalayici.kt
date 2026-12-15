// Yaş doğrulaması için ön kamera: önizleme + en çok 200 ms'de bir küçük JPEG kare; kareler yalnız bellekte, diske yazılmaz.
package tr.com.tiyatrotist.kaan.kamera

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.os.SystemClock
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.core.content.ContextCompat
import androidx.lifecycle.LifecycleOwner
import java.io.ByteArrayOutputStream
import java.util.concurrent.Executors
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.receiveAsFlow

private const val KARE_ARALIGI_MS = 200L
private const val KARE_GENISLIGI = 480
private const val JPEG_KALITESI = 80

/** Tek kullanımlık: [baglan] ile başlar, [kapat] ile biter. Yeni kare gelince işlenmemiş eski kare atılır (yalnız en yeni kalır). */
class KareYakalayici(private val context: Context, private val yasamDongusu: LifecycleOwner) {
    private val kanal = Channel<ByteArray>(Channel.CONFLATED)
    private val yurutucu = Executors.newSingleThreadExecutor()
    private var saglayici: ProcessCameraProvider? = null
    private var analiz: ImageAnalysis? = null
    private var kapandi = false
    private var sonKare = 0L

    fun kareler(): Flow<ByteArray> = kanal.receiveAsFlow()

    /** Önizlemeyi [onizleme]ye bağlar ve kare analizini başlatır; ön kamera yoksa ya da açılamazsa [hata] çağrılır. */
    fun baglan(onizleme: PreviewView, hata: (kameraYok: Boolean) -> Unit) {
        val gelecek = ProcessCameraProvider.getInstance(context)
        gelecek.addListener({
            if (kapandi) return@addListener
            val s = try { gelecek.get() } catch (e: Exception) { hata(false); return@addListener }
            if (!s.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA)) { hata(true); return@addListener }
            val goruntu = Preview.Builder().build().also { it.surfaceProvider = onizleme.surfaceProvider }
            val yeniAnaliz = ImageAnalysis.Builder()
                .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                .build()
                .also { it.setAnalyzer(yurutucu, ::cozumle) }
            try {
                s.unbindAll()
                s.bindToLifecycle(yasamDongusu, CameraSelector.DEFAULT_FRONT_CAMERA, goruntu, yeniAnaliz)
                saglayici = s
                analiz = yeniAnaliz
            } catch (e: Exception) {
                hata(false)
            }
        }, ContextCompat.getMainExecutor(context))
    }

    /** Ana iş parçacığında çağrılır: kamerayı bırakır, kare akışını kapatır. */
    fun kapat() {
        kapandi = true
        analiz?.clearAnalyzer()
        saglayici?.unbindAll()
        saglayici = null
        analiz = null
        kanal.close()
        yurutucu.shutdown()
    }

    private fun cozumle(kare: ImageProxy) {
        try {
            val simdi = SystemClock.elapsedRealtime()
            if (simdi - sonKare < KARE_ARALIGI_MS) return
            sonKare = simdi
            kanal.trySend(jpegYap(kare))
        } catch (e: CancellationException) {
            throw e
        } catch (e: Throwable) {
            // bellek yetmezliği vb.: kare atılır, akış sürer
        } finally {
            kare.close()
        }
    }

    // Aynalama yok: sunucu yön kalibrasyonunu kendisi yapar.
    private fun jpegYap(kare: ImageProxy): ByteArray {
        val ham = kare.toBitmap()
        val derece = kare.imageInfo.rotationDegrees
        val dondurulmusGenislik = if (derece % 180 == 0) ham.width else ham.height
        val olcek = minOf(1f, KARE_GENISLIGI.toFloat() / dondurulmusGenislik)
        val matris = Matrix().apply { postRotate(derece.toFloat()); postScale(olcek, olcek) }
        val son = Bitmap.createBitmap(ham, 0, 0, ham.width, ham.height, matris, true)
        val cikti = ByteArrayOutputStream()
        son.compress(Bitmap.CompressFormat.JPEG, JPEG_KALITESI, cikti)
        if (son !== ham) son.recycle()
        ham.recycle()
        return cikti.toByteArray()
    }
}
