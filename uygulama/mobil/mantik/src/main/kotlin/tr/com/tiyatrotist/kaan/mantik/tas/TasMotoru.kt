// Firuze taş dokusu üreticisi: sitedeki tas.js `tasUret`in aktarımı (aynı tohum, aynı sabitler, aynı sıra).
package tr.com.tiyatrotist.kaan.mantik.tas

import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round

/** tas.js `palet` karşılığı: renkler 0-255 RGB; rampa = (eşik, renk) çiftleri. */
data class TasPaleti(
    val rampa: List<Pair<Double, IntArray>>,
    val ton: List<IntArray>,
    val tonGuc: Double = 0.55,
    val kirec: IntArray,
    val kirecGuc: Double = 0.38,
    val damar: IntArray,
    val damarGuc: Double = 0.93,
    val pas: IntArray,
    val pasGuc: Double = 1.0,
    val cukur: IntArray,
    val cukurGuc: Double = 1.0,
    val lif: Double = 0.0,
    val lifYonu: Double = 0.18,
)

private fun hex(s: String) = intArrayOf(
    s.substring(1, 3).toInt(16), s.substring(3, 5).toInt(16), s.substring(5, 7).toInt(16),
)

val FIRUZE = TasPaleti(
    rampa = listOf(
        0.0 to hex("#0E7676"), 0.38 to hex("#1C9C99"), 0.64 to hex("#2EB5B2"),
        0.84 to hex("#52C8C4"), 1.0 to hex("#93E0DA"),
    ),
    ton = listOf(hex("#2AA9CC"), hex("#2FB391")),
    kirec = hex("#BDE9E3"),
    damar = hex("#2A1C13"),
    pas = hex("#7B5A38"),
    cukur = hex("#1A6E6B"),
)

private fun kenetle(a: Double, b: Int, t: Double) = a + (b - a) * t

private fun adim(a: Double, b: Double, x: Double): Double {
    val t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)
}

/** Rampadan renk okur; sonucu c'ye yazar (ayırma yok). */
private fun rampaRenk(t: Double, c: DoubleArray, rampa: List<Pair<Double, IntArray>>) {
    for (i in 1 until rampa.size) {
        if (t <= rampa[i].first) {
            val (t0, c0) = rampa[i - 1]
            val (t1, c1) = rampa[i]
            val k = (t - t0) / (t1 - t0)
            for (j in 0..2) c[j] = c0[j] + (c1[j] - c0[j]) * k
            return
        }
    }
    val s = rampa.last().second
    for (j in 0..2) c[j] = s[j].toDouble()
}

/** JS Uint8ClampedArray ataması: kıstır, yarıma-çifte yuvarla. */
private fun kanal(v: Double): Int = if (v.isNaN()) 0 else round(min(255.0, max(0.0, v))).toInt()

/**
 * Taş yüzeyi: genislik×yukseklik ARGB (opak) piksel, `adet` farklı ton alanı (damarlar ortak). Dizin y*genislik+x.
 * birim: taş özelliklerinin ölçeği (görünen yükseklik, piksel).
 */
