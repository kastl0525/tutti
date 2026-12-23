package io.github.kastl0525.tutti.ui

import android.app.Application
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.ComposeTimeoutException
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import io.github.kastl0525.tutti.BuildConfig
import io.github.kastl0525.tutti.MainActivity
import io.github.kastl0525.tutti.data.Store
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.ByteArrayOutputStream
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * Die ganze App gegen den echten Tutti-Server: suchen, anmelden, laden, markieren, ersetzen, entziehen,
 * Server weg, Update. Startet nur über `python tools/e2e_tablet.py gradle …` (siehe dort).
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w1280dp-h800dp-land-mdpi")
class RealServerTest {
    @get:Rule
    val rule = createEmptyComposeRule()

    private val app: Application get() = ApplicationProvider.getApplicationContext()
    private val store by lazy { Store(app) }
    private val work = File(System.getProperty("tutti.e2e")!!)
    private val web = Web()
    private var activity: ActivityScenario<MainActivity>? = null

    /** Was der Kapellmeister im Browser tut, über dieselbe API. */
    private class Web {
        private var cookie = ""

        fun call(method: String, path: String, body: ByteArray? = null, type: String = "application/json"): String {
            val c = URL("http://127.0.0.1:5000$path").openConnection() as HttpURLConnection
            // HttpURLConnection kennt kein PATCH
            if (method == "PATCH") {
                HttpURLConnection::class.java.getDeclaredField("method").apply { isAccessible = true }.set(c, method)
            } else {
                c.requestMethod = method
            }
            if (cookie.isNotEmpty()) c.setRequestProperty("Cookie", cookie)
            if (body != null) {
                c.doOutput = true
                c.setRequestProperty("Content-Type", type)
                c.outputStream.use { it.write(body) }
            }
            check(c.responseCode in 200..299) { "$method $path: ${c.responseCode} ${c.errorStream?.readBytes()?.decodeToString()}" }
            c.getHeaderField("Set-Cookie")?.let { cookie = it.substringBefore(';') }
            return c.inputStream.use { it.readBytes().decodeToString() }
        }

        fun send(method: String, path: String, vararg fields: Pair<String, Any?>) =
            call(method, path, JSONObject(fields.toMap()).toString().toByteArray())

        fun login() = send("POST", "/api/auth/login", "username" to "kapellmeister", "password" to "geheim123")

        fun create(path: String, vararg fields: Pair<String, Any?>) = JSONObject(send("POST", path, *fields)).get("id")

        fun list(path: String): List<JSONObject> = JSONArray(call("GET", path)).let { a -> (0 until a.length()).map(a::getJSONObject) }

        /** Noten hochladen und im Bildeditor speichern; mit [number] die vorhandene Seite ersetzen. */
        fun upload(march: Any, instrument: String, text: String, number: Int? = null): JSONObject {
            val edge = "grenze"
            val body = "--$edge\r\nContent-Disposition: form-data; name=\"file\"; filename=\"n.png\"\r\n\r\n".toByteArray() +
                sheet(text) + "\r\n--$edge--\r\n".toByteArray()
            val sid = JSONObject(call("POST", "/api/editor/sessions", body, "multipart/form-data; boundary=$edge")).getString("session_id")
            val fields = listOfNotNull("march_id" to march, "instrument" to instrument, number?.let { "number" to it })
            return JSONObject(send("POST", "/api/editor/sessions/$sid/pages/0/save", *fields.toTypedArray()))
        }

        private fun sheet(text: String): ByteArray {
            val bmp = Bitmap.createBitmap(827, 1170, Bitmap.Config.ARGB_8888)
            Canvas(bmp).apply {
                drawColor(Color.WHITE)
                drawText(text, 60f, 200f, Paint().apply { textSize = 60f })
            }
            return ByteArrayOutputStream().also { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
        }
    }

    private fun server(state: String) {
        File(work, "server").writeText(state)
        val end = System.currentTimeMillis() + 15_000
        while (File(work, "zustand").readText() != state) {
            check(System.currentTimeMillis() < end) { "Server geht nicht $state" }
            Thread.sleep(50)
        }
    }

    private fun openApp() {
        activity = ActivityScenario.launch(MainActivity::class.java)
    }

    private fun closeApp() {
        activity?.close()
        activity = null
    }

    /** Neu gestartet, zuletzt vor mehr als 15 Minuten synchronisiert. */
    private fun reopenLater() {
        closeApp()
        store.lastSync = System.currentTimeMillis() - 20 * 60_000L
        openApp()
    }

    /** Alle Texte auf dem Bildschirm, für Fehlermeldungen. */
    private fun screen() = rule.onAllNodes(SemanticsMatcher("Text") { true }).fetchSemanticsNodes().flatMap { n ->
        n.config.getOrElse(SemanticsProperties.Text) { emptyList() }.map { it.text } +
            n.config.getOrElse(SemanticsProperties.ContentDescription) { emptyList() }.map { "[$it]" }
    }

