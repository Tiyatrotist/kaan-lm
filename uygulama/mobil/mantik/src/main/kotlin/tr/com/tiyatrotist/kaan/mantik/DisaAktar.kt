// Sohbeti Markdown/JSON metnine çevirir; biçim sitedeki arayuz/dist/js/disaaktar.js ile aynıdır.
package tr.com.tiyatrotist.kaan.mantik

import java.time.Instant
import java.time.ZoneId
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

private val TR = Locale.forLanguageTag("tr-TR")

// JS'teki toLocaleString('tr-TR', { dateStyle: 'long', timeStyle: 'short' }) → "3 Kasım 2026 15:30"
private val TARIH_BICIMI = DateTimeFormatter.ofPattern("d MMMM yyyy HH:mm", TR)

// JS'teki toISOString() her zaman üç haneli milisaniye yazar.
private val ISO_BICIMI = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'").withZone(ZoneOffset.UTC)

@OptIn(ExperimentalSerializationApi::class)
private val DISA_AKTAR_JSON = Json(KaanJson) {
    prettyPrint = true
    prettyPrintIndent = "  "
}

@Serializable
private data class DisaMesaj(val rol: String, val icerik: String, val tur: String? = null, val kaynaklar: List<Kaynak>? = null)

@Serializable
private data class DisaSohbet(val baslik: String, val olusturma: String, val mesajlar: List<DisaMesaj>)

// JS yalnız boş içeriği atlar; BEKLIYOR asistan zaten boştur, yine de açıkça elenir.
private fun SohbetMesaji.aktarilir() = metin.isNotEmpty() && !(rol == "asistan" && durum == MesajDurumu.BEKLIYOR)

fun markdownMetni(s: Sohbet, bolge: ZoneId): String {
    val tarih = TARIH_BICIMI.format(Instant.ofEpochMilli(s.olusturma).atZone(bolge))
    val satirlar = mutableListOf("# ${s.baslik}", "", "_${tarih}_", "")
    for (m in s.durum.mesajlar.filter { it.aktarilir() }) {
        satirlar += listOf("**${if (m.rol == "kullanici") "Sen" else "Kaan"}:**", "", m.metin, "")
        if (m.kaynaklar.isNotEmpty()) {
            satirlar += listOf("_Kaynaklar:_", "")
            m.kaynaklar.forEachIndexed { i, k ->
                satirlar += "${i + 1}. ${k.baslik.ifEmpty { "Başlıksız" }} (${k.kaynak.ifEmpty { "Kaynak" }})"
            }
            satirlar += ""
        }
    }
    satirlar += listOf("---", "", "_Kaan küçük bir yapay zekâ modelidir; verdiği bilgiler yanlış olabilir._", "")
    return satirlar.joinToString("\n")
}

fun jsonMetni(s: Sohbet): String = DISA_AKTAR_JSON.encodeToString(
    DisaSohbet(
        baslik = s.baslik,
        olusturma = ISO_BICIMI.format(Instant.ofEpochMilli(s.olusturma)),
        mesajlar = s.durum.mesajlar.filter { it.aktarilir() }.map {
            DisaMesaj(it.rol, it.metin, it.tur?.ifEmpty { null }, it.kaynaklar.ifEmpty { null })
        },
    ),
)

private val DOSYA_HARFLERI = mapOf('ç' to 'c', 'ğ' to 'g', 'ı' to 'i', 'ö' to 'o', 'ş' to 's', 'ü' to 'u', 'â' to 'a', 'î' to 'i', 'û' to 'u')

/** "kaan-<ascii-slug ≤40>.<uzanti>"; slug boşsa "sohbet". */
fun dosyaAdi(baslik: String, uzanti: String): String {
    val k = baslik.lowercase(TR).map { DOSYA_HARFLERI[it] ?: it }.joinToString("")
    val temiz = k.replace(Regex("[^a-z0-9]+"), "-").trim('-').take(40)
    return "kaan-${temiz.ifEmpty { "sohbet" }}.$uzanti"
}
