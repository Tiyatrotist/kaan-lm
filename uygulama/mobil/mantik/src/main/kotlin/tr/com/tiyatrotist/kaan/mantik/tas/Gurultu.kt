// Taş motorunun rastgele ve gürültü yapı taşları (sitedeki tas.js'in birebir aktarımı; JS'in 32 bit tamsayı işlemleri korunur).
package tr.com.tiyatrotist.kaan.mantik.tas

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.sin
import kotlin.math.sqrt

/** FNV-1a 32 bit; sitedeki `tohumdan` (JS'te `>>> 0` ile işaretsiz, burada aynı bitler işaretli Int). */
fun tohumdan(metin: String): Int {
    var h = 2166136261L.toInt()
    for (c in metin) {
        h = h xor c.code
        h *= 16777619
    }
    return h
}

/** Sitedeki mulberry32: [0,1) aralığında Double üretir. */
class Mulberry32(tohum: Int) {
    private var a = tohum

    fun sonraki(): Double {
        a += 0x6D2B79F5
        var t = (a xor (a ushr 15)) * (1 or a)
        t = (t + (t xor (t ushr 7)) * (61 or t)) xor t
        return (t xor (t ushr 14)).toLong().and(0xFFFFFFFFL).toDouble() / 4294967296.0
    }
}

/** Döşenebilir gradyan gürültüsü (n×n ızgara); çıktı ≈ [-1,1]. Gradyanlar JS'teki gibi Float32. */
class Gurultu(private val n: Int, tohum: Int) {
    private val gx = FloatArray(n * n)
    private val gy = FloatArray(n * n)

    init {
        val r = Mulberry32(tohum)
        for (i in 0 until n * n) {
            val a = r.sonraki() * PI * 2
            gx[i] = cos(a).toFloat()
            gy[i] = sin(a).toFloat()
        }
    }

    fun ornek(x: Double, y: Double): Double {
        val xi = floor(x).toInt()
        val yi = floor(y).toInt()
        val xf = x - xi
        val yf = y - yi
        val x0 = ((xi % n) + n) % n
        val y0 = ((yi % n) + n) % n
        val x1 = (x0 + 1) % n
        val y1 = (y0 + 1) % n
        val i00 = y0 * n + x0
        val i10 = y0 * n + x1
        val i01 = y1 * n + x0
        val i11 = y1 * n + x1
        val u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
        val v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
        val a = gx[i00] * xf + gy[i00] * yf
        val b = gx[i10] * (xf - 1) + gy[i10] * yf
        val c = gx[i01] * xf + gy[i01] * (yf - 1)
        val d = gx[i11] * (xf - 1) + gy[i11] * (yf - 1)
        val ust = a + (b - a) * u
        return (ust + (c + (d - c) * u - ust) * v) * 1.4142
    }
}

/** Hücre (Worley) gürültüsü: hücre sınırına uzaklık (F2-F1); sıfıra yakın = damar çizgisi. */
class AgGurultusu(private val n: Int, tohum: Int) {
    private val px = FloatArray(n * n)
    private val py = FloatArray(n * n)

    init {
        val r = Mulberry32(tohum)
        for (i in 0 until n * n) {
            px[i] = (0.1 + r.sonraki() * 0.8).toFloat()
            py[i] = (0.1 + r.sonraki() * 0.8).toFloat()
        }
    }

    fun ornek(x: Double, y: Double): Double {
        val xi = floor(x).toInt()
        val yi = floor(y).toInt()
        var f1 = 9.0
        var f2 = 9.0
        for (dy in -1..1) {
            for (dx in -1..1) {
                val cx = xi + dx
                val cy = yi + dy
                val k = (((cy % n) + n) % n) * n + (((cx % n) + n) % n)
                val fx = cx + px[k].toDouble() - x
                val fy = cy + py[k].toDouble() - y
                val d = fx * fx + fy * fy
                if (d < f1) {
                    f2 = f1
                    f1 = d
                } else if (d < f2) f2 = d
            }
        }
        return sqrt(f2) - sqrt(f1)
    }
}
