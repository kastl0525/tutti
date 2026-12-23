import java.io.File

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Eine Version für das ganze Repo: ../../VERSION
val tuttiVersion: String = File(rootDir, "../VERSION").readText().trim()
val versionParts = tuttiVersion.split(".").map { it.toIntOrNull() ?: 0 }

// Fester Schlüssel für Releases (docs/release.md); ohne ihn signiert der Debug-Schlüssel (CI, lokale Builds).
val releaseKeystore: String? = System.getenv("TUTTI_KEYSTORE")?.takeIf { it.isNotBlank() }

android {
    namespace = "io.github.kastl0525.tutti"
    compileSdk = 34

    defaultConfig {
        applicationId = "io.github.kastl0525.tutti"
        minSdk = 26
        targetSdk = 34
        versionCode = versionParts[0] * 10000 + versionParts.getOrElse(1) { 0 } * 100 + versionParts.getOrElse(2) { 0 }
        versionName = tuttiVersion
    }

    signingConfigs {
        if (releaseKeystore != null) {
            create("release") {
                storeFile = File(releaseKeystore)
                storePassword = System.getenv("TUTTI_KEYSTORE_PASSWORD")
                keyAlias = "tutti"
                keyPassword = System.getenv("TUTTI_KEYSTORE_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName(if (releaseKeystore != null) "release" else "debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    testOptions {
        unitTests.isReturnDefaultValues = true
        unitTests.isIncludeAndroidResources = true
        unitTests.all { test ->
            // Bildschirmfotos (ScreenshotTest, Robolectric) nur auf Wunsch: gradle … -PtuttiScreens=<ordner>
            val dir = project.findProperty("tuttiScreens") as String?
            if (dir == null) {
                test.exclude("**/ScreenshotTest*")
            } else {
                test.systemProperty("tutti.screens", dir)
                test.maxHeapSize = "2g"
            }
            // Gegen den echten Server (RealServerTest): python tools/e2e_tablet.py gradle …
            val e2e = project.findProperty("tuttiE2e") as String?
            if (e2e == null) {
                test.exclude("**/RealServerTest*")
            } else {
                test.systemProperty("tutti.e2e", e2e)
                test.maxHeapSize = "2g"
                test.jvmArgs("--add-opens=java.base/java.net=ALL-UNNAMED") // PATCH mit HttpURLConnection
                test.outputs.upToDateWhen { false }
            }
        }
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.09.03")
    implementation(composeBom)
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-compose:1.9.2")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.6")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.6")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-core")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")

    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    testImplementation("org.robolectric:robolectric:4.13")
    testImplementation("androidx.test:core:1.6.1")
    testImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
}
