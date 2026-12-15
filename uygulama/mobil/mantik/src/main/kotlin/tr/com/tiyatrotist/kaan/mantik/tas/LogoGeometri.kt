// Kaan yazısı ve K simgesinin çokgenleri, K kol açıları ve harf giriş eğrisi (sitedeki gorunum.js'in aktarımı).
package tr.com.tiyatrotist.kaan.mantik.tas

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.min
import kotlin.math.sin

data class Nokta(val x: Float, val y: Float)

data class Cokgen(val noktalar: List<Nokta>)

/** Tasarım birimi kutusu: (x0, y0) başlangıç, g genişlik, y yükseklik. */
data class LogoKutusu(val x0: Float, val y0: Float, val g: Float, val y: Float)

/** Bir harf: dolgu çokgenleri birleşir (hepsi aynı yönde), delik çokgenleri çıkarılır. kayma: yazıdaki x konumu. */
data class Harf(val dolgu: List<Cokgen>, val delik: List<Cokgen> = emptyList(), val kayma: Float = 0f)

data class HarfGirisi(val yOfset: Float, val olcek: Float, val alfa: Float)

enum class KDurumu { BEKLE, DUSUN, YAZ, HATA }

object LogoGeometri {
    val kutu = LogoKutusu(x0 = -4f, y0 = -6f, g = 332f, y = 112f)
    val kSimgeKutusu = LogoKutusu(x0 = -6f, y0 = -6f, g = 100f, y = 112f)

    /** Harf içi giriş animasyonunun dönüş noktası (gorunum.js girisliHarf: translate(kayma+35, 100)). */
    val girisMerkezi = Nokta(35f, 100f)
    val kolPivotu = Nokta(24f, 62f)

    private fun nok(s: String) = Cokgen(
        s.split(' ').map { p -> p.split(',').let { Nokta(it[0].toFloat(), it[1].toFloat()) } },
    )

    private val kGovde = nok("0,9 9,0 24,0 24,100 9,100 0,91")
    private val kKolUst = nok("56,0 86,0 24,82.7 24,42.7")
    private val kKolAlt = nok("24,57.3 56,100 88,100 49.5,48.7")
    private val aSekil = nok("22,38 48,38 66,56 66,82 48,100 22,100 4,82 4,56")
    private val aSap = nok("48,38 61,38 70,47 70,100 48,100")
    private val aElmas = nok("31,56 44,69 31,82 18,69")
    private val nYol = listOf(
        Nokta(11f, 100f), Nokta(11f, 67f), Nokta(29f, 49f), Nokta(41f, 49f), Nokta(59f, 67f), Nokta(59f, 100f),
    )

    /** n: çizgi genişliği 22, miter birleşim, düz uç. */
    private val nCokgeni = yonlu(kalinCizgi(nYol, 11f))

    /** K: gövde + iki kol; kollar pivot (24,62) çevresinde döner, gövdeye 1,5 birim girer (bağlantı kopmasın). Hepsi aynı yönde. */
    fun kCokgenleri(ust: Float, alt: Float): List<Cokgen> {
        fun kol(c: Cokgen) = Cokgen(c.noktalar.map { if (it.x == 24f) Nokta(22.5f, it.y) else it })
        return listOf(kGovde, don(kol(kKolUst), ust), don(kol(kKolAlt), alt)).map(::yonlu)
    }

    /** Kaan yazısının dört harfi (K, a, a, n), dinlenme durumunda. */
    fun harfler(): List<Harf> = listOf(
        Harf(kCokgenleri(0f, 0f), kayma = 0f),
        Harf(listOf(yonlu(aSekil), yonlu(aSap)), listOf(yonlu(aElmas)), kayma = 96f),
        Harf(listOf(yonlu(aSekil), yonlu(aSap)), listOf(yonlu(aElmas)), kayma = 174f),
        Harf(listOf(nCokgeni), kayma = 252f),
    )

