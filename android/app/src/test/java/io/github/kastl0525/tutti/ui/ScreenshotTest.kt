package io.github.kastl0525.tutti.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import androidx.activity.ComponentActivity
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.getBoundsInRoot
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.width
import androidx.test.core.app.ApplicationProvider
import io.github.kastl0525.tutti.core.Annotations
import io.github.kastl0525.tutti.core.Note
import io.github.kastl0525.tutti.core.Stamp
import io.github.kastl0525.tutti.core.Stroke
import io.github.kastl0525.tutti.core.Symbol
import io.github.kastl0525.tutti.data.Store
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.ByteArrayOutputStream
import java.io.File
import kotlin.random.Random

/**
 * Bildschirmfotos der Tablet-App mit Beispieldaten (kein Server nötig).
 * Läuft nur mit `gradle -p android testDebugUnitTest -PtuttiScreens=<ordner>`; der Workflow
 * android-screens.yml legt die Bilder auf den Branch `screenshots`.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w1280dp-h800dp-land-mdpi")
class ScreenshotTest {
    @get:Rule
    val rule = createAndroidComposeRule<ComponentActivity>()

    private val out = File(System.getProperty("tutti.screens") ?: "build/screens").apply { mkdirs() }

    private val marches = listOf(
        "Arosa", "Florentiner Marsch", "Mein Heimatland", "Kaiserjäger", "Dem Land Tirol die Treue",
        "O du mein Österreich", "Castaldo", "Gruß an Kiel", "Alte Kameraden", "Radetzky-Marsch",
        "Erzherzog-Albrecht-Marsch", "Fliegermarsch",
    )
    private val pieces = listOf("Arsenal", "Feuerwerksmusik", "Böhmischer Traum", "Abendlied", "Festliche Fanfare")

    private fun seed(): AppViewModel {
        val app = ApplicationProvider.getApplicationContext<Application>()
        val store = Store(app)
        val h = "a".repeat(64)
        var page = 1
        val pageKinds = mutableMapOf<Int, Boolean>()
        fun pages(n: Int, konzert: Boolean) = (1..n).joinToString(",") {
            pageKinds[page] = konzert
            """{"id": ${page++}, "hash": "$h"}"""
        }
        val m1 = marches.mapIndexed { i, n -> """{"id": ${i + 1}, "name": "$n", "label": "${i + 1}", "pages": [${pages(if (i == 1) 2 else 1, false)}]}""" }
        val k1 = pieces.mapIndexed { i, n -> """{"id": ${100 + i}, "name": "$n", "label": "${i + 1}", "pages": [${pages(if (i == 0) 3 else 2, true)}]}""" }
        val k2 = listOf("Stille Nacht", "Andachtsjodler", "Es wird scho glei dumpa").mapIndexed { i, n ->
            """{"id": ${200 + i}, "name": "$n", "label": "${i + 1}", "pages": [${pages(1, true)}]}"""
        }
        val json = """{"generated_at": "2026-12-21T10:00:00Z", "books": [
            {"id": 1, "name": "Marschbuch 1", "kind": "marsch", "marches": [${m1.joinToString(",")}]},
            {"id": 2, "name": "Frühjahrskonzert 2027", "kind": "konzert", "marches": [${k1.joinToString(",")}]},
            {"id": 3, "name": "Weihnachten", "kind": "konzert", "marches": [${k2.joinToString(",")}]}]}"""
        store.assigned = mapOf("Horn_1" to "Horn 1", "Horn_2" to "Horn 2", "Tenorhorn_1" to "Tenorhorn 1")
        store.instrument = "Horn_1"
        store.musician = "Florian Kastl"
        store.marksToCheck = setOf(13)
        store.server = io.github.kastl0525.tutti.core.ServerAddress("192.168.1.20", 5000)
        store.saveManifest("Horn_1", json)
        for ((id, konzert) in pageKinds) store.pageFile("Horn_1", id).writeBytes(fakeScore(id, konzert))
        store.setNewPieces("Horn_1", setOf(101, 102, 3))
        store.lastSync = System.currentTimeMillis()
        val red = Annotations.COLORS[0]
        store.saveMarks(
            13,
            listOf(
                Stroke(Annotations.MARKER, Annotations.MARKER_WIDTH, listOf(0.12f to 0.205f, 0.55f to 0.205f)),
                Stroke(red, 0.004f, listOf(0.62f to 0.29f, 0.66f to 0.31f, 0.71f to 0.29f, 0.74f to 0.27f)),
                Stamp(Symbol.MF, 0.2f, 0.27f, 0.05f, red),
                Stamp(Symbol.ATEM, 0.48f, 0.37f, 0.04f, Annotations.COLORS[1]),
                Stamp(Symbol.FERMATE, 0.8f, 0.47f, 0.045f, red),
                Stamp(Symbol.BRILLE, 0.12f, 0.58f, 0.05f, Annotations.COLORS[1]),
                Stamp(Symbol.CRESC, 0.42f, 0.66f, 0.05f, red),
                Note("Wiederholung nur 1×", 0.55f, 0.56f, 0.026f, Annotations.COLORS[1]),
            ),
        )
        return AppViewModel(app)
    }

    /** Notenseite zum Ansehen: Systeme mit Notenköpfen und Hälsen, Graustufen wie vom Server. */
    private fun fakeScore(seed: Int, konzert: Boolean): ByteArray {
        val w = if (konzert) 827 else 840
        val hgt = if (konzert) 1170 else 632
        val bmp = Bitmap.createBitmap(w, hgt, Bitmap.Config.ARGB_8888)
        val c = Canvas(bmp)
        c.drawColor(android.graphics.Color.WHITE)
        val ink = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(25, 25, 25); strokeWidth = 1.4f }
        val r = Random(seed)
        val gap = if (konzert) 9f else 8f
        val systems = if (konzert) 10 else 6
        val top = if (konzert) 110f else 70f
        val step = (hgt - top - 40f) / systems
        ink.textSize = 22f
        c.drawText(if (konzert) "Horn 1 in F" else "Horn 1", 40f, 44f, ink)
        for (s in 0 until systems) {
            val y0 = top + s * step
            for (l in 0 until 5) c.drawLine(40f, y0 + l * gap, w - 40f, y0 + l * gap, ink)
            c.drawLine(40f, y0, 40f, y0 + 4 * gap, ink)
            var x = 80f
            while (x < w - 60f) {
                if (r.nextInt(9) == 0) {
                    c.drawLine(x, y0, x, y0 + 4 * gap, ink); x += 14f; continue
                }
                val ny = y0 + (r.nextInt(9) - 1) * gap / 2
                c.save(); c.rotate(-20f, x, ny)
                c.drawOval(RectF(x - 5.5f, ny - 4f, x + 5.5f, ny + 4f), ink)
                c.restore()
                c.drawLine(x + 5f, ny, x + 5f, ny - 3.3f * gap, ink)
                x += 22f + r.nextInt(3) * 10f
            }
            c.drawLine(w - 40f, y0, w - 40f, y0 + 4 * gap, ink)
        }
        val bytes = ByteArrayOutputStream()
        bmp.compress(Bitmap.CompressFormat.PNG, 100, bytes)
        return bytes.toByteArray()
    }

    private fun shot(name: String) {
        rule.waitForIdle()
        Thread.sleep(300)
        rule.waitForIdle()
        // captureToImage braucht PixelCopy (fehlt in Robolectric): die Ansicht selbst in ein Bild zeichnen
        rule.runOnUiThread {
            val view = rule.activity.window.decorView.rootView
            val bmp = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
            view.draw(Canvas(bmp))
            File(out, "$name.png").outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
        }
    }

    private fun start(): AppViewModel {
        val vm = seed()
        rule.setContent { TuttiTheme { TuttiApp(vm) } }
        return vm
    }

    @Test
    fun library() {
        val vm = start()
        shot("01-marschbuecher")
        rule.runOnUiThread { vm.tab = io.github.kastl0525.tutti.core.BookKind.KONZERT }
        shot("02-konzertmappen")
    }

    @Test
    fun book() {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.BookView(1)) }
        shot("03-marschbuch")
        rule.runOnUiThread { vm.back(); vm.open(Screen.BookView(2)) }
        shot("04-konzertmappe")
    }

    @Test
    fun score() {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.Score(2, 100)) }
        shot("05-noten-quer")
        rule.onNodeWithText("Markieren").performClick()
        shot("06-markieren")
        rule.onNodeWithText("Zeichen").performClick()
        shot("07-zeichen")
    }

    /** Große Tablets: Die Werkzeugleiste bleibt schmal und mittig, trotzdem sind alle Zeichen ohne Schieben zu sehen. */
    @Test
    @Config(qualifiers = "w1600dp-h1000dp-land-mdpi")
    fun toolbarStaysNarrow() {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.Score(2, 100)) }
        rule.waitForIdle()
        rule.onNodeWithText("Markieren").performClick()
        rule.onNodeWithText("Zeichen").performClick()
        shot("15-leiste-gross")
        val left = rule.onNodeWithText("Stift").getUnclippedBoundsInRoot().left
        val right = rule.onNodeWithText("Fertig").getUnclippedBoundsInRoot().right
        assertTrue("$left bis $right", right - left <= 1040.dp)
        assertEquals(800f, (left + right).value / 2, 12f)
        val last = rule.onNodeWithContentDescription("Decrescendo")
        assertEquals(52f, last.getBoundsInRoot().width.value, 0.5f)
    }

    private fun marking(book: Int, piece: Int) {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.Score(book, piece)) }
        rule.waitForIdle()
        rule.onNodeWithText("Markieren").performClick()
        rule.waitForIdle()
    }

    /** Beim Markieren liegt die ganze Seite über der Leiste, auch die letzte Notenzeile. */
    @Test
    fun toolbarNeverCoversNotes() {
        marking(2, 102)
        val page = rule.onNodeWithContentDescription("Böhmischer Traum, Seite 1").getUnclippedBoundsInRoot()
        val tools = rule.onNodeWithText("Stift").getUnclippedBoundsInRoot()
        assertTrue("Seite bis ${page.bottom}, Leiste ab ${tools.top}", page.bottom <= tools.top)
    }

    private fun finishIsReachable(name: String) {
        marking(2, 102)
        shot(name)
        val done = rule.onNodeWithText("Fertig")
        assertTrue(done.getUnclippedBoundsInRoot().width > 40.dp)
        done.assertIsDisplayed().performClick()
        rule.onNodeWithText("Markieren").assertExists()
    }

    @Test
    @Config(qualifiers = "w600dp-h960dp-port-mdpi")
    fun finishIsReachableOnSmallTablets() = finishIsReachable("16-klein-hochkant")

    /** 8-Zoll-Tablet hochkant: Alle Werkzeuge sind zu sehen, ohne zu schieben. */
    @Test
    @Config(qualifiers = "w600dp-h960dp-port-mdpi")
    fun allToolsFitOnSmallTablets() {
        marking(2, 102)
        val undo = rule.onNodeWithContentDescription("Rückgängig").getUnclippedBoundsInRoot()
        val text = rule.onNodeWithText("Text").getUnclippedBoundsInRoot()
        assertTrue("Text bis ${text.right}, Rückgängig ab ${undo.left}", text.right <= undo.left)
    }

    @Test
    @Config(qualifiers = "w800dp-h1280dp-port-mdpi", fontScale = 1.5f)
    fun finishIsReachableWithLargeFont() = finishIsReachable("17-grosse-schrift")

    /** Das Stück beginnt quer auf der rechten Seite: die Kopfzeile nennt es, nicht das vorige. */
    @Test
    fun titleOfPieceOnTheRight() {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.Score(2, 101)) }
        rule.waitForIdle()
        rule.onNodeWithText("Feuerwerksmusik").assertExists()
        rule.onNodeWithText("Seite 1 von 2").assertExists()
    }

    /** Zurück während des Synchronisierens führt nicht in Noten, die sich gerade ändern. */
    @Test
    fun backWaitsForTheSync() {
        val vm = start()
        rule.runOnUiThread {
            vm.startSync()
            vm.back()
            assertEquals(Screen.SyncView, vm.screen)
        }
    }

    @Test
    fun march() {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.Score(1, 12)) }
        shot("08-marsch-markiert")
    }

    @Test
    fun settingsAndParts() {
        val vm = start()
        rule.runOnUiThread { vm.open(Screen.Settings) }
        shot("09-einstellungen")
        rule.runOnUiThread { vm.back(); vm.open(Screen.PickInstrument) }
        shot("10-stimme")
        rule.runOnUiThread { vm.back(); vm.open(Screen.Licenses) }
        shot("14-lizenzen")
    }

    @Test
    @Config(qualifiers = "w1280dp-h800dp-land-night-mdpi")
    fun dark() {
        start()
        shot("11-dunkel")
    }

    @Test
    @Config(qualifiers = "w800dp-h1280dp-port-mdpi")
    fun portrait() {
        val vm = start()
        shot("12-hochkant")
        rule.runOnUiThread { vm.open(Screen.Score(2, 100)) }
        shot("13-noten-hochkant")
    }
}
