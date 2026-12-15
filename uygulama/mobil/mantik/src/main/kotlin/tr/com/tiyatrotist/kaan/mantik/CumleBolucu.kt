// Akışla gelen metni cümlelere böler (sesli okuma için); Türkçe kısaltma ve sıra sayılarını bölmez.
package tr.com.tiyatrotist.kaan.mantik

import java.util.Locale

private const val CUMLE_SONU = ".!?…"
private val KISALTMALAR = setOf(
    "dr", "prof", "doç", "yrd", "av", "sn", "bkz", "örn", "vb", "vs", "no", "st", "alb", "yzb", "mah", "cad", "sok",
)
private val TR = Locale("tr", "TR")

/** [kesit] noktayla bitiyor; son sözcük kısaltma ya da sıra sayısı (yalnız rakam) mı? */
private fun bolunmez(kesit: String): Boolean {
    val kelime = kesit.takeLastWhile { !it.isWhitespace() }.trim { !it.isLetterOrDigit() }
    return kelime.isNotEmpty() && (kelime.all { it.isDigit() } || kelime.lowercase(TR) in KISALTMALAR)
}

class CumleBolucu {
    private val tampon = StringBuilder()

    /** Parçayı tampona ekler, tamamlanan cümleleri döndürür; tampondaki sonu belirsiz kısım bekler. */
    fun ekle(parca: String): List<String> {
        tampon.append(parca)
        val metin = tampon.toString()
        val cumleler = mutableListOf<String>()
        var basla = 0
        var i = 0
        while (i < metin.length) {
            if (metin[i] == '\n') {
                cumleler += metin.substring(basla, i)
                basla = i + 1
            } else if (metin[i] in CUMLE_SONU) {
                var j = i
                while (j + 1 < metin.length && metin[j + 1] in CUMLE_SONU) j++
                if (j + 1 >= metin.length) break // dizi tampon sonunda: devamı gelebilir
                val kesit = metin.substring(basla, j + 1)
                if (metin[j + 1].isWhitespace() && !(metin[j] == '.' && bolunmez(kesit))) {
                    cumleler += kesit
                    basla = j + 1
                }
                i = j
            }
            i++
        }
        tampon.delete(0, basla)
        return cumleler.map { it.trim() }.filter { it.isNotEmpty() }
    }

    /** Kalan metni verir (boşsa null) ve tamponu temizler. */
    fun bitir(): String? = tampon.toString().trim().also { tampon.setLength(0) }.ifEmpty { null }
}
