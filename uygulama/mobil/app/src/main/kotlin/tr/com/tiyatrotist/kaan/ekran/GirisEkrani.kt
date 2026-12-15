// Giriş ekranı: davet kodunu alır, "Gir" ile oturum açar.
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import tr.com.tiyatrotist.kaan.mantik.tas.tohumdan
import tr.com.tiyatrotist.kaan.tema.KaanLogo

@Composable
fun GirisEkrani(ekran: EkranDurumu, onGir: (String) -> Unit, onKodDegisti: () -> Unit, onBasvur: () -> Unit, onDavetTuketildi: () -> Unit) {
    var kod by rememberSaveable { mutableStateOf("") }
    // Davet bağlantısı: kod yalnız alana yazılır; girişi kullanıcı "Gir" ile başlatır (hazırlanmış bağlantıyla sessiz giriş olmasın).
    LaunchedEffect(ekran.bekleyenDavet) {
        ekran.bekleyenDavet?.let { k ->
            kod = k
            onDavetTuketildi()
        }
    }
    val gonderilebilir = kod.isNotBlank() && !ekran.girisIsleniyor

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .safeDrawingPadding()
            .padding(horizontal = 24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        KaanLogo(
            Modifier.widthIn(max = 360.dp).fillMaxWidth(0.7f).semantics { heading() },
            tohum = tohumdan("Kaan"),
            girisAnimasyonu = true,
        )
        Spacer(Modifier.height(32.dp))
        OutlinedTextField(
            value = kod,
            onValueChange = { kod = it; onKodDegisti() },
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Davet kodu") },
            singleLine = true,
            isError = ekran.girisHatasi != null,
            keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.None, autoCorrectEnabled = false, imeAction = ImeAction.Go),
            keyboardActions = KeyboardActions(onGo = { if (gonderilebilir) onGir(kod) }),
        )
        if (ekran.girisHatasi != null) {
            Text(
                text = ekran.girisHatasi,
                color = MaterialTheme.colorScheme.error,
                fontSize = 14.sp,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(top = 8.dp)
                    .semantics { liveRegion = LiveRegionMode.Polite },
            )
        }
        Spacer(Modifier.height(16.dp))
        Button(onClick = { onGir(kod) }, enabled = gonderilebilir, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
            if (ekran.girisIsleniyor) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
            else Text("Gir")
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Davetin yok mu?", fontSize = 14.sp)
            TextButton(onClick = onBasvur, modifier = Modifier.heightIn(min = 48.dp)) { Text("Beta’ya başvur") }
        }
    }
}
