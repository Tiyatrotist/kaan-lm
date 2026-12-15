// Sohbet çekmecesi (gruplu, aranabilir liste) ile yeniden adlandırma ve silme onayı pencereleri.
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.NavigationDrawerItem
import androidx.compose.material3.NavigationDrawerItemDefaults
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.FilledTonalButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import java.time.ZoneId
import tr.com.tiyatrotist.kaan.mantik.Grup
import tr.com.tiyatrotist.kaan.mantik.Sohbet
import tr.com.tiyatrotist.kaan.mantik.SohbetArsivi
import tr.com.tiyatrotist.kaan.mantik.ara
import tr.com.tiyatrotist.kaan.mantik.gruplar

private const val ARAMA_ESIGI = 6 // sitedeki gibi: arama kutusu 6+ sohbette görünür
private const val AD_SINIRI = 60

// Liste satırları: grup başlığı ya da sohbet.
private sealed interface Satir {
    data class Baslik(val grup: Grup) : Satir
    data class Oge(val sohbet: Sohbet) : Satir
}

@Composable
fun SohbetCekmecesi(
    arsiv: SohbetArsivi,
    acik: Boolean,
    onYeni: () -> Unit,
    onSec: (String) -> Unit,
    onSabitle: (String, Boolean) -> Unit,
    onAdlandir: (String) -> Unit, // pencereyi ekran açar
    onSil: (String) -> Unit, // onay penceresini ekran açar
) {
    var sorgu by rememberSaveable { mutableStateOf("") }
    val aramaVar = arsiv.sohbetler.size >= ARAMA_ESIGI || sorgu.isNotEmpty()
    LaunchedEffect(acik) { if (!acik) sorgu = "" } // kapanınca arama temizlenir
    // Zaman ve bölge yalnız bu uçta alınır; mantık saf kalır. Çekmece her açılışında "şimdi" yenilenir.
    val simdi = remember(acik) { System.currentTimeMillis() }
    val satirlar = remember(arsiv.sohbetler, sorgu, simdi) {
        gruplar(arsiv.sohbetler.ara(sorgu), simdi, ZoneId.systemDefault())
            .flatMap { (g, l) -> listOf<Satir>(Satir.Baslik(g)) + l.map { Satir.Oge(it) } }
    }

    ModalDrawerSheet(modifier = Modifier.widthIn(max = 320.dp)) {
        Column(Modifier.padding(horizontal = 12.dp, vertical = 12.dp)) {
            FilledTonalButton(onClick = onYeni, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Icon(Icons.Filled.Add, contentDescription = null)
                Text("Yeni sohbet", modifier = Modifier.padding(start = 8.dp))
            }
            if (aramaVar) {
                OutlinedTextField(
                    value = sorgu,
                    onValueChange = { sorgu = it },
                    singleLine = true,
                    placeholder = { Text("Sohbetlerde ara") },
                    modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                )
            }
        }
        if (satirlar.isEmpty()) {
            Text(
                text = if (sorgu.isNotEmpty()) "Eşleşen sohbet yok." else "Henüz sohbet yok.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 16.dp),
            )
        } else {
            LazyColumn(Modifier.fillMaxWidth().padding(horizontal = 12.dp)) {
                items(satirlar, key = { if (it is Satir.Oge) it.sohbet.id else "g-" + (it as Satir.Baslik).grup.name }) { satir ->
                    when (satir) {
                        is Satir.Baslik -> Text(
                            satir.grup.etiket,
                            style = MaterialTheme.typography.labelLarge,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.padding(start = 16.dp, top = 16.dp, bottom = 4.dp).semantics { heading() },
                        )
                        is Satir.Oge -> SohbetSatiri(
                            satir.sohbet, satir.sohbet.id == arsiv.aktif,
                            onSec = { onSec(satir.sohbet.id) },
                            onSabitle = { onSabitle(satir.sohbet.id, !satir.sohbet.sabit) },
                            onAdlandir = { onAdlandir(satir.sohbet.id) },
                            onSil = { onSil(satir.sohbet.id) },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun SohbetSatiri(s: Sohbet, aktif: Boolean, onSec: () -> Unit, onSabitle: () -> Unit, onAdlandir: () -> Unit, onSil: () -> Unit) {
    var menu by remember { mutableStateOf(false) }
    NavigationDrawerItem(
        label = { Text(s.baslik, maxLines = 1, overflow = TextOverflow.Ellipsis) },
        selected = aktif,
        onClick = onSec,
        badge = {
            Box {
                IconButton(onClick = { menu = true }) { Icon(Icons.Filled.MoreVert, contentDescription = "Sohbet seçenekleri: ${s.baslik}") }
                DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                    DropdownMenuItem(text = { Text(if (s.sabit) "Sabitlemeyi kaldır" else "Sabitle") }, onClick = { menu = false; onSabitle() })
                    DropdownMenuItem(text = { Text("Yeniden adlandır") }, onClick = { menu = false; onAdlandir() })
                    DropdownMenuItem(
                        text = { Text("Sil", color = MaterialTheme.colorScheme.error) },
                        onClick = { menu = false; onSil() },
                    )
                }
            }
        },
        modifier = Modifier.padding(NavigationDrawerItemDefaults.ItemPadding).heightIn(min = 48.dp),
    )
}

/** Ad ≤60 karakter (girişte kesilir); boş kaydedilirse mantık başlığı otomatik üretir. */
@Composable
fun AdlandirPenceresi(baslik: String, onKaydet: (String) -> Unit, onVazgec: () -> Unit) {
    var ad by rememberSaveable { mutableStateOf(baslik) }
    AlertDialog(
        onDismissRequest = onVazgec,
        title = { Text("Yeniden adlandır") },
        text = {
            OutlinedTextField(
                value = ad,
                onValueChange = { ad = it.take(AD_SINIRI) },
                singleLine = true,
                label = { Text("Sohbet adı") },
                modifier = Modifier.fillMaxWidth(),
            )
        },
        confirmButton = { TextButton(onClick = { onKaydet(ad) }) { Text("Kaydet") } },
        dismissButton = { TextButton(onClick = onVazgec) { Text("Vazgeç") } },
    )
}

@Composable
fun SilOnayPenceresi(baslik: String, onSil: () -> Unit, onVazgec: () -> Unit) {
    AlertDialog(
        onDismissRequest = onVazgec,
        title = { Text("Sohbet silinsin mi?") },
        text = { Text(baslik, maxLines = 3, overflow = TextOverflow.Ellipsis) },
        confirmButton = { TextButton(onClick = onSil) { Text("Sil", color = MaterialTheme.colorScheme.error) } },
        dismissButton = { TextButton(onClick = onVazgec) { Text("Vazgeç") } },
    )
}
