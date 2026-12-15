// Cevap altı geri bildirim (👍/👎/Paylaş): /v1/paylas istek ve yanıt modelleri, istek kurucu (geri_bildirim.js kayitHazirla ile aynı).
package tr.com.tiyatrotist.kaan.mantik

import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException
import java.util.Locale
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class PaylasimAyari(
    val sicaklik: Float? = null,
    @SerialName("top_k") val topK: Int = 50,
    @SerialName("top_p") val topP: Float = 0.95f,
    @SerialName("tekrar_cezasi") val tekrarCezasi: Float = 1.15f,
    @SerialName("en_fazla_token") val enFazlaToken: Int = 120,
    val kaynakli: Boolean = false,
)

/** kullanici_puani ve acik_onay null iken yazılmaz (KaanJson); sunucu eksik anahtarı null sayar. */
@Serializable
data class PaylasimIstegi(
    @SerialName("istemci_id") val istemciId: String,
    val soru: String,
    val cevap: String,
    @SerialName("kullanici_puani") val kullaniciPuani: Int? = null,
    val tur: String? = null,
    @SerialName("model_surum") val modelSurum: String? = null,
    val ayar: PaylasimAyari = PaylasimAyari(),
    val baglam: List<Mesaj> = emptyList(),
    val kaynaklar: List<Kaynak> = emptyList(),
    @SerialName("acik_onay") val acikOnay: Boolean? = null,
)

@Serializable
data class PaylasimSonucu(
    val id: Long,
    @SerialName("kullanici_puani") val kullaniciPuani: Int? = null,
    @SerialName("egitim_izni") val egitimIzni: Boolean = false,
)

@Serializable
data class PaylasimKaydi(
    val id: Long,
    @SerialName("istemci_id") val istemciId: String,
    val soru: String,
    val zaman: String,
    @SerialName("kullanici_puani") val kullaniciPuani: Int? = null,
    @SerialName("egitim_izni") val egitimIzni: Boolean = false,
)

/**
 * [asistanId] mesajı için paylaşım gövdesi. Asistan TAMAM, metni dolu ve hemen önünde kullanıcı sorusu yoksa null.
 * Bağlam sözleşmedeki gibi cevaptan önceki en çok 6 mesajdır (hatalı/boşlar hariç, soru son öğe).
 */
fun paylasimIstegi(d: SohbetDurumu, asistanId: Long, puan: Int?, modelSurum: String, acikOnay: Boolean): PaylasimIstegi? {
    val i = d.mesajlar.indexOfFirst { it.id == asistanId && it.rol == "asistan" }
    if (i < 1) return null
    val m = d.mesajlar[i]
    val soru = d.mesajlar[i - 1].takeIf { it.rol == "kullanici" && it.metin.isNotBlank() } ?: return null
    if (m.durum != MesajDurumu.TAMAM || m.metin.isBlank()) return null
    val once = d.mesajlar.take(i).filter { it.metin.isNotEmpty() && it.durum != MesajDurumu.HATALI }
    val a = m.ayar ?: CevapAyari()
    return PaylasimIstegi(
        istemciId = asistanId.toString(),
        soru = soru.metin.take(2000),
        cevap = m.metin.take(4000),
        kullaniciPuani = puan,
        tur = m.tur,
        modelSurum = modelSurum,
        ayar = PaylasimAyari(sicaklik = a.sicaklik, enFazlaToken = a.enFazlaToken, kaynakli = m.kaynakliIstendi),
        baglam = once.takeLast(6).map { Mesaj(it.rol, it.metin.take(2000)) },
        kaynaklar = m.kaynaklar.take(8).map { Kaynak(it.baslik.take(200), it.kaynak.take(40)) },
        acikOnay = acikOnay.takeIf { it },
    )
}

/** Aynı puana yeniden basmak geri alır (null). */
fun puanDegistir(eski: Int?, basilan: Int): Int? = if (eski == basilan) null else basilan

/** Otomatik paylaşım yalnız rıza verilmişse ("Devam et") ve değerlendirme açıksa; onaysız varsayılan hiçbir şey göndermez. */
fun otomatikPaylasim(ben: Ben?): Boolean = ben != null && ben.riza.onaylandi && ben.riza.degerlendirme && !ben.yas.gerekli

/** Cevap altı satırı: biten, dolu asistan cevabı ve yaş doğrulaması beklemeyen hesap (hesap bilgisi yoksa da görünür). */
fun geriBildirimGorunur(m: SohbetMesaji, ben: Ben?): Boolean =
    m.rol == "asistan" && m.durum == MesajDurumu.TAMAM && m.metin.isNotBlank() && ben?.yas?.gerekli != true

/** [mesajId] cevabına puan ve sunucu kaydı numarasını yazar (geri almada ikisi de null). */
fun SohbetDurumu.paylasimYaz(mesajId: Long, puan: Int?, paylasimId: Long?): SohbetDurumu =
    copy(mesajlar = mesajlar.map { if (it.id == mesajId) it.copy(puan = puan, paylasimId = paylasimId) else it })

/** Sunucuda silinen kayıtların cevaplarından "paylaşıldı" işaretini kaldırır; [istemciIdler] null ise hepsinden. */
fun SohbetArsivi.paylasimlariTemizle(istemciIdler: Set<String>?): SohbetArsivi = copy(
    sohbetler = sohbetler.map { s ->
        s.copy(durum = s.durum.copy(mesajlar = s.durum.mesajlar.map {
            if (it.paylasimId != null && (istemciIdler == null || it.id.toString() in istemciIdler)) it.copy(puan = null, paylasimId = null) else it
        }))
    },
)

private val ZAMAN_BICIMI = DateTimeFormatter.ofPattern("d MMM HH:mm", Locale.forLanguageTag("tr-TR"))

/** Paylaşım listesindeki zaman (geri_bildirim.js: gün, kısa ay, saat:dakika); ayrıştırılamazsa ham metin. */
fun paylasimZamani(zaman: String, bolge: ZoneId): String = try {
    OffsetDateTime.parse(zaman).atZoneSameInstant(bolge).format(ZAMAN_BICIMI)
} catch (e: DateTimeParseException) {
    zaman
}
