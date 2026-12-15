// Sohbet arşivini filesDir/sohbetler.json'a atomik yazan/okuyan yerel depo; v1'in sohbet.json'unu ilk açılışta taşır. G/Ç çağıranın iş parçacığında yapılır.
package tr.com.tiyatrotist.kaan.depo

import android.content.Context
import java.io.File
import java.io.FileOutputStream
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.UUID
import tr.com.tiyatrotist.kaan.mantik.KaanJson
import tr.com.tiyatrotist.kaan.mantik.SohbetArsivi
import tr.com.tiyatrotist.kaan.mantik.SohbetDurumu
import tr.com.tiyatrotist.kaan.mantik.eskiDurumdanArsiv
import tr.com.tiyatrotist.kaan.mantik.onar
import tr.com.tiyatrotist.kaan.mantik.yuklemeSonrasiOnar

class ArsivDeposu(context: Context) {
    private val klasor = context.applicationContext.filesDir
    private val dosya = File(klasor, "sohbetler.json")
    private val gecici = File(klasor, "sohbetler.json.gecici")
    private val eskiDosya = File(klasor, "sohbet.json")

    /** Bozuk dosya sonraki kayıtta ezilmesin: `.bozuk` adıyla kenara alınır (eski .bozuk varsa üzerine yazılır). */
    private fun bozukAl(f: File) {
        try {
            Files.move(f.toPath(), File(klasor, f.name + ".bozuk").toPath(), StandardCopyOption.REPLACE_EXISTING)
        } catch (e: Exception) {
        }
    }

    /**
     * sohbetler.json yoksa v1 sohbet.json taşınır: yeni dosya yazılır, SONRA eskisi silinir.
     * Dosya yoksa ya da bozuksa boş arşiv döner; her durumda yarım kalmış mesajlar onarılır.
     */
    @Synchronized
    fun yukle(): SohbetArsivi {
        val yeni = if (!dosya.exists()) null else try {
            KaanJson.decodeFromString(SohbetArsivi.serializer(), dosya.readText())
        } catch (e: Exception) {
            bozukAl(dosya)
            null
        }
        // Yeni dosya sağlamsa artakalan v1 dosyası silinmiş sohbetleri geri getirmesin; bozuksa v1'den taşınır.
        val okunan = if (yeni != null) yeni.also { eskiDosya.delete() } else eskidenTasi()
        return okunan.copy(sohbetler = okunan.sohbetler.map { it.copy(durum = it.durum.yuklemeSonrasiOnar()) }).onar()
    }

    private fun eskidenTasi(): SohbetArsivi {
        if (!eskiDosya.exists()) return SohbetArsivi()
        val eski = try {
            KaanJson.decodeFromString(SohbetDurumu.serializer(), eskiDosya.readText())
        } catch (e: Exception) {
            bozukAl(eskiDosya)
            return SohbetArsivi()
        }
        val arsiv = eskiDurumdanArsiv(eski.yuklemeSonrasiOnar(), UUID.randomUUID().toString(), System.currentTimeMillis())
        try {
            kaydet(arsiv)
            eskiDosya.delete()
        } catch (e: java.io.IOException) { // yazılamadı: eski dosya kalır, sonraki açılışta yeniden denenir
        }
        return arsiv
    }

    /** Önce geçici dosyaya yazar, sonra atomik olarak asıl dosyanın üzerine taşır. */
    @Synchronized
    fun kaydet(a: SohbetArsivi) {
        val bayt = KaanJson.encodeToString(SohbetArsivi.serializer(), a).toByteArray()
        // fsync: güç kaybında rename veri bloklarından önce kalıcılaşıp boş dosya bırakmasın
        FileOutputStream(gecici).use { it.write(bayt); it.fd.sync() }
        Files.move(gecici.toPath(), dosya.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
    }

    @Synchronized
    fun sil() {
        dosya.delete()
        gecici.delete()
        eskiDosya.delete() // v1 artığı silinen sohbetleri geri getirmesin
        File(klasor, "sohbet.json.gecici").delete()
    }
}
