// Cümle bölücünün testleri: kısaltma, sayı, satır sonu, noktalama dizisi, parça sınırı.
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals

class CumleBolucuTest {
    private fun bol(vararg parcalar: String): List<String> {
        val b = CumleBolucu()
        return parcalar.flatMap { b.ekle(it) } + listOfNotNull(b.bitir())
    }

    @Test
    fun temel() = assertEquals(listOf("Merhaba.", "Nasılsın?"), bol("Merhaba. Nası", "lsın?"))

    @Test
    fun parca_sinirinda_bekler() {
        val b = CumleBolucu()
        assertEquals(emptyList<String>(), b.ekle("Bitti."))
        assertEquals(listOf("Bitti."), b.ekle(" Yeni"))
    }

    @Test
    fun kisaltmalar() = assertEquals(
        listOf("Dr. Ahmet geldi.", "Örn. bu da tek cümle.", "DR. Ali de."),
        bol("Dr. Ahmet geldi. Örn. bu da tek cümle. DR. Ali de. "),
    )

    @Test
    fun sayilar() = assertEquals(
        listOf("1. Dünya Savaşı 1914'te başladı.", "Değer 3.5 oldu."),
        bol("1. Dünya Savaşı 1914'te başladı. Değer 3.5 oldu."),
    )

    @Test
    fun satirlar() = assertEquals(listOf("Bir dize", "İkinci dize"), bol("Bir dize\nİkinci dize\n"))

    @Test
    fun noktalama_dizisi() =
        assertEquals(listOf("Ne?!", "Gerçekten mi...", "Evet."), bol("Ne?! Gerçekten mi... Evet."))

    @Test
    fun bos() = assertEquals(emptyList<String>(), bol("  ", "\n"))
}
