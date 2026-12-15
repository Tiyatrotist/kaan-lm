// "Paylaştıkların" tam ekranı: sunucudaki paylaşım kayıtları, tek tek ve toplu silme (onaylı).
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.layout.Column
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.ThumbDown
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import java.time.ZoneId
import tr.com.tiyatrotist.kaan.mantik.PaylasimKaydi
import tr.com.tiyatrotist.kaan.mantik.paylasimZamani
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

/** [onYereldenKaldir]: silinen kayıtların cevaplarındaki "paylaşıldı" işareti sohbetlerden de kalksın. */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun PaylasimlarEkrani(onGeri: () -> Unit, onYereldenKaldir: (Set<String>?) -> Unit) {
    val vm: HesapViewModel = viewModel()
    val hesap by vm.durum.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.paylasimlariYukle() }
    var silinecek by remember { mutableStateOf<PaylasimKaydi?>(null) }
    var hepsiSilinecek by remember { mutableStateOf(false) }
    val renk = LocalKaanRenk.current
    val liste = hesap.paylasimlar

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("Paylaştıkların", modifier = Modifier.semantics { heading() }) },
                navigationIcon = {
                    IconButton(onClick = onGeri) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Geri") }
                },
                actions = {
                    if (!liste.isNullOrEmpty()) {
                        TextButton(onClick = { hepsiSilinecek = true }, modifier = Modifier.heightIn(min = 48.dp)) {
                            Text("Tümünü sil", color = MaterialTheme.colorScheme.error)
                        }
                    }
                },
            )
        },
    ) { ic ->
        Box(Modifier.fillMaxSize().padding(ic)) {
            when {
                liste == null -> Text(
                    hesap.paylasimHatasi ?: "Yükleniyor…",
                    modifier = Modifier.padding(16.dp),
                    color = if (hesap.paylasimHatasi != null) MaterialTheme.colorScheme.error else renk.murekkep2,
                )
                liste.isEmpty() -> Text("Henüz paylaştığın cevap yok.", modifier = Modifier.padding(16.dp), color = renk.murekkep2)
                else -> Column {
                    hesap.paylasimHatasi?.let { Text(it, modifier = Modifier.padding(16.dp), color = MaterialTheme.colorScheme.error) }
                    LazyColumn(Modifier.fillMaxSize()) {
                        items(liste, key = { it.id }) { k ->
                            Row(
                                Modifier.fillMaxWidth().padding(start = 16.dp, end = 4.dp, top = 4.dp, bottom = 4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Text(k.soru, maxLines = 2, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.bodyLarge) // düz metin
                                    FlowRow(verticalArrangement = Arrangement.Center, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Text(paylasimZamani(k.zaman, ZoneId.systemDefault()), style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
                                        when (k.kullaniciPuani) {
                                            1 -> Icon(Icons.Filled.ThumbUp, "İyi cevap", Modifier.size(16.dp), tint = renk.murekkep2)
                                            -1 -> Icon(Icons.Filled.ThumbDown, "Kötü cevap", Modifier.size(16.dp), tint = renk.murekkep2)
                                        }
                                        if (k.egitimIzni) {
                                            Surface(shape = RoundedCornerShape(8.dp), color = MaterialTheme.colorScheme.surfaceVariant) {
                                                Text("eğitime açık", Modifier.padding(horizontal = 8.dp, vertical = 2.dp), style = MaterialTheme.typography.labelSmall)
                                            }
                                        }
                                    }
                                }
                                IconButton(onClick = { silinecek = k }) {
                                    Icon(Icons.Filled.Delete, contentDescription = "Sil: ${k.soru}", tint = renk.murekkep2)
                                }
                            }
                            HorizontalDivider()
                        }
                    }
                }
            }
        }
    }

    silinecek?.let { k ->
        AlertDialog(
            onDismissRequest = { silinecek = null },
            title = { Text("Bu paylaşım silinsin mi?") },
            text = { Text("Kayıt sunucudan silinir.") },
            confirmButton = { TextButton(onClick = { silinecek = null; vm.paylasimSil(k, onYereldenKaldir) }) { Text("Sil") } },
            dismissButton = { TextButton(onClick = { silinecek = null }) { Text("Vazgeç") } },
        )
    }
    if (hepsiSilinecek) {
        AlertDialog(
            onDismissRequest = { hepsiSilinecek = false },
            title = { Text("Tüm paylaştıkların silinsin mi?") },
            text = { Text("Kayıtlar sunucudan silinir.") },
            confirmButton = { TextButton(onClick = { hepsiSilinecek = false; vm.tumPaylasimlariSil(onYereldenKaldir) }) { Text("Tümünü sil") } },
            dismissButton = { TextButton(onClick = { hepsiSilinecek = false }) { Text("Vazgeç") } },
        )
    }
}
