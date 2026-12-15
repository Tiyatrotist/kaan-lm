// Kaan Android kabuğu: siteyi (kaan.tiyatrotist.com.tr) Chrome motoruyla tam ekran açan ince uygulama (Trusted Web Activity).
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

plugins {
    // JVM 17 araç zinciri yerelde yoksa otomatik indirilmesi için.
    id("org.gradle.toolchains.foojay-resolver-convention") version "0.8.0"
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "kaan-kabuk"
include(":app")