    private fun don(c: Cokgen, aci: Float): Cokgen {
        if (aci == 0f) return c
        val r = aci * PI / 180
        val co = cos(r).toFloat()
        val si = sin(r).toFloat()
        val (px, py) = kolPivotu
        return Cokgen(
            c.noktalar.map {
                Nokta(px + (it.x - px) * co - (it.y - py) * si, py + (it.x - px) * si + (it.y - py) * co)
            },
        )
    }

    /** İşaretli alan negatifse noktaları ters çevirir: üst üste binen çokgenler tek yolda birleşirken birbirini silmesin. */
    fun yonlu(c: Cokgen): Cokgen {
        var alan = 0f
        c.noktalar.forEachIndexed { i, a ->
            val b = c.noktalar[(i + 1) % c.noktalar.size]
            alan += a.x * b.y - b.x * a.y
        }
        return if (alan < 0) Cokgen(c.noktalar.reversed()) else c
    }

    /** Açık çoklu çizgiyi (düz uç, miter birleşim) kapalı çokgene açar: sol kenar ileri, sağ kenar geri. */
    internal fun kalinCizgi(p: List<Nokta>, yarim: Float): Cokgen {
        val n = p.size - 1
        val nx = FloatArray(n)
        val ny = FloatArray(n)
        for (i in 0 until n) {
            val dx = p[i + 1].x - p[i].x
            val dy = p[i + 1].y - p[i].y
            val u = hypot(dx, dy)
            nx[i] = -dy / u
            ny[i] = dx / u
        }
        fun kenar(isaret: Float): List<Nokta> = List(p.size) { i ->
            when (i) {
                0 -> Nokta(p[0].x + isaret * yarim * nx[0], p[0].y + isaret * yarim * ny[0])
                n -> Nokta(p[n].x + isaret * yarim * nx[n - 1], p[n].y + isaret * yarim * ny[n - 1])
                else -> {
                    // miter noktası: iki komşu normalin toplamı / (1 + normallerin iç çarpımı)
                    val k = 1f + nx[i - 1] * nx[i] + ny[i - 1] * ny[i]
                    Nokta(
                        p[i].x + isaret * yarim * (nx[i - 1] + nx[i]) / k,
                        p[i].y + isaret * yarim * (ny[i - 1] + ny[i]) / k,
                    )
                }
            }
        }
        return Cokgen(kenar(1f) + kenar(-1f).reversed())
    }
}

/** K kol açıları (üst, alt), derece; pivot (24,62). tMs: durumun başlangıcından beri ms. */
fun kKolAcilari(d: KDurumu, tMs: Long): Pair<Float, Float> = when (d) {
    KDurumu.BEKLE -> 0f to 0f
    KDurumu.DUSUN -> {
        val k = 0.5 - 0.5 * cos(2 * PI * tMs / 1600)
        (-3 - 9 * k).toFloat() to (3 + 9 * k).toFloat()
    }
    KDurumu.YAZ -> {
        val k = 0.5 - 0.5 * cos(2 * PI * tMs / 800)
        (-15 * k).toFloat() to (15 * k).toFloat()
    }
    KDurumu.HATA -> -16f to 16f
}

/** Geri-yay eğrisi (c1 = 1,9): hedefi aşıp geri döner. */
fun girisEgrisi(p: Float): Float {
    val c1 = 1.9f
    val c3 = c1 + 1
    val q = p - 1
    return 1 + c3 * q * q * q + c1 * q * q
}

/** i. harfin t ms'deki girişi: gecikme 110 ms × i, süre 950 ms. */
fun harfGirisi(i: Int, tMs: Long): HarfGirisi {
    val p = min(1f, ((tMs - i * 110L) / 950f).coerceAtLeast(0f))
    val e = girisEgrisi(p)
    return HarfGirisi(
        yOfset = (1 - e) * 44f,
        olcek = 0.84f + (1f - 0.84f) * min(1f, e),
        alfa = min(1f, p * 1.8f),
    )
}
