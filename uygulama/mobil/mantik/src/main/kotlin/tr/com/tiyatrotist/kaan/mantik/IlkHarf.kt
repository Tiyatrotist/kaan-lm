// Dikte metninin ilk harfini büyütür (cihazdaki tanıyıcı küçük harfle döndürür).
package tr.com.tiyatrotist.kaan.mantik

import java.util.Locale

private val TR = Locale("tr", "TR")

/** İlk harfi Türkçe kurallarla büyütür ("istanbul" → "İstanbul", "ılık" → "Ilık"); baştaki boşluklar atılır. */
fun ilkHarfiBuyut(metin: String): String {
    val m = metin.trimStart()
    return if (m.isEmpty()) m else m.substring(0, 1).uppercase(TR) + m.substring(1)
}