    private fun until(what: String, ok: () -> Boolean) = try {
        rule.waitUntil(20_000, ok)
    } catch (e: ComposeTimeoutException) {
        throw AssertionError("Nicht eingetreten: $what. Bildschirm: ${screen()}", e)
    }

    private fun see(text: String) = until(text) { rule.onAllNodesWithText(text, substring = true).fetchSemanticsNodes().isNotEmpty() }

    private fun seeImage(name: String) = until("Bild $name") {
        rule.onAllNodes(hasContentDescription(name)).fetchSemanticsNodes().isNotEmpty()
    }

    private fun tap(text: String) {
        see(text)
        rule.onAllNodesWithText(text, substring = true).onFirst().performClick()
        rule.waitForIdle()
    }

    /** Ein Test statt fünf: Compose behält unter Robolectric die Ansicht des vorigen Tests. */
    @Test
    fun allAgainstRealServer() {
        scenario("Erster Sync, ersetzte Seite", ::firstSyncAndReplacedPage)
        scenario("Mehrere Stimmen, eine entzogen", ::severalPartsAndOneTakenAway)
        scenario("Eigene Stimme und Besetzung", ::customPartAndLineup)
        scenario("Server weg, Tablet gelöscht", ::serverGoneAndTabletDeleted)
        scenario("Update vom Server", ::updateFromServer)
    }

    /** Beginnt mit leerem Tablet und leerem Server. */
    private fun scenario(name: String, run: () -> Unit) {
        app.getSharedPreferences("tutti", Context.MODE_PRIVATE).edit().clear().commit()
        File(app.filesDir, "tutti").deleteRecursively()
        server("an")
        web.login()
        for (kind in listOf("devices", "musicians", "books")) web.list("/api/$kind").forEach { web.call("DELETE", "/api/$kind/${it.get("id")}") }
        try {
            run()
        } catch (e: Throwable) {
            throw AssertionError("$name: ${e.message}", e)
        } finally {
            closeApp()
        }
    }

    private class Setup(val musician: Any, val march: Any, val piece: Any, val page: JSONObject)

    /** Tablet meldet sich an, der Kapellmeister ordnet es zu, die Noten von Horn 1 sind geladen. */
    private fun ready(vararg parts: String = arrayOf("Horn_1")): Setup {
        val marches = web.create("/api/books", "name" to "Gruß aus Seeham")
        val march = web.create("/api/books/$marches/marches", "name" to "Kaiser's / Marsch")
        val concert = web.create("/api/books", "name" to "Frühjahrskonzert", "kind" to "konzert")
        val piece = web.create("/api/books/$concert/marches", "name" to "Böhmischer Traum")
        web.upload(march, "Horn_1", "Marsch Horn 1")
        val page = web.upload(piece, "Horn_1", "Traum 1")
        web.upload(piece, "Horn_1", "Traum 2")
        web.upload(piece, "Posaune_2", "Traum Posaune")

        openApp()
        see("Wartet auf Stimmen")
        see("Seriennummer: ${store.serial}")
        val device = web.list("/api/devices").single()
        assertEquals("android", device.getString("platform"))
        assertEquals(BuildConfig.VERSION_NAME, device.getString("app_version"))
        assertEquals(store.serial, device.getString("serial"))
        val musician = web.create("/api/musicians", "name" to "Anna")
        web.send("PATCH", "/api/devices/${device.get("id")}", "musician_id" to musician)
        web.send("PUT", "/api/musicians/$musician/instruments", "instruments" to JSONArray(parts.toList()))
        tap("Erneut synchronisieren")
        return Setup(musician, march, piece, page)
    }

    private fun openPiece() {
        // Reiter gibt es nur mit beiden Arten von Sammlungen
        if (store.loadManifest(store.instrument!!)!!.books.size > 1) tap("Konzertmappen")
        tap("Frühjahrskonzert")
        tap("Böhmischer Traum")
        seeImage("Böhmischer Traum, Seite 1")
    }

    private fun mark() {
        tap("Markieren")
        tap("Zeichen")
        rule.onNodeWithContentDescription("Böhmischer Traum, Seite 1").performClick()
        tap("Fertig")
    }

