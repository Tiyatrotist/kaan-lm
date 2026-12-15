// Tek harflik "K" simgesi (Kaan'ın sohbet etiketi): durum kolları oynatır, hatada sarsılır; taş dolgulu.
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.unit.IntSize
import tr.com.tiyatrotist.kaan.mantik.tas.KDurumu
import tr.com.tiyatrotist.kaan.mantik.tas.LogoGeometri
import tr.com.tiyatrotist.kaan.mantik.tas.kKolAcilari
import kotlin.math.min

private val sallaP = floatArrayOf(0f, 0.2f, 0.45f, 0.7f, 1f)
private val sallaDp = floatArrayOf(0f, -3f, 3f, -2f, 0f)
internal val easeCikis = CubicBezierEasing(0.2f, 0.8f, 0.2f, 1f)

/** hareket.css `salla`: p (0..1) için translateX dp; her aralıkta ease-cikis. */
private fun salla(p: Float): Float {
    for (i in 1 until sallaP.size) {
        if (p <= sallaP[i]) {
            val k = easeCikis.transform((p - sallaP[i - 1]) / (sallaP[i] - sallaP[i - 1]))
            return sallaDp[i - 1] + (sallaDp[i] - sallaDp[i - 1]) * k
        }
    }
    return 0f
}

@Composable
fun KSimgesi(durum: KDurumu, tohum: Int, modifier: Modifier = Modifier) {
    val kutu = LogoGeometri.kSimgeKutusu
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) }
    var boyut by remember { mutableStateOf(IntSize.Zero) }
    val dokular = tasDokulari(tohum, boyut, 1)
    val hareketli = !kapali && (durum == KDurumu.DUSUN || durum == KDurumu.YAZ)
    val saat = kareSaati(aktif = hareketli, hizliMs = Long.MAX_VALUE, anahtar = durum) // her durum 0'dan başlar
    val sars = remember { Animatable(0f) }
    LaunchedEffect(durum, kapali) {
        sars.snapTo(0f)
        if (durum == KDurumu.HATA && !kapali) sars.animateTo(1f, tween(500, easing = LinearEasing))
    }
    val vurgu = LocalKaanRenk.current.vurgu
    Box(
        modifier
            .aspectRatio(kutu.g / kutu.y)
            .clearAndSetSemantics { } // süs simgesi
            .graphicsLayer { translationX = salla(sars.value) * density }
            .onSizeChanged { boyut = it }
            .drawBehind {
                val olcek = min(size.width / kutu.g, size.height / kutu.y)
                val (ust, alt) = kKolAcilari(durum, if (hareketli) saat.zaman - saat.bas else 0L)
                // kısıtlar en-boy oranından dar ise simge ortalanır
                val dx = (size.width - kutu.g * olcek) / 2
                val dy = (size.height - kutu.y * olcek) / 2
                val yol = cokgenYolu(LogoGeometri.kCokgenleri(ust, alt)) {
                    Offset((it.x - kutu.x0) * olcek + dx, (it.y - kutu.y0) * olcek + dy)
                }
                clipPath(yol) {
                    if (dokular == null) drawRect(vurgu) else tasBoya(dokular, 0.0, 0L)
                }
            },
    )
}
