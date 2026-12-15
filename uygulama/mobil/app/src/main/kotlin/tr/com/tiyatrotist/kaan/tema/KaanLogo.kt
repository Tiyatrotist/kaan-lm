// "Kaan" yazısı: dört harf taş dolgulu, açılışta harfler tek tek yükselir; çokgen -> Path yardımcıları KSimgesi ile ortak.
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.IntSize
import tr.com.tiyatrotist.kaan.mantik.tas.Cokgen
import tr.com.tiyatrotist.kaan.mantik.tas.Harf
import tr.com.tiyatrotist.kaan.mantik.tas.HarfGirisi
import tr.com.tiyatrotist.kaan.mantik.tas.LogoGeometri
import tr.com.tiyatrotist.kaan.mantik.tas.Nokta
import tr.com.tiyatrotist.kaan.mantik.tas.harfGirisi
import kotlin.math.min

/** Girişin ilk 1,7 sn'si her kare çizilir (sitedeki gibi); harf i, 950 + 110 × i ms'de biter. */
private const val GIRIS_KARE_MS = 1700L

/** Çokgenleri TEK yolda birleştirir (hepsi aynı yönde, nonzero): ayrı doldurmadaki kenar dişi olmaz. */
internal fun cokgenYolu(cokgenler: List<Cokgen>, donustur: (Nokta) -> Offset): Path = Path().apply {
    for (c in cokgenler) {
        c.noktalar.forEachIndexed { i, n ->
            val o = donustur(n)
            if (i == 0) moveTo(o.x, o.y) else lineTo(o.x, o.y)
        }
        close()
    }
}

/** Harf yolu; deliği (a'nın elması) Path.combine(Difference) ile çıkarır — sap ile sekizgen çakıştığı için EvenOdd olmaz. */
private fun harfYolu(h: Harf, donustur: (Nokta) -> Offset): Path {
    val dolgu = cokgenYolu(h.dolgu, donustur)
    return if (h.delik.isEmpty()) dolgu else Path.combine(PathOperation.Difference, dolgu, cokgenYolu(h.delik, donustur))
}

@Composable
fun KaanLogo(modifier: Modifier = Modifier, tohum: Int, girisAnimasyonu: Boolean) {
    val kutu = LogoGeometri.kutu
    val harfler = remember { LogoGeometri.harfler() }
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) }
    val giris = girisAnimasyonu && !kapali
    var boyut by remember { mutableStateOf(IntSize.Zero) }
    val dokular = tasDokulari(tohum, boyut, if (kapali) 1 else 2)
    val saat = kareSaati(aktif = !kapali && dokular != null, hizliMs = if (giris) GIRIS_KARE_MS else 0L)
    val faz = remember(tohum) { tasFazi(tohum) }
    val vurgu = LocalKaanRenk.current.vurgu
    Box(
        modifier
            .aspectRatio(kutu.g / kutu.y)
            .semantics { contentDescription = "Kaan" }
            .onSizeChanged { boyut = it }
            .drawWithCache {
                val olcek = min(size.width / kutu.g, size.height / kutu.y)
                val tam = HarfGirisi(0f, 1f, 1f)
                // harf i, giriş durumu g ile: gorunum.js girisliHarf (merkez (35,100) çevresinde ölçek, aşağıdan kayma)
                fun donustur(h: Harf, g: HarfGirisi): (Nokta) -> Offset = { n ->
                    val m = LogoGeometri.girisMerkezi
                    Offset(
                        ((n.x - m.x) * g.olcek + h.kayma + m.x - kutu.x0) * olcek,
                        ((n.y - m.y) * g.olcek + m.y + g.yOfset - kutu.y0) * olcek,
                    )
                }
                val durgun = harfler.map { harfYolu(it, donustur(it, tam)) }
                onDrawBehind {
                    val gecen = if (giris) saat.zaman - saat.bas else Long.MAX_VALUE / 2
                    if (giris && dokular == null) return@onDrawBehind // doku gelene dek harfler görünmez
                    harfler.forEachIndexed { i, h ->
                        val g = harfGirisi(i, gecen)
                        if (g.alfa <= 0f) return@forEachIndexed
                        val yol = if (gecen >= 950L + 110L * i) durgun[i] else harfYolu(h, donustur(h, g))
                        clipPath(yol) {
                            if (dokular == null) drawRect(vurgu) else tasBoya(dokular, faz, saat.zaman, g.alfa)
                        }
                    }
                }
            },
    )
}
