// Yaş doğrulama sayfası: rıza, kamera izni, dairesel önizleme + 60 çizgili halka ve sonuç (sitedeki yaş penceresiyle aynı metinler).
package tr.com.tiyatrotist.kaan.ekran

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.view.PreviewView
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Person
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.scale
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlinx.coroutines.delay
import tr.com.tiyatrotist.kaan.kamera.KareYakalayici
import tr.com.tiyatrotist.kaan.mantik.YasDurumu
import tr.com.tiyatrotist.kaan.mantik.tas.tohumdan
import tr.com.tiyatrotist.kaan.mantik.yasBasarisizMetni
import tr.com.tiyatrotist.kaan.tema.KaanLogo
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk
import tr.com.tiyatrotist.kaan.tema.animasyonlarKapali
import tr.com.tiyatrotist.kaan.tema.kaanGecis

private const val YAS_GIZLILIK_ADRESI = "https://kaan.tiyatrotist.com.tr/tanitim/gizlilik.html#yas"
private const val YAS_ACIKLAMA =
    "Kaan 18 yaşından büyükler için. Yazdıklarından 18 yaşından küçük olabileceğini düşündük. Devam etmek için kameraya birkaç saniye bakıp başını söylenen yöne çevirmen yeterli."
private const val CIZGI_SAYISI = 60
private const val TIK_SURESI_MS = 1700L // sitedeki başarı bekleyişi

@Composable
fun YasEkrani(onGeri: () -> Unit) {
    val vm: YasViewModel = viewModel()
    val g by vm.gorunum.collectAsStateWithLifecycle()
    val context = LocalContext.current
    // Sayfadan çıkınca (geri, sonuç) durum temizlenir ki yeniden açılış rıza ekranından başlasın; ekran döndürme sayılmaz.
    DisposableEffect(vm) { onDispose { if (context.etkinlik()?.isChangingConfigurations != true) vm.sifirla() } }
    val renk = LocalKaanRenk.current
    val durum = g.durum
    var izinReddedildi by rememberSaveable { mutableStateOf(false) }
    val izinIstegi = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { verildi ->
        izinReddedildi = !verildi
        if (verildi) vm.baslat()
    }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { // ayarlardan izinle dönüş
        if (izinReddedildi && ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) izinReddedildi = false
    }
    LifecycleEventEffect(Lifecycle.Event.ON_STOP) { // arka planda kamera ve istek kesilir; ekran döndürme sayılmaz
        val calisiyor = durum == YasDurumu.Basliyor || durum is YasDurumu.Adim
        if (calisiyor && context.etkinlik()?.isChangingConfigurations != true) vm.sifirla("Uygulamadan çıkınca kamera kapandı. Yeniden başlat.")
    }
    LaunchedEffect(durum == YasDurumu.Dogrulandi) {
        if (durum == YasDurumu.Dogrulandi) { delay(TIK_SURESI_MS); onGeri() }
    }

    val adimda = durum is YasDurumu.Adim
    val bitti = durum == YasDurumu.Dogrulandi || durum is YasDurumu.Basarisiz || durum is YasDurumu.Hata
    Column(
        Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).safeDrawingPadding()
            .verticalScroll(rememberScrollState()).padding(horizontal = 24.dp, vertical = 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Column(Modifier.widthIn(max = 512.dp).fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
            KaanLogo(Modifier.widthIn(max = 200.dp).fillMaxWidth(0.45f), tohum = tohumdan("Kaan"), girisAnimasyonu = false)
            Text(
                if (durum == YasDurumu.Dogrulandi) "Teşekkürler" else "Kısa bir yaş doğrulaması",
                style = MaterialTheme.typography.headlineSmall, textAlign = TextAlign.Center,
                modifier = Modifier.padding(top = 16.dp).semantics { heading() },
            )
            if (durum == YasDurumu.Riza) {
                Text(YAS_ACIKLAMA, color = renk.murekkep2, modifier = Modifier.padding(top = 8.dp))
            }

            YasHalkasi(
                ilerleme = g.ilerleme,
                bekle = durum == YasDurumu.Riza || durum == YasDurumu.Basliyor,
                tamam = durum == YasDurumu.Dogrulandi,
                dolguRengi = if (durum is YasDurumu.Basarisiz || durum is YasDurumu.Hata) MaterialTheme.colorScheme.error else renk.vurgu,
                modifier = Modifier.padding(top = 32.dp, bottom = 16.dp).fillMaxWidth(0.68f).widthIn(max = 240.dp),
            ) {
                if (adimda) KameraOnizleme(vm)
            }

            // Komut metni: değişince ekran okuyucu hemen okur (sitedeki aria-live="assertive").
            Column(
                Modifier.fillMaxWidth().heightIn(min = 32.dp).semantics { liveRegion = LiveRegionMode.Assertive },
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                val komut = when (durum) {
                    is YasDurumu.Adim -> durum.metin
                    YasDurumu.Dogrulandi -> "Doğrulandı"
                    is YasDurumu.Basarisiz -> if (durum.ipucu == "Süre doldu.") "Süre doldu" else "Doğrulanamadı"
                    else -> ""
                }
                Text(komut, fontSize = 18.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center)
                (durum as? YasDurumu.Adim)?.ipucu?.let { Text(it, fontSize = 14.sp, color = renk.murekkep2, textAlign = TextAlign.Center) }
            }

            when (durum) {
                YasDurumu.Riza, YasDurumu.Basliyor -> RizaBolumu(
                    riza = g.riza, onRiza = vm::rizaDegistir, basliyor = durum == YasDurumu.Basliyor, ileti = g.ileti,
                    izinReddedildi = izinReddedildi,
                    onKameraAc = {
                        if (ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
                            izinReddedildi = false
                            vm.baslat()
                        } else {
                            izinIstegi.launch(Manifest.permission.CAMERA)
                        }
                    },
                    onAyarlar = {
                        context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null)))
                    },
                )
                is YasDurumu.Basarisiz -> YasSonucu(yasBasarisizMetni(durum.kalanDeneme), if (durum.kalanDeneme == 0) null else vm::baslat)
                is YasDurumu.Hata -> YasSonucu(durum.mesaj, if (durum.yenidenDenenebilir) vm::baslat else null)
                else -> Unit
            }
            if (durum == YasDurumu.Riza || (bitti && durum != YasDurumu.Dogrulandi)) {
                TextButton(onClick = onGeri, modifier = Modifier.heightIn(min = 48.dp).padding(top = 8.dp)) { Text("Kapat") }
            }
        }
    }
}

