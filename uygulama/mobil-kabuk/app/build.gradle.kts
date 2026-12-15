// :app — tek iş: Kaan sitesini TWA olarak açmak + "Kaan'a sor" metnini siteye iletmek. Arayüzün tamamı sitededir.
plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "tr.com.tiyatrotist.kaan"
    compileSdk = 36   // androidx.browser 1.10.0 (billing 1.2.0) gereği; targetSdk ayrı

    defaultConfig {
        applicationId = "tr.com.tiyatrotist.kaan"   // eski uygulamayla AYNI: üstüne güncelleme olarak kurulur
        minSdk = 26
        targetSdk = 36                               // Play: 31.08.2026'dan beri güncellemeler API 36 hedeflemeli
        versionCode = 5                              // eski uygulama 2'deydi; her yayında 1 artır (docs/YAYIN.md). 4: ana ekran bileşeni, 5: köprülü sesli sohbet
        versionName = "0.4.1"
    }

    buildTypes {
        debug {
            // Deneme sürümü eski uygulamanın yanına AYRI kurulur (eski uygulamanın yerel sohbetleri silinmesin)
            applicationIdSuffix = ".deneme"
            resValue("string", "app_name", "Kaan (deneme)")
        }
        release {
            resValue("string", "app_name", "Kaan")
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(libs.androidbrowserhelper)
    implementation(libs.androidbrowserhelper.billing)   // Play Billing hazır, sunucuda kapalı (README)
}
