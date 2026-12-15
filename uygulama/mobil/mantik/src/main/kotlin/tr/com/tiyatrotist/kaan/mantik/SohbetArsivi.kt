// Sohbet arşivi: çok sohbetli saklama, başlık, gruplama ve arama; saf fonksiyonlar, zaman dışarıdan verilir.
package tr.com.tiyatrotist.kaan.mantik

import java.time.Instant
import java.time.ZoneId
import java.time.temporal.ChronoUnit
import java.util.Locale
import kotlinx.serialization.Serializable

const val YENI_SOHBET = "Yeni sohbet"
private const val BASLIK_SINIRI = 38
private const val AD_SINIRI = 60

@Serializable
data class Sohbet(
    val id: String,
    val baslik: String = YENI_SOHBET,
    val elleAd: Boolean = false,
    val olusturma: Long,
    val guncelleme: Long,
    val sabit: Boolean = false,
    val durum: SohbetDurumu = SohbetDurumu(),
)

@Serializable
data class SohbetArsivi(val surum: Int = 1, val aktif: String? = null, val sohbetler: List<Sohbet> = emptyList())

/** İlk kullanıcı mesajının ilk satırı; 38 karakterden uzunsa ilk 37 + "…" (site ile aynı); mesaj yoksa [YENI_SOHBET]. */
fun otomatikBaslik(d: SohbetDurumu): String {
    val satir = d.mesajlar.firstOrNull { it.rol == "kullanici" }?.metin?.trim()?.lineSequence()?.first()
        ?: return YENI_SOHBET
    return if (satir.length > BASLIK_SINIRI) satir.take(BASLIK_SINIRI - 1).trimEnd() + "…" else satir
}

fun SohbetArsivi.aktifSohbet(): Sohbet? = sohbetler.find { it.id == aktif }

private fun SohbetArsivi.degistir(id: String, f: (Sohbet) -> Sohbet) =
    copy(sohbetler = sohbetler.map { if (it.id == id) f(it) else it })

/** Boş sohbet varsa onu aktif yapar; yoksa başa yeni bir sohbet ekleyip aktif yapar. */
fun SohbetArsivi.yeniSohbet(id: String, simdi: Long): SohbetArsivi {
    val bos = sohbetler.find { it.durum.mesajlar.isEmpty() }
    if (bos != null) return copy(aktif = bos.id)
    return copy(aktif = id, sohbetler = listOf(Sohbet(id, olusturma = simdi, guncelleme = simdi)) + sohbetler)
}

fun SohbetArsivi.sec(id: String): SohbetArsivi = if (sohbetler.any { it.id == id }) copy(aktif = id) else this

/** Durum gerçekten değiştiyse [guncelleme] = [simdi]; [elleAd] değilse başlık yeniden üretilir. */
fun SohbetArsivi.durumuGuncelle(id: String, simdi: Long, f: (SohbetDurumu) -> SohbetDurumu): SohbetArsivi =
    degistir(id) { s ->
        val yeni = f(s.durum)
        if (yeni == s.durum) s
        else s.copy(durum = yeni, guncelleme = simdi, baslik = if (s.elleAd) s.baslik else otomatikBaslik(yeni))
    }

fun SohbetArsivi.sabitle(id: String, sabit: Boolean): SohbetArsivi = degistir(id) { it.copy(sabit = sabit) }

/** Ad kırpılır, ≤60; boşsa elleAd kapanır ve başlık otomatik üretilir. */
fun SohbetArsivi.yenidenAdlandir(id: String, ad: String): SohbetArsivi = degistir(id) {
    val temiz = ad.trim().take(AD_SINIRI)
    if (temiz.isEmpty()) it.copy(elleAd = false, baslik = otomatikBaslik(it.durum)) else it.copy(elleAd = true, baslik = temiz)
}

/** Aktif silinirse kalanlardan en yeni güncellenen aktif olur; hiç kalmazsa null. */
fun SohbetArsivi.sil(id: String): SohbetArsivi {
    val kalan = sohbetler.filter { it.id != id }
    val yeniAktif = if (aktif == id) kalan.maxByOrNull { it.guncelleme }?.id else aktif
    return copy(aktif = yeniAktif, sohbetler = kalan)
}

/** Yüklemeden sonra: aktif listede yoksa en yeni güncellenen aktif olur (hiç yoksa null). */
fun SohbetArsivi.onar(): SohbetArsivi =
    if (sohbetler.any { it.id == aktif }) this else copy(aktif = sohbetler.maxByOrNull { it.guncelleme }?.id)

/** v1 tek sohbetini arşive çevirir: mesaj yoksa boş arşiv, varsa tek aktif sohbet (başlık otomatik). */
fun eskiDurumdanArsiv(eski: SohbetDurumu, id: String, simdi: Long): SohbetArsivi =
    if (eski.mesajlar.isEmpty()) SohbetArsivi()
    else SohbetArsivi(aktif = id, sohbetler = listOf(Sohbet(id, otomatikBaslik(eski), olusturma = simdi, guncelleme = simdi, durum = eski)))

fun SohbetArsivi.tumunuSil(): SohbetArsivi = copy(aktif = null, sohbetler = emptyList())

enum class Grup(val etiket: String) {
    SABIT("Sabitlenenler"), BUGUN("Bugün"), DUN("Dün"), HAFTA("Son 7 gün"), ESKI("Daha eski"),
}

/** Sabitler yalnız SABIT'te; diğerleri [bolge] takvim gününe göre; boş grup yok, içte güncelleme azalan. */
fun gruplar(liste: List<Sohbet>, simdi: Long, bolge: ZoneId): List<Pair<Grup, List<Sohbet>>> {
    val bugun = Instant.ofEpochMilli(simdi).atZone(bolge).toLocalDate()
    fun grup(s: Sohbet): Grup {
        if (s.sabit) return Grup.SABIT
        val gun = ChronoUnit.DAYS.between(Instant.ofEpochMilli(s.guncelleme).atZone(bolge).toLocalDate(), bugun)
        return when {
            gun <= 0 -> Grup.BUGUN
            gun == 1L -> Grup.DUN
            gun <= 7 -> Grup.HAFTA
            else -> Grup.ESKI
        }
    }
    val g = liste.sortedByDescending { it.guncelleme }.groupBy(::grup)
    return Grup.entries.mapNotNull { k -> g[k]?.let { k to it } }
}

private val TR = Locale("tr", "TR")

/** Başlıkta (Türkçe küçük harfle) içerir; boş sorgu hepsini döndürür. */
fun List<Sohbet>.ara(sorgu: String): List<Sohbet> {
    val q = sorgu.trim().lowercase(TR)
    return if (q.isEmpty()) this else filter { it.baslik.lowercase(TR).contains(q) }
}