@Composable
private fun RizaBolumu(
    riza: Boolean,
    onRiza: (Boolean) -> Unit,
    basliyor: Boolean,
    ileti: String?,
    izinReddedildi: Boolean,
    onKameraAc: () -> Unit,
    onAyarlar: () -> Unit,
) {
    val context = LocalContext.current
    val renk = LocalKaanRenk.current
    Column(Modifier.fillMaxWidth().padding(top = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        // Satırın tamamı tek onay kutusu olarak okunur/dokunulur; "Ayrıntılar" ayrı odaklanır.
        Row(
            Modifier.fillMaxWidth().heightIn(min = 48.dp).toggleable(value = riza, enabled = !basliyor, role = Role.Checkbox, onValueChange = onRiza),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = riza, onCheckedChange = null, enabled = !basliyor, modifier = Modifier.padding(12.dp))
            Text(
                "Yüz görüntümün yaşımı tahmin etmek için sunucuda anlık işlenmesine açık rıza veriyorum. Görüntü kaydedilmez; yalnızca “18+” sonucu tutulur.",
                fontSize = 14.sp, lineHeight = 21.sp, color = renk.murekkep2, modifier = Modifier.padding(end = 4.dp),
            )
        }
        TextButton(onClick = { tarayicidaAc(context, YAS_GIZLILIK_ADRESI) }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Ayrıntılar") }
        Button(onClick = onKameraAc, enabled = riza && !basliyor, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
            if (basliyor) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
            Text("Kamerayı aç", Modifier.padding(start = if (basliyor) 8.dp else 0.dp))
        }
        if (izinReddedildi) {
            Text("Kamera izni olmadan doğrulama yapılamaz.", color = MaterialTheme.colorScheme.error, fontSize = 14.sp, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            TextButton(onClick = onAyarlar, modifier = Modifier.heightIn(min = 48.dp)) { Text("Ayarları aç") }
        }
        ileti?.let {
            Text(it, color = MaterialTheme.colorScheme.error, fontSize = 14.sp, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        }
    }
}

/** Başarısız / hata sonucu: metin ve (varsa) "Yeniden dene". */
@Composable
private fun YasSonucu(metin: String, yeniden: (() -> Unit)?) {
    Column(Modifier.fillMaxWidth().padding(top = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(metin, color = LocalKaanRenk.current.murekkep2, textAlign = TextAlign.Center, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        if (yeniden != null) {
            Button(onClick = yeniden, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp).padding(top = 16.dp)) { Text("Yeniden dene") }
        }
    }
}

/** Ön kamera önizlemesi: açıldığı sürece kare akışı da çalışır; kompozisyondan çıkınca (geri, sonuç, arka plan) kamera bırakılır. */
@Composable
private fun KameraOnizleme(vm: YasViewModel) {
    val context = LocalContext.current
    val sahip = LocalLifecycleOwner.current
    val yakalayici = remember(sahip) { KareYakalayici(context, sahip) }
    // Döngü VM'de yaşar; kompozisyondan çıkış (geri, sonuç, ON_STOP sıfırlaması, döndürme) önce döngüyü, sonra kamerayı keser.
    DisposableEffect(yakalayici) {
        vm.kareleriBaslat(yakalayici.kareler())
        onDispose { vm.kareleriDurdur(); yakalayici.kapat() }
    }
    AndroidView(
        factory = { c ->
            // TextureView kipi: SurfaceView daire kırpmasına uymaz.
            PreviewView(c).apply {
                implementationMode = PreviewView.ImplementationMode.COMPATIBLE
                scaleType = PreviewView.ScaleType.FILL_CENTER
                yakalayici.baglan(this, vm::kameraHatasi)
            }
        },
        modifier = Modifier.fillMaxSize(),
    )
}

/** 60 çizgili halka ([ilerleme] kadarı [dolguRengi]) ve içinde daire; [icerik] daireyi doldurur (önizleme). Animasyonlar kapalıysa durağan. */
@Composable
private fun YasHalkasi(
    ilerleme: Float,
    bekle: Boolean,
    tamam: Boolean,
    dolguRengi: Color,
    modifier: Modifier = Modifier,
    icerik: @Composable () -> Unit,
) {
    val renk = LocalKaanRenk.current
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) }
    val gosterilen by animateFloatAsState(ilerleme, kaanGecis(), label = "yasIlerleme")
    val tikOlcegi by animateFloatAsState(if (tamam) 0.82f else 1f, kaanGecis(), label = "yasTik")
    val donus = if (bekle && !kapali) {
        rememberInfiniteTransition(label = "yasDonus")
            .animateFloat(0f, 360f, infiniteRepeatable(tween(9000, easing = LinearEasing), RepeatMode.Restart), label = "donus").value
    } else {
        0f
    }
    val bos = renk.sinir
    Box(modifier.aspectRatio(1f).clearAndSetSemantics { }, contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize().rotate(donus)) {
            val k = size.width / 200f
            val dolu = (gosterilen.coerceIn(0f, 1f) * CIZGI_SAYISI).roundToInt()
            for (i in 0 until CIZGI_SAYISI) {
                val a = i.toFloat() / CIZGI_SAYISI * 2 * PI - PI / 2 // tepeden başlar, saat yönünde dolar
                val doluMu = i < dolu
                val ic = if (doluMu) 90.1f else 92f // dolu çizgi sitedeki scaleY(1.55) gibi uzar
                val dis = if (doluMu) 100.9f else 99f
                drawLine(
                    color = if (doluMu) dolguRengi else bos,
                    start = Offset((100 + ic * cos(a)).toFloat() * k, (100 + ic * sin(a)).toFloat() * k),
                    end = Offset((100 + dis * cos(a)).toFloat() * k, (100 + dis * sin(a)).toFloat() * k),
                    strokeWidth = 2.6f * k,
                    cap = StrokeCap.Round,
                )
            }
        }
        Box(
            Modifier.fillMaxSize(0.78f).scale(tikOlcegi).clip(CircleShape)
                .background(if (tamam) renk.vurgu else renk.vurgu.copy(alpha = 0.09f)),
            contentAlignment = Alignment.Center,
        ) {
            if (tamam) {
                Icon(Icons.Filled.Check, contentDescription = null, tint = renk.vurguUstu, modifier = Modifier.fillMaxSize(0.5f))
            } else {
                Icon(Icons.Filled.Person, contentDescription = null, tint = renk.sinir, modifier = Modifier.fillMaxSize(0.5f))
                icerik()
            }
        }
    }
}
