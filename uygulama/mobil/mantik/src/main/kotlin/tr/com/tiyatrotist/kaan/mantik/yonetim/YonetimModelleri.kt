// Yönetici paneli yanıt/istek modelleri: sunucu (kapi/yonetim.py, geri_bildirim.py, basvuru.py) ne gönderiyorsa aynen.
package tr.com.tiyatrotist.kaan.mantik.yonetim

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.Kaynak
import tr.com.tiyatrotist.kaan.mantik.Mesaj
import tr.com.tiyatrotist.kaan.mantik.Riza

// ---------------------------------------------------------------- değerlendirme

/** Kayıttaki istek ayarı özeti; sunucu yalnız sayısal alanları ve `kaynakli`'yı bırakır. */
@Serializable
data class KayitAyari(
    val sicaklik: Double? = null,
    @SerialName("top_k") val topK: Double? = null,
    @SerialName("top_p") val topP: Double? = null,
    @SerialName("tekrar_cezasi") val tekrarCezasi: Double? = null,
    @SerialName("en_fazla_token") val enFazlaToken: Double? = null,
    @SerialName("tekrar_yasagi") val tekrarYasagi: Double? = null,
    val kaynakli: Boolean? = null,
)

/** Çekirdeğin otomatik ölçüsü; ölçü modülü yoksa sunucu `{}` yollar. */
@Serializable
data class OtomatikOlcu(
    val dongu: Boolean? = null,
    @SerialName("tekrar_3gram") val tekrar3gram: Double? = null,
)

@Serializable
data class DegerlendirmeKaydi(
    val id: Long,
    val zaman: String = "",
    @SerialName("kullanici_ozeti") val kullaniciOzeti: String = "",
    @SerialName("istemci_id") val istemciId: String? = null,
    @SerialName("model_surum") val modelSurum: String? = null,
    val ayar: KayitAyari = KayitAyari(),
    val baglam: List<Mesaj> = emptyList(),
    val soru: String,
    val cevap: String,
    val tur: String? = null,
    val kaynaklar: List<Kaynak> = emptyList(),
    @SerialName("kullanici_puani") val kullaniciPuani: Int? = null,
    @SerialName("egitim_izni") val egitimIzni: Boolean = false,
    val durum: String = "yeni",
    val dogruluk: Int? = null,
    val dogallik: Int? = null,
    @SerialName("hata_etiketleri") val hataEtiketleri: List<String> = emptyList(),
    @SerialName("ideal_cevap") val idealCevap: String? = null,
    @SerialName("not") val notu: String? = null,
    val degerlendiren: String? = null,
    @SerialName("degerlendirme_zamani") val degerlendirmeZamani: String? = null,
    @SerialName("senaryo_kategori") val senaryoKategori: String? = null,
    @SerialName("senaryo_notu") val senaryoNotu: String? = null,
    val otomatik: OtomatikOlcu = OtomatikOlcu(),
    @SerialName("kullanici_id") val kullaniciId: String? = null,
    @SerialName("kullanici_ad") val kullaniciAd: String? = null,
)

@Serializable
data class ListeSecenekleri(
    val surumler: List<String> = emptyList(),
    val turler: List<String> = emptyList(),
    val etiketler: List<String> = emptyList(),
    @SerialName("senaryo_kategorileri") val senaryoKategorileri: List<String> = emptyList(),
)

@Serializable
data class DegerlendirmeListesi(
    val kayitlar: List<DegerlendirmeKaydi> = emptyList(),
    val toplam: Int = 0,
    val secenekler: ListeSecenekleri = ListeSecenekleri(),
)

/** POST /yonetim/degerlendir/{id} yanıtı. */
@Serializable
data class DegerlendirmeYaniti(val kayit: DegerlendirmeKaydi)

/** yonetim.js kaydet() gövdesi: formdaki her alan gider (boşlar açık null), sunucu yokluğu ve null'u aynı sayar. */
data class DegerlendirmeIstegi(
    val durum: String,
    val dogruluk: Int? = null,
    val dogallik: Int? = null,
    val hataEtiketleri: List<String> = emptyList(),
    val idealCevap: String? = null,
    val notu: String? = null,
    val senaryoKategori: String? = null,
    val senaryoNotu: String? = null,
) {
    fun govde(): String = buildJsonObject {
        put("durum", durum)
        put("dogruluk", dogruluk)
        put("dogallik", dogallik)
        put("hata_etiketleri", JsonArray(hataEtiketleri.map(::JsonPrimitive)))
        put("ideal_cevap", idealCevap.kirp())
        put("not", notu.kirp())
        put("senaryo_kategori", senaryoKategori.kirp())
        put("senaryo_notu", senaryoNotu.kirp())
    }.toString()
}