    private fun firstSyncAndReplacedPage() {
        val s = ready()
        see("3 Seiten geladen")
        tap("Fertig")
        see("Gruß aus Seeham")
        rule.onNodeWithText("Anna", substring = true).assertExists()
        openPiece()
        rule.onNodeWithText("Seite 1 von 2").assertExists()
        mark()
        val id = s.page.getInt("page_id")
        until("Markierung gespeichert") { store.loadMarks(id).size == 1 }

        // Seite im Web ersetzt: neue Noten, die Markierung bleibt und wird gemeldet
        val before = store.pageFile("Horn_1", id).readBytes()
        val replaced = web.upload(s.piece, "Horn_1", "Traum 1, neu", number = 1)
        assertEquals(id, replaced.getInt("page_id"))
        reopenLater()
        until("neue Noten geladen") { !store.pageFile("Horn_1", id).readBytes().contentEquals(before) }
        tap("Konzertmappen")
        see("1 neu")
        openPiece()
        see("Markierungen prüfen")
        assertEquals(1, store.loadMarks(id).size)
        tap("Erledigt")
        assertEquals(emptySet<Int>(), store.marksToCheck)
    }

    private fun severalPartsAndOneTakenAway() {
        val s = ready("Horn_1", "Posaune_2")
        see("Stimme wählen")
        tap("Horn 1")
        see("3 Seiten geladen")
        tap("Fertig")
        openPiece()

        // Horn 1 entzogen, solange die Noten offen sind: sie bleiben bis zum Schließen
        web.send("PUT", "/api/musicians/${s.musician}/instruments", "instruments" to JSONArray(listOf("Posaune_2")))
        store.lastSync = 1
        activity!!.moveToState(Lifecycle.State.CREATED).moveToState(Lifecycle.State.RESUMED)
        rule.waitForIdle()
        assertTrue(store.pageFile("Horn_1", s.page.getInt("page_id")).exists())
        reopenLater()
        until("Posaune geladen") { store.instrument == "Posaune_2" && store.loadManifest("Posaune_2") != null }
        assertEquals(emptySet<Int>(), store.localPageIds("Horn_1"))
        openPiece()

        // Alle Stimmen entzogen: die Noten bleiben lesbar
        web.send("PUT", "/api/musicians/${s.musician}/instruments", "instruments" to JSONArray())
        reopenLater()
        openPiece()
    }

    private fun customPartAndLineup() {
        val part = web.create("/api/instruments", "name" to "Akkordeon", "group" to "sonstige")
        val lineup = web.create("/api/lineups", "name" to "Kirche", "instruments" to JSONArray(listOf("Horn_1", part)))
        val s = ready("Horn_1", "$part")
        see("Stimme wählen")
        web.upload(s.march, "$part", "Marsch Akkordeon")
        val concert = web.list("/api/books").single { it.getString("kind") == "konzert" }
        web.send("PATCH", "/api/books/${concert.get("id")}", "lineup_id" to lineup)
        tap("Akkordeon")
        see("1 Seite geladen")
        tap("Fertig")
        see("Akkordeon")
        see("Gruß aus Seeham")
        // Noten außerhalb der Besetzung kommen nicht aufs Tablet
        web.send("PUT", "/api/lineups/$lineup", "instruments" to JSONArray(listOf(part)))
        reopenLater()
        tap("Akkordeon")
        tap("Horn 1")
        until("Horn geladen") { store.loadManifest("Horn_1") != null }
        assertEquals(listOf("Gruß aus Seeham"), store.loadManifest("Horn_1")!!.books.map { it.name })
    }

    private fun serverGoneAndTabletDeleted() {
        ready()
        see("3 Seiten geladen")
        tap("Fertig")

        server("aus")
        reopenLater()
        see("Server nicht erreichbar")
        openPiece()
        closeApp()
        server("an")
        store.lastSync = 1
        openApp()
        see("Stand ")
        rule.onNodeWithText("Server nicht erreichbar", substring = true).assertDoesNotExist()

        // Tablet im Web gelöscht: von selbst meldet es sich nie neu an, von Hand schon
        web.call("DELETE", "/api/devices/${web.list("/api/devices").single().get("id")}")
        reopenLater()
        openPiece()
        Thread.sleep(3000)
        assertEquals(0, web.list("/api/devices").size)
        reopenLater()
        rule.onNodeWithContentDescription("Einstellungen").performClick()
        rule.onNodeWithText("Jetzt synchronisieren").performScrollTo().performClick()
        see("Wartet auf Stimmen")
        assertEquals(store.serial, web.list("/api/devices").single().getString("serial"))
        closeApp()
        openApp()
        openPiece()
    }

    private fun updateFromServer() {
        ready()
        see("3 Seiten geladen")
        tap("Fertig")
        see("Neue App-Version 99.0.0 auf dem Server.")
        tap("Installieren")
        var intent: Intent? = null
        until("Installation geöffnet") { Shadows.shadowOf(app).nextStartedActivity?.takeIf { it.action == Intent.ACTION_VIEW }?.let { intent = it } != null }
        assertEquals("application/vnd.android.package-archive", intent!!.type)
        assertArrayEquals(File(work, "tutti.apk").readBytes(), File(app.cacheDir, "update/tutti.apk").readBytes())
    }
}
