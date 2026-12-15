// Dikte metninin ilk harfini büyütme testleri (Türkçe i/ı kuralı dahil).
package tr.com.tiyatrotist.kaan.mantik

import kotlin.test.Test
import kotlin.test.assertEquals

class IlkHarfTest {
    @Test
    fun kesme_isareti_korunur() = assertEquals("Ankara'nın nüfusu kaç", ilkHarfiBuyut("ankara'nın nüfusu kaç"))

    @Test
    fun noktali_i() = assertEquals("İstanbul", ilkHarfiBuyut("istanbul"))

    @Test
    fun noktasiz_i() = assertEquals("Ilık", ilkHarfiBuyut("ılık"))

    @Test
    fun bos() = assertEquals("", ilkHarfiBuyut(""))

    @Test
    fun bastaki_bosluk_atilir() = assertEquals("Merhaba", ilkHarfiBuyut("  merhaba"))

    @Test
    fun yalniz_bosluk() = assertEquals("", ilkHarfiBuyut("   "))

    @Test
    fun zaten_buyuk_degismez() = assertEquals("Ankara", ilkHarfiBuyut("Ankara"))

    @Test
    fun yalniz_ilk_harf_degisir() = assertEquals("Ağrı DAĞI", ilkHarfiBuyut("ağrı DAĞI"))
}