/** Site: `deger.trim() || null`. */
private fun String?.kirp(): String? = this?.trim()?.takeIf { it.isNotEmpty() }

// ---------------------------------------------------------------- özet ve ölçümler

/** Sürüm ya da tür satırı: sürümde [surum] + [turler] dolu, tür satırında [tur] dolu (sunucu aynı sayıları verir). */
@Serializable
data class SurumOzeti(
    val surum: String = "",
    val tur: String = "",
    val toplam: Int = 0,
    val degerlendirilen: Int = 0,
    val bekleyen: Int = 0,
    val dogru: Int = 0,
    val kismen: Int = 0,
    val yanlis: Int = 0,
    val degerlendirilemez: Int = 0,
    @SerialName("dogallik_ort") val dogallikOrt: Double? = null,
    val begeni: Int = 0,
    val begenmeme: Int = 0,
    val ideal: Int = 0,
    @SerialName("egitim_izinli") val egitimIzinli: Int = 0,
    val oran: Double? = null,
    val turler: List<SurumOzeti> = emptyList(),
)

@Serializable
data class OzetYaniti(
    val surumler: List<SurumOzeti> = emptyList(),
    val etiketler: Map<String, Int> = emptyMap(),
    val formul: String = "",
)

/** Ölçüm özetleri sayısal değerlerdir ama çekirdek modülünün çıktısı serbest olduğundan [olcuDegeri] ile okunur. */
@Serializable
data class TestRaporu(
    val dosya: String = "",
    val etiket: String = "",
    val model: String = "",
    val surum: String = "",
    @SerialName("kosu_sayisi") val kosuSayisi: Int = 0,
    @SerialName("ek_ayar") val ekAyar: JsonObject = JsonObject(emptyMap()),
    val ozet: Map<String, JsonElement> = emptyMap(),
    @SerialName("kategori_dongu") val kategoriDongu: JsonObject = JsonObject(emptyMap()),
    val aciklama: JsonElement? = null,
    val tarih: String = "",
    val birlesik: Boolean = false,
)

@Serializable
data class GercekOlcum(
    val surum: String = "?",
    @SerialName("cevap_sayisi") val cevapSayisi: Int = 0,
    val ozet: Map<String, JsonElement>? = null,
)

@Serializable
data class OlcumYaniti(
    val test: List<TestRaporu> = emptyList(),
    val gercek: List<GercekOlcum> = emptyList(),
    @SerialName("olcu_modulu") val olcuModulu: Boolean = false,
    val kategoriler: List<String> = emptyList(),
    val aciklama: Map<String, String> = emptyMap(),
)

// ---------------------------------------------------------------- kullanıcılar ve davetler

@Serializable
data class GunKullanimi(val gun: String, val token: Long = 0, val mesaj: Int = 0)

@Serializable
data class YonetimKullanici(
    val id: String,
    val ad: String? = null,
    val rol: String,
    val durum: String,
    val ben: Boolean = false,
    val olusturma: Long = 0,
    @SerialName("son_gorulme") val sonGorulme: Long? = null,
    @SerialName("kodla_giris") val kodlaGiris: Boolean = false,
    val cihaz: Int = 0,
    val hak: HakBilgisi = HakBilgisi(0, 0, 0),
    @SerialName("ozel_hak") val ozelHak: Boolean = false,
    val son7: List<GunKullanimi> = emptyList(),
    @SerialName("toplam_mesaj") val toplamMesaj: Long = 0,
    @SerialName("toplam_token") val toplamToken: Long = 0,
    val riza: Riza = Riza(),
    val paylasim: Int = 0,
    val degerlendirilen: Int = 0,
    val begeni: Int = 0,
    val begenmeme: Int = 0,
    @SerialName("kaan_dogruluk") val kaanDogruluk: Double? = null,
    @SerialName("puan_uyumu") val puanUyumu: Double? = null,
    @SerialName("puan_ornek") val puanOrnek: Int = 0,
)

