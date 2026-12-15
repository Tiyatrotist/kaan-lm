// Rıza penceresi (ilk girişte bir kez) ve Ayarlar'la paylaşılan rıza anahtarı satırı; metinler sitedeki pencereden.
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

const val AYDINLATMA_ADRESI = "https://kaan.tiyatrotist.com.tr/tanitim/gizlilik.html#geri-bildirim"

/** Başlık + açıklama + anahtar; tüm satır dokunulabilir. */
@Composable
internal fun RizaSatiri(baslik: String, aciklama: String, acik: Boolean, onDegisti: (Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 56.dp).toggleable(value = acik, role = Role.Switch, onValueChange = onDegisti),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(Modifier.weight(1f).padding(vertical = 6.dp)) {
            Text(baslik, style = MaterialTheme.typography.bodyLarge)
            Text(aciklama, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = acik, onCheckedChange = null)
    }
}

/**
 * İki anahtar KAPALI açılır ([egitimBaslangic]: onaylı hesapta "Hep paylaş"la açılırsa eğitim izni mevcut değerinde kalır).
 * Kapatmak (geri/dışarı) hiçbir şey göndermez; yalnız [onDevam] gönderir.
 */
@Composable
fun RizaPenceresi(egitimBaslangic: Boolean, isleniyor: Boolean, hata: String?, onDevam: (Boolean, Boolean) -> Unit, onKapat: () -> Unit) {
    var degerlendirme by rememberSaveable { mutableStateOf(false) }
    var egitim by rememberSaveable { mutableStateOf(egitimBaslangic) }
    val context = LocalContext.current
    AlertDialog(
        onDismissRequest = onKapat,
        title = { Text("Kaan’ın gelişmesine yardım et", modifier = Modifier.semantics { heading() }) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Kaan küçük ve yeni bir model. Cevaplarını görüp düzeltebilirsek çok daha hızlı gelişir. Aşağıdaki iki izin kapalı geliyor; yardım etmek istersen aç. Kararını sonra da Ayarlar → Geri bildirim’den değiştirebilirsin.")
                RizaSatiri(
                    "Cevapları değerlendirme için paylaş",
                    "Sorduğun soru, Kaan’ın cevabı ve önceki birkaç mesaj Kaan ekibine gider; doğruluğu puanlanır.",
                    degerlendirme,
                ) { degerlendirme = it }
                RizaSatiri(
                    "Modeli eğitmek için de kullanılabilir",
                    "Kapalıysa paylaştıkların yalnızca ölçüm için kullanılır, eğitime girmez.",
                    egitim,
                ) { egitim = it }
                Text(
                    "Adın kayıtlarda yer almaz; paylaştıklarını istediğin an silebilirsin. Telefon, adres, T.C. kimlik numarası gibi bilgileri yazma.",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                TextButton(onClick = { tarayicidaAc(context, AYDINLATMA_ADRESI) }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Aydınlatma metni") }
                hata?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) }
            }
        },
        confirmButton = { TextButton(onClick = { onDevam(degerlendirme, egitim) }, enabled = !isleniyor) { Text("Devam et") } },
    )
}