fun tasUret(
    tohum: Int,
    genislik: Int,
    yukseklik: Int,
    birim: Float,
    adet: Int = 1,
    palet: TasPaleti = FIRUZE,
): List<IntArray> {
    val r = Mulberry32(tohum)
    val n32 = 32
    val b = birim.toDouble()
    fun rt() = (r.sonraki() * 4294967296.0).toLong().toInt()
    fun yeni() = Gurultu(n32, rt())
    fun ofs() = r.sonraki() * 7

    // Ortak katmanlar (oluşturma sırası tas.js ile aynı: rastgele akışı kayar)
    val gB1 = yeni(); val gB2 = yeni(); val gKapi1 = yeni(); val gKapi2 = yeni()
    val gKalin = yeni(); val gCukur = yeni(); val gTane = yeni()
    val ag1 = AgGurultusu(16, rt())
    val ag2 = AgGurultusu(16, rt())
    val o = DoubleArray(14) { ofs() }

    val n = genislik * yukseklik
    val damar = FloatArray(n)
    val pas = FloatArray(n)
    val cukur = FloatArray(n)
    val tane = FloatArray(n)
    val bxA = FloatArray(n)
    val byA = FloatArray(n)
    val minW = 1.0 / (0.55 * b)

    for (py in 0 until yukseklik) {
        val v0 = py / b
        for (px in 0 until genislik) {
            val u0 = px / b
            val k = py * genislik + px
            val bx = 0.05 * gB1.ornek(o[0] + u0 * 0.9, o[1] + v0 * 0.9)
            val by = 0.05 * gB2.ornek(o[2] + u0 * 0.9, o[3] + v0 * 0.9)
            bxA[k] = bx.toFloat(); byA[k] = by.toFloat()
            val u = u0 + bx
            val v = v0 + by
            val kapi1 = adim(0.18, 0.5, 0.5 + 0.6 * gKapi1.ornek(o[4] + u0 * 0.9, o[5] + v0 * 0.9))
            val kapi2 = adim(0.3, 0.6, 0.5 + 0.6 * gKapi2.ornek(o[6] + u0 * 1.8, o[7] + v0 * 1.8))
            val kalin = 0.5 + 0.5 * gKalin.ornek(o[8] + u * 1.5, o[9] + v * 1.5)
            val e1 = ag1.ornek(o[10] + u * 1.8, o[11] + v * 1.8)
            val e2 = ag2.ornek(o[12] + u * 8.5, o[13] + v * 8.5)
            val w1 = max(minW, 0.022 + 0.05 * kalin)
            val d1 = (1 - adim(0.0, w1, e1)) * kapi1
            val d2 = (1 - adim(0.0, max(minW * 0.8, 0.032), e2)) * kapi2 * 0.6
            damar[k] = min(1.0, d1 + d2).toFloat()
            pas[k] = ((1 - adim(0.0, 0.2, e1)) * kapi1 * 0.22).toFloat()
            cukur[k] = (adim(0.62, 0.8, gCukur.ornek(o[0] + u0 * 22, o[1] + v0 * 22)) * 0.3).toFloat()
            tane[k] = (1 + 0.035 * gTane.ornek(o[2] + u0 * 70, o[3] + v0 * 70)).toFloat()
        }
    }

    val sonuc = ArrayList<IntArray>(adet)
    val c = DoubleArray(3)
    repeat(adet) {
        val gG1 = yeni(); val gG2 = yeni(); val gG3 = yeni()
        val gTon = yeni(); val gKi1 = yeni(); val gKi2 = yeni()
        val q = DoubleArray(12) { ofs() }
        val gLif = if (palet.lif != 0.0) yeni() else null // yalnız lifli taşta: firuzenin rastgele dizisi değişmesin
        val dizi = IntArray(n)
        for (py in 0 until yukseklik) {
            val v0 = py / b
            for (px in 0 until genislik) {
                val k = py * genislik + px
                val u0 = px / b
                val u = u0 + bxA[k]
                val v = v0 + byA[k]
                var t = 0.52 + 0.34 * gG1.ornek(q[0] + u * 1.0, q[1] + v * 1.0) +
                    0.2 * gG2.ornek(q[2] + u * 2.0, q[3] + v * 2.0) +
                    0.07 * gG3.ornek(q[4] + u * 4.0, q[5] + v * 4.0)
                t = min(1.0, max(0.0, t))
                rampaRenk(t, c, palet.rampa)
                var rr = c[0]; var gg = c[1]; var bb = c[2]
                val ton = gTon.ornek(q[6] + u0 * 0.6, q[7] + v0 * 0.6) * 1.7
                val hedef = if (ton > 0) palet.ton[0] else palet.ton[1]
                val tonK = min(palet.tonGuc, abs(ton) * 0.5)
                rr = kenetle(rr, hedef[0], tonK); gg = kenetle(gg, hedef[1], tonK); bb = kenetle(bb, hedef[2], tonK)
                val kirec = adim(
                    0.12, 0.78,
                    0.5 + 0.5 * (0.7 * gKi1.ornek(q[8] + u0 * 0.6, q[9] + v0 * 0.6) +
                        0.3 * gKi2.ornek(q[10] + u * 1.4, q[11] + v * 1.4)),
                ) * palet.kirecGuc
                rr = kenetle(rr, palet.kirec[0], kirec); gg = kenetle(gg, palet.kirec[1], kirec); bb = kenetle(bb, palet.kirec[2], kirec)
                val p = pas[k] * palet.pasGuc
                rr = kenetle(rr, palet.pas[0], p); gg = kenetle(gg, palet.pas[1], p); bb = kenetle(bb, palet.pas[2], p)
                val d = damar[k] * palet.damarGuc
                rr = kenetle(rr, palet.damar[0], d); gg = kenetle(gg, palet.damar[1], d); bb = kenetle(bb, palet.damar[2], d)
                val ck = cukur[k] * palet.cukurGuc
                rr = kenetle(rr, palet.cukur[0], ck); gg = kenetle(gg, palet.cukur[1], ck); bb = kenetle(bb, palet.cukur[2], ck)
                val l = if (gLif != null) 1 + palet.lif * gLif.ornek(q[0] + (u0 + v0 * palet.lifYonu) * 34, q[1] + v0 * 0.9) else 1.0
                dizi[k] = (0xFF shl 24) or (kanal(rr * tane[k] * l) shl 16) or (kanal(gg * tane[k] * l) shl 8) or kanal(bb * tane[k] * l)
            }
        }
        sonuc.add(dizi)
    }
    return sonuc
}
