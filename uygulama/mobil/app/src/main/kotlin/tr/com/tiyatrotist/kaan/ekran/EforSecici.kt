// Hızlı/Dengeli/Ayrıntılı cevap eforu seçimi: üst çubuk çipi (geniş ekran) ve ⋯ menüsü alt listesi (dar ekran).
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.AssistChip
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.minimumInteractiveComponentSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import tr.com.tiyatrotist.kaan.mantik.CevapAyari
import tr.com.tiyatrotist.kaan.mantik.Efor
import tr.com.tiyatrotist.kaan.mantik.efor

/** Eşleşen ön ayarın adı; hiçbirine uymuyorsa "Özel". */
fun CevapAyari.eforEtiketi(): String = efor()?.etiket ?: "Özel"

/** Üç ön ayar satırı (etiket + açıklama, seçili olana işaret). [onSec] ön ayarı uygular; menüyü kapatmak çağıranın işi. */
@Composable
fun EforSatirlari(cevap: CevapAyari, onSec: (Efor) -> Unit) {
    val secili = cevap.efor()
    Efor.entries.forEach { e ->
        DropdownMenuItem(
            text = {
                Column {
                    Text(e.etiket)
                    Text(e.aciklama, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            },
            leadingIcon = {
                if (e == secili) Icon(Icons.Filled.Check, contentDescription = "Seçili")
                else Box(Modifier.size(24.dp))
            },
            onClick = { onSec(e) },
        )
    }
}

/** Üst çubuktaki küçük çip ("Dengeli ▾"); dokununca açılır menü. Dokunma alanı en az 48 dp. */
@Composable
fun EforCipi(cevap: CevapAyari, onSec: (Efor) -> Unit) {
    var acik by rememberSaveable { mutableStateOf(false) }
    val etiket = cevap.eforEtiketi()
    Box(Modifier.minimumInteractiveComponentSize(), contentAlignment = Alignment.Center) {
        AssistChip(
            onClick = { acik = true },
            label = { Text(etiket, maxLines = 1) },
            trailingIcon = { Icon(Icons.Filled.ArrowDropDown, contentDescription = null, modifier = Modifier.size(18.dp)) },
            modifier = Modifier.semantics { contentDescription = "Cevap eforu: $etiket" },
        )
        DropdownMenu(expanded = acik, onDismissRequest = { acik = false }) {
            EforSatirlari(cevap) { acik = false; onSec(it) }
        }
    }
}
