// Sohbet ekranının durum geçişleri: saf, değişmez (kopyalayan) fonksiyonlar.
package tr.com.tiyatrotist.kaan.mantik

import kotlinx.serialization.Serializable

private const val METIN_SINIRI = 2000
private const val ISTEK_SINIRI = 20

enum class MesajDurumu { BEKLIYOR, AKIYOR, TAMAM, DURDURULDU, KOPTU, HATALI }

/** Ekrandaki tek mesaj; [rol] "kullanici" ya da "asistan". */
@Serializable
data class SohbetMesaji(
    val id: Long,
    val rol: String,
    val metin: String,
    val kaynaklar: List<Kaynak> = emptyList(),
    val tur: String? = null,
    val niyet: String? = null,
    val gorevli: String? = null,
    val bitisNedeni: String? = null,
    val kirpildi: Boolean = false,
    val sesle: Boolean = false,
    val durum: MesajDurumu = MesajDurumu.TAMAM,
    val hata: Hata? = null,
    val kaynakliIstendi: Boolean = false,
    /** Asistan mesajına gönderimde yazılır; geri bildirim kullanır. */
    val ayar: CevapAyari? = null,
    /** Geri bildirim: +1/-1 ya da null; [paylasimId] sunucudaki kayıt (paylaşıldıysa). */
    val puan: Int? = null,
    val paylasimId: Long? = null,
)

/** Mesajın altındaki canlı durum yazısı (sohbet.js ile aynı eşikler); [sira] önündeki istek sayısı. */
fun durumYazisi(m: SohbetMesaji, sira: Int?): String? = when (m.durum) {
    MesajDurumu.BEKLIYOR -> when {
        sira != null && sira <= 0 -> "yazıyor…"
        sira != null && sira >= 2 -> "sıradasın · $sira. sıra"
        sira == 1 -> "sıradaki sensin…"
        m.kaynakliIstendi && m.kaynaklar.isEmpty() -> "kaynaklar aranıyor…"
        else -> "yazıyor…" // sitede de sıra yokken ilk durum yazısı budur
    }
    MesajDurumu.AKIYOR -> "yazıyor…"
    else -> null
}

/**
 * Biten cevabın altındaki not (sohbet.js altKisimCiz/kaynaklariYerlestir): uzunluk kesintisi (hak azaldığı için kırpıldıysa ayrı metin)
 * ya da "kaynak kullanılmadı"; yalnız metni dolu TAMAM mesajda, yoksa null.
 */
fun cevapNotu(m: SohbetMesaji): String? {
    if (m.durum != MesajDurumu.TAMAM || m.metin.isBlank()) return null
    val kaynakli = m.kaynakliIstendi || m.niyet == "bilgi"
    return when {
        m.bitisNedeni == "uzunluk" ->
            if (m.kirpildi) "Bugünkü hakkın azaldığı için cevap kısa kesildi; gece yarısı yenilenir."
            else "Cevap uzunluk sınırında kesildi. Ayarlardan cevap uzunluğunu artırabilirsiniz."
        kaynakli && m.kaynaklar.isEmpty() && m.tur != "kural" -> "Bu cevapta kaynak kullanılmadı."
        else -> null
    }
}

@Serializable
data class SohbetDurumu(val mesajlar: List<SohbetMesaji> = emptyList(), val sira: Int? = null) {
    /** Son mesaj asistan ve BEKLIYOR/AKIYOR ise true; yedek alan yok, serileştirilmez. */
    val uretiyor: Boolean
        get() = mesajlar.lastOrNull()?.let {
            it.rol == "asistan" && (it.durum == MesajDurumu.BEKLIYOR || it.durum == MesajDurumu.AKIYOR)
        } ?: false
}

private fun SohbetDurumu.sonuGuncelle(f: (SohbetMesaji) -> SohbetMesaji): SohbetDurumu =
    copy(mesajlar = mesajlar.dropLast(1) + f(mesajlar.last()))

