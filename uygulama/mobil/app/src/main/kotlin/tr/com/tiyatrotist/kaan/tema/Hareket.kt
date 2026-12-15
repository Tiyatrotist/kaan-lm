// Tek hareket yayı ve sistem animasyon ölçeği 0 ise animasyonu kapatma.
package tr.com.tiyatrotist.kaan.tema

import android.content.Context
import android.provider.Settings
import androidx.compose.animation.core.FiniteAnimationSpec
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.snap
import androidx.compose.animation.core.spring
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext

/** Uygulamanın tek geçiş yayı (sonlu: boyut/sınır/görünürlük geçişleri de kullanır); animasyonlar kapalıysa anında geçiş. */
@Composable
fun <T> kaanGecis(): FiniteAnimationSpec<T> {
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) } // her recomposition'da Settings okunmasın
    return if (kapali) {
        snap<T>()
    } else {
        spring<T>(dampingRatio = 0.8f, stiffness = Spring.StiffnessMediumLow)
    }
}

/** Kullanıcı sistem ayarlarında animasyon ölçeğini 0'a çekmişse true. */
fun animasyonlarKapali(context: Context): Boolean =
    Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f