@Serializable
data class Davet(
    @SerialName("kod_ozet") val kodOzet: String,
    val notu: String? = null,
    val kalan: Int = 0,
    @SerialName("token_gunluk") val tokenGunluk: Int? = null,
    val rol: String? = null,
    val olusturma: Long = 0,
    @SerialName("son_kullanim") val sonKullanim: Long? = null,
)

@Serializable
data class KullanicilarYaniti(
    val kullanicilar: List<YonetimKullanici> = emptyList(),
    val davetler: List<Davet> = emptyList(),
    val gunler: List<String> = emptyList(),
    @SerialName("varsayilan_token") val varsayilanToken: Int = 0,
    @SerialName("beta_acik") val betaAcik: Boolean = true,
)

/**
 * POST /yonetim/kullanici/{id} gövdesi: yalnız verilen anahtarlar gider. `token_gunluk: null` "varsayılana dön" demektir,
 * anahtarın hiç olmamasından farklıdır; bu yüzden null'u açıkça yazmak için [tokenGonder] ayrı tutulur.
 */
data class KullaniciDegisikligi(
    val tokenGonder: Boolean = false,
    val tokenGunluk: Int? = null,
    val durum: String? = null,
    val rol: String? = null,
) {
    fun govde(): String = buildJsonObject {
        if (tokenGonder) put("token_gunluk", tokenGunluk)
        durum?.let { put("durum", it) }
        rol?.let { put("rol", it) }
    }.toString()

    companion object {
        /** [token] null ise sunucudaki özel hak silinir (varsayılan hak). */
        fun hak(token: Int?) = KullaniciDegisikligi(tokenGonder = true, tokenGunluk = token)
        fun durum(durum: String) = KullaniciDegisikligi(durum = durum)
        fun rol(rol: String) = KullaniciDegisikligi(rol = rol)
    }
}

/** POST /yonetim/davet gövdesi (kullanicilar.js ile aynı alanlar). */
@Serializable
data class DavetIstegi(
    val adet: Int = 1,
    val kullanim: Int = 1,
    @SerialName("token_gunluk") val tokenGunluk: Int? = null,
    val notu: String? = null,
    val yonetici: Boolean = false,
)

@Serializable
data class DavetYaniti(val kodlar: List<String> = emptyList())

// ---------------------------------------------------------------- başvurular

@Serializable
data class Kontenjan(
    val sinir: Int = 0,
    val etkin: Int = 0,
    @SerialName("acik_davet") val acikDavet: Int = 0,
    val dolu: Int = 0,
    @SerialName("bugun_onay") val bugunOnay: Int = 0,
)

@Serializable
data class Basvuru(
    val id: String,
    val ad: String? = null,
    val eposta: String,
    val neden: String? = null,
    val durum: String,
    val olusturma: Long = 0,
    val dogrulama: Long? = null,
    val karar: Long? = null,
    /** SQL'den 0/1 ya da null (onaylanmamış) gelir. */
    @SerialName("davet_kullanildi") val davetKullanildi: Int? = null,
) {
    val davetKullanildiMi: Boolean? get() = davetKullanildi?.let { it != 0 }
}

@Serializable
data class BasvurularYaniti(
    val basvurular: List<Basvuru> = emptyList(),
    val sayilar: Map<String, Int> = emptyMap(),
    val kontenjan: Kontenjan = Kontenjan(),
    @SerialName("posta_bugun") val postaBugun: Int = 0,
    @SerialName("posta_siniri") val postaSiniri: Int = 0,
    @SerialName("posta_hazir") val postaHazir: Boolean = false,
)

/** POST /yonetim/basvuru/{id} yanıtı. */
@Serializable
data class BasvuruKarari(val tamam: Boolean = false, val durum: String = "", val bildirildi: Boolean = false)

/** POST /yonetim/basvuru-kontenjan yanıtı. */
@Serializable
data class KontenjanYaniti(val kontenjan: Kontenjan)

@Serializable
data class BasvuruKararIstegi(val karar: String, val bildir: Boolean = false)

@Serializable
data class KontenjanIstegi(val kontenjan: Int)

@Serializable
data class VarsayilanHakIstegi(@SerialName("varsayilan_token") val varsayilanToken: Int)