/** Kullanıcı mesajı ([id]) ile BEKLIYOR asistan mesajı ([id] + 1) ekler; metin kırpılır ve 2000 karaktere indirilir. */
fun SohbetDurumu.gonder(metin: String, sesle: Boolean, id: Long): SohbetDurumu = copy(
    mesajlar = mesajlar + listOf(
        SohbetMesaji(id, "kullanici", metin.trim().take(METIN_SINIRI)),
        SohbetMesaji(id + 1, "asistan", "", sesle = sesle, durum = MesajDurumu.BEKLIYOR),
    ),
    sira = null,
)

/** Yalnız üretirken etki eder; durdurulmuş akıştan geç gelen olay mesajı değiştirmez. */
fun SohbetDurumu.olay(o: AkisOlayi): SohbetDurumu {
    if (!uretiyor) return this
    return when (o) {
        is AkisOlayi.Kaynaklar -> sonuGuncelle { it.copy(kaynaklar = o.liste) }
        is AkisOlayi.Sira -> copy(sira = o.n.takeIf { it != 0 })
        is AkisOlayi.Parca -> copy(sira = null).sonuGuncelle { it.copy(metin = it.metin + o.metin, durum = MesajDurumu.AKIYOR) }
        is AkisOlayi.Bitti -> copy(sira = null).sonuGuncelle {
            it.copy(
                durum = MesajDurumu.TAMAM,
                bitisNedeni = o.bitisNedeni,
                tur = o.tur,
                niyet = o.niyet,
                gorevli = o.gorevli,
            )
        }
        is AkisOlayi.HataOlayi -> copy(sira = null).sonuGuncelle {
            if (o.hata.kod == KOPMA_HATASI.kod) it.copy(durum = MesajDurumu.KOPTU)
            else it.copy(durum = MesajDurumu.HATALI, hata = o.hata)
        }
        AkisOlayi.Kirpildi -> sonuGuncelle { it.copy(kirpildi = true) }
    }
}

/** Üretiyorsa son asistan mesajı (kısmi metniyle) DURDURULDU olur ve sıra temizlenir. */
fun SohbetDurumu.durdur(): SohbetDurumu =
    if (!uretiyor) this else copy(sira = null).sonuGuncelle { it.copy(durum = MesajDurumu.DURDURULDU) }

/**
 * Son asistan mesajını silip aynı kullanıcı sorusuna yeni BEKLIYOR asistan ([id]) ekler; sesle değeri eskisinden gelir.
 * Üretiyorsa, son mesaj asistan değilse ya da hemen önünde kullanıcı mesajı yoksa null.
 */
fun SohbetDurumu.yenidenUret(id: Long): SohbetDurumu? {
    if (uretiyor) return null
    val son = mesajlar.lastOrNull()?.takeIf { it.rol == "asistan" } ?: return null
    val onceki = mesajlar.dropLast(1)
    if (onceki.lastOrNull()?.rol != "kullanici") return null
    val yeni = SohbetMesaji(id, "asistan", "", sesle = son.sesle, durum = MesajDurumu.BEKLIYOR)
    return copy(mesajlar = onceki + yeni, sira = null)
}

/**
 * Son kullanıcı sorusunun metnini değiştirir (kırp, ≤2000), sonrasındaki her şeyi siler ve yeni BEKLIYOR asistan ([id]) ekler.
 * Üretiyorsa, kullanıcı mesajı yoksa ya da yeni metin boşsa null.
 */
fun SohbetDurumu.sonSoruyuDuzenle(metin: String, id: Long): SohbetDurumu? {
    if (uretiyor) return null
    val temiz = metin.trim().take(METIN_SINIRI)
    val i = mesajlar.indexOfLast { it.rol == "kullanici" }
    if (i < 0 || temiz.isEmpty()) return null
    val sesle = mesajlar.drop(i + 1).firstOrNull { it.rol == "asistan" }?.sesle ?: false
    return copy(
        mesajlar = mesajlar.take(i) + mesajlar[i].copy(metin = temiz) +
            SohbetMesaji(id, "asistan", "", sesle = sesle, durum = MesajDurumu.BEKLIYOR),
        sira = null,
    )
}

