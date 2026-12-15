// Taş motorunun sitedeki tas.js ile birebir uyumunu altın değerlerle (tas_altin.json) ve temel özellikleriyle sınar.
package tr.com.tiyatrotist.kaan.mantik.tas

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.long
import kotlinx.serialization.json.double
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

class TasMotoruTest {
    private val altin: JsonObject by lazy {
        val akim = assertNotNull(javaClass.getResource("/tas_altin.json")).readText()
        Json.parseToJsonElement(akim).jsonObject
    }

    private fun isaretsiz(i: Int) = i.toLong() and 0xFFFFFFFFL

    @Test
    fun fnv_sitedekiyle_ayni() {
        val t = altin["tohumdan"]!!.jsonObject
        for (anahtar in listOf("a", "Kaan", "1730000000000")) {
            assertEquals(t[anahtar]!!.jsonPrimitive.long, isaretsiz(tohumdan(anahtar)), anahtar)
        }
    }

    @Test
    fun mulberry_sitedekiyle_ayni() {
        val beklenen = altin["mulberry42"]!!.jsonArray
        val r = Mulberry32(42)
        for (i in 0 until 5) assertEquals(beklenen[i].jsonPrimitive.double, r.sonraki(), 1e-12)
    }

    @Test
    fun piksel_sitedekiyle_ayni() {
        val d = altin["doku"]!!.jsonObject
        val g = d["genislik"]!!.jsonPrimitive.int
        val y = d["yukseklik"]!!.jsonPrimitive.int
        val dokular = tasUret(
            d["tohum"]!!.jsonPrimitive.int, g, y, d["birim"]!!.jsonPrimitive.int.toFloat(), d["adet"]!!.jsonPrimitive.int,
        )
        val ornekler = d["ornekler"]!!.jsonArray
        assertEquals(ornekler.size, dokular.size)
        var sayac = 0
        for ((a, doku) in ornekler.withIndex()) {
            for (p in doku.jsonArray) {
                val o = p.jsonObject
                val piksel = dokular[a][o["y"]!!.jsonPrimitive.int * g + o["x"]!!.jsonPrimitive.int]
                val gercek = intArrayOf((piksel shr 16) and 0xFF, (piksel shr 8) and 0xFF, piksel and 0xFF)
                val beklenen = intArrayOf(
                    o["r"]!!.jsonPrimitive.int, o["g"]!!.jsonPrimitive.int, o["b"]!!.jsonPrimitive.int,
                )
                for (k in 0..2) {
                    assertTrue(kotlin.math.abs(gercek[k] - beklenen[k]) <= 2, "doku $a nokta $o kanal $k: ${gercek[k]} != ${beklenen[k]}")
                }
                sayac++
            }
        }
        assertEquals(32, sayac)
    }

    @Test
    fun ayni_tohum_ayni_doku() {
        val a = tasUret(7, 32, 32, 32f)[0]
        val b = tasUret(7, 32, 32, 32f)[0]
        assertTrue(a.contentEquals(b))
    }

    @Test
    fun farkli_tohum_farkli_doku() {
        val a = tasUret(7, 32, 32, 32f)[0]
        val b = tasUret(8, 32, 32, 32f)[0]
        val farkli = a.indices.count { a[it] != b[it] }
        assertTrue(farkli >= a.size / 5, "yalnız $farkli piksel farklı")
    }

    @Test
    fun boyut_dogru() {
        val d = tasUret(1, 40, 24, 24f, adet = 3)
        assertEquals(3, d.size)
        for (x in d) assertEquals(40 * 24, x.size)
    }
}
