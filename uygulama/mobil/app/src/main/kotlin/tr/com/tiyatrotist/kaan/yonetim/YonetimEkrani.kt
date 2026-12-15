// Yönetim paneli kabuğu: "Yönetim" başlığı + geri, dört sekme; erişim engelinde sitenin mesajı.
package tr.com.tiyatrotist.kaan.yonetim

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle

private val SEKMELER = listOf("Değerlendir", "Kullanıcılar", "Sürümler", "Başvurular")

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun YonetimEkrani(vm: YonetimViewModel, onGeri: () -> Unit) {
    val durum by vm.durum.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.baslat() }

    val snackbar = remember { SnackbarHostState() }
    val ileti = durum.ileti
    LaunchedEffect(ileti) {
        if (ileti != null) {
            snackbar.showSnackbar(ileti.metin)
            vm.iletiTuketildi(ileti.id)
        }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbar) },
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("Yönetim", modifier = Modifier.semantics { heading() }) },
                navigationIcon = {
                    IconButton(onClick = onGeri) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Geri") }
                },
            )
        },
    ) { ic ->
        Column(Modifier.fillMaxSize().padding(ic)) {
            val engel = durum.engel
            if (engel != null) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(engel.metin, style = MaterialTheme.typography.bodyLarge)
                    TextButton(onClick = onGeri, modifier = Modifier.heightIn(min = 48.dp)) { Text(engel.dugme) }
                }
            } else {
                ScrollableTabRow(selectedTabIndex = durum.sekme, edgePadding = 0.dp, containerColor = MaterialTheme.colorScheme.background) {
                    SEKMELER.forEachIndexed { i, ad ->
                        Tab(selected = durum.sekme == i, onClick = { vm.sekmeSec(i) }, modifier = Modifier.heightIn(min = 48.dp)) {
                            Text(ad, modifier = Modifier.padding(horizontal = 4.dp, vertical = 14.dp))
                        }
                    }
                }
                when (durum.sekme) {
                    0 -> DegerlendirSekmesi(vm, durum.degerlendir)
                    1 -> KullanicilarSekmesi(vm, durum.kullanicilar)
                    2 -> SurumlerSekmesi(vm, durum.surumler)
                    else -> BasvurularSekmesi(vm, durum.basvurular)
                }
            }
        }
    }
}