/**
 * Sunucuya gidecek geçmiş: bekleyen/boş asistanlar ve cevapsız kalan eski kullanıcı soruları atlanır (son soru kalır),
 * asistan metni aynen, her içerik ilk 2000 karakter, son 20 mesaj; liste asistanla başlamaz.
 */
fun SohbetDurumu.istekMesajlari(): List<Mesaj> {
    fun cevapsiz(m: SohbetMesaji) = m.rol == "asistan" && (m.durum == MesajDurumu.BEKLIYOR || m.metin.isEmpty())
    val sonSoru = mesajlar.indexOfLast { it.rol == "kullanici" }
    return mesajlar
        .filterIndexed { i, m ->
            if (m.rol == "asistan") !cevapsiz(m)
            else i == sonSoru || mesajlar.getOrNull(i + 1)?.let { it.rol == "asistan" && !cevapsiz(it) } == true
        }
        .takeLast(ISTEK_SINIRI)
        .dropWhile { it.rol == "asistan" }
        .map { Mesaj(it.rol, it.metin.take(METIN_SINIRI)) }
}

/** Son mesaj asistansa gönderimde kullanılan ayarı ve kaynaklı isteği ona yazar (geri bildirim ve not bunu okur). */
fun SohbetDurumu.istegiIsaretle(ayar: CevapAyari, kaynakli: Boolean): SohbetDurumu =
    if (mesajlar.lastOrNull()?.rol != "asistan") this
    else sonuGuncelle { it.copy(ayar = ayar, kaynakliIstendi = kaynakli) }

/**
 * Kendiliğinden yeniden deneme (sohbet.js uret): yalnız `mesgul`/`hazir_degil` ile hata vermiş, hiç metin yazmamış ve sırada beklememiş
 * mesaj için true. Kaç kez denendiğini çağıran sayar.
 */
fun otomatikYenidenDenenir(m: SohbetMesaji, siradaBeklendi: Boolean): Boolean =
    m.rol == "asistan" && m.durum == MesajDurumu.HATALI && m.metin.isEmpty() && !siradaBeklendi &&
        (m.hata?.kod == "mesgul" || m.hata?.kod == "hazir_degil")

/** Geri sayım sırasında cevabın altında yazan not (sohbet.js geriSayim). */
fun yenidenDenemeNotu(hataKodu: String): String =
    if (hataKodu == "hazir_degil") "Kaan hazırlanıyor, birazdan tekrar denenecek"
    else "Kaan başka bir isteğe cevap veriyor, birazdan tekrar denenecek"

/** Son mesaj [id]'li hatalı asistansa onu (id korunur) boş BEKLIYOR'a çevirir; değilse null. */
fun SohbetDurumu.ayniMesajiYenile(id: Long): SohbetDurumu? {
    val son = mesajlar.lastOrNull()?.takeIf { it.id == id && it.rol == "asistan" && it.durum == MesajDurumu.HATALI } ?: return null
    return copy(mesajlar = mesajlar.dropLast(1) + SohbetMesaji(id, "asistan", "", sesle = son.sesle, durum = MesajDurumu.BEKLIYOR), sira = null)
}

/** Uygulama yeniden açılınca yarım kalan (BEKLIYOR/AKIYOR) mesajları KOPTU yapar, sıra temizlenir. */
fun SohbetDurumu.yuklemeSonrasiOnar(): SohbetDurumu = copy(
    mesajlar = mesajlar.map {
        if (it.durum == MesajDurumu.BEKLIYOR || it.durum == MesajDurumu.AKIYOR) it.copy(durum = MesajDurumu.KOPTU) else it
    },
    sira = null,
)
