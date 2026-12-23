package io.github.kastl0525.tutti.data

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import io.github.kastl0525.tutti.core.ServerAddress
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.net.InetAddress
import java.net.ServerSocket
import java.util.concurrent.CopyOnWriteArrayList
import kotlin.concurrent.thread

/** Synchronisieren gegen einen kleinen HTTP-Server auf diesem Rechner. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], application = android.app.Application::class)
class SyncTest {
    private val context: Context get() = ApplicationProvider.getApplicationContext()
    private val store by lazy { Store(context) }
    private val requests = CopyOnWriteArrayList<String>()

    /** Antwort je "METHODE Pfad": Status und JSON. */
    private var answers: Map<String, Pair<Int, String>> = emptyMap()
    private lateinit var socket: ServerSocket

    @Before
    fun start() {
        socket = ServerSocket(0, 50, InetAddress.getByName("127.0.0.1"))
        thread(isDaemon = true) {
            while (!socket.isClosed) {
                val s = runCatching { socket.accept() }.getOrNull() ?: break
                s.use {
                    val input = it.getInputStream().bufferedReader()
                    val request = input.readLine()?.substringBeforeLast(' ') ?: return@use
                    var length = 0
                    while (true) {
                        val line = input.readLine() ?: break
                        if (line.isEmpty()) break
                        if (line.startsWith("Content-Length:", ignoreCase = true)) length = line.substringAfter(':').trim().toInt()
                    }
                    repeat(length) { input.read() }
                    requests += request
                    val (status, body) = answers[request] ?: (404 to "{}")
                    val bytes = body.toByteArray()
                    it.getOutputStream().apply {
                        write("HTTP/1.1 $status X\r\nContent-Length: ${bytes.size}\r\nConnection: close\r\n\r\n".toByteArray())
                        write(bytes)
                        flush()
                    }
                }
            }
        }
        store.server = ServerAddress("127.0.0.1", socket.localPort)
        store.token = "alt"
        store.instrument = "Horn_1"
        store.assigned = mapOf("Horn_1" to "Horn 1")
        store.pageFile("Horn_1", 1).writeText("noten")
    }

    @After
    fun stop() = socket.close()

    private fun sync() = Sync(store, { Discovery(context).search(it) })

    private fun me(instruments: String) = 200 to """{"musician": null, "instruments": $instruments, "labels": {}}"""

    @Test
    fun withoutInstrumentsNotesStay() {
        answers = mapOf("GET /api/device/me" to me("[]"))
        val r = sync().run({ _, _ -> }, { _, _ -> })
        assertTrue("$r", r is SyncResult.Waiting)
        assertTrue(store.pageFile("Horn_1", 1).exists())
        assertEquals("Horn 1", store.label("Horn_1"))
    }

    @Test
    fun backgroundSyncNeverRegistersAgain() {
        answers = mapOf(
            "GET /api/device/me" to (401 to """{"error": {"code": "device_unknown", "message": "x"}}"""),
            "POST /api/device/register" to (200 to """{"device_id": 1, "token": "neu"}"""),
        )
        val r = sync().run({ _, _ -> }, { _, _ -> }, background = true)
        assertTrue("$r", r is SyncResult.Waiting)
        assertEquals("alt", store.token)
        assertTrue(requests.none { it.startsWith("POST") })
        assertTrue(store.pageFile("Horn_1", 1).exists())
    }

    @Test
    fun manualSyncRegistersAgain() {
        answers = mapOf(
            "GET /api/device/me" to (401 to """{"error": {"code": "device_unknown", "message": "x"}}"""),
            "POST /api/device/register" to (200 to """{"device_id": 1, "token": "neu"}"""),
        )
        sync().run({ _, _ -> }, { _, _ -> })
        assertEquals("neu", store.token)
        assertTrue(store.pageFile("Horn_1", 1).exists())
    }

    @Test
    fun removedInstrumentIsDeleted() {
        answers = mapOf(
            "GET /api/device/me" to me("""["Posaune_2"]"""),
            "GET /api/device/manifest/Posaune_2" to (200 to """{"books": []}"""),
        )
        val r = sync().run({ _, _ -> }, { _, _ -> })
        assertTrue("$r", r is SyncResult.Done)
        assertTrue(!store.pageFile("Horn_1", 1).exists())
    }

    /** Zu Hause nicht erreichbar, im WLAN antwortet eine andere Kapelle. */
    @Test
    fun foreignServerNeverReplacesRegistration() {
        val home = ServerAddress("127.0.0.1", 1)
        val foreign = store.server!!
        answers = mapOf(
            "GET /api/device/me" to (401 to """{"error": {"code": "device_unknown", "message": "x"}}"""),
            "POST /api/device/register" to (200 to """{"device_id": 1, "token": "fremd"}"""),
        )
        store.server = home
        val r = Sync(store) { listOf(Discovery.Found(foreign, "Andere Kapelle")) }.run({ _, _ -> }, { _, _ -> })
        assertTrue("$r", r is SyncResult.Failed)
        assertEquals("alt", store.token)
        assertEquals(home, store.server)
        assertTrue(requests.none { it.startsWith("POST") })
    }

    /** Neue Adresse des eigenen Servers (Router getauscht): Die Anmeldung gilt weiter. */
    @Test
    fun ownServerAtNewAddressIsFound() {
        val now = store.server!!
        answers = mapOf("GET /api/device/me" to me("[]"))
        store.server = ServerAddress("127.0.0.1", 1)
        val r = Sync(store) { listOf(Discovery.Found(now, "Zu Hause")) }.run({ _, _ -> }, { _, _ -> })
        assertTrue("$r", r is SyncResult.Waiting)
        assertEquals(now, store.server)
        assertEquals("alt", store.token)
    }

    /** Unter der alten Adresse antwortet jetzt ein anderes Gerät: weitersuchen statt abbrechen. */
    @Test
    fun otherDeviceAtOldAddressIsSkipped() {
        for (body in listOf(403 to "<html>Forbidden</html>", 401 to "", 200 to "<html>Router</html>")) {
            val other = ServerSocket(0, 50, InetAddress.getByName("127.0.0.1"))
            thread(isDaemon = true) {
                while (!other.isClosed) {
                    val s = runCatching { other.accept() }.getOrNull() ?: break
                    s.use {
                        val input = it.getInputStream().bufferedReader()
                        while (true) if (input.readLine().isNullOrEmpty()) break
                        it.getOutputStream().write("HTTP/1.1 ${body.first} X\r\nContent-Length: ${body.second.length}\r\nConnection: close\r\n\r\n${body.second}".toByteArray())
                    }
                }
            }
            val own = ServerAddress("127.0.0.1", socket.localPort)
            store.server = ServerAddress("127.0.0.1", other.localPort)
            answers = mapOf("GET /api/device/me" to me("[]"))
            val r = Sync(store) { listOf(Discovery.Found(own, "Zu Hause")) }.run({ _, _ -> }, { _, _ -> })
            assertTrue("$body: $r", r is SyncResult.Waiting)
            assertEquals(own, store.server)
            other.close()
        }
    }

    /** Noten sind aufgeschlagen: Manifest und Seiten bleiben, bis sie geschlossen sind. */
    @Test
    fun openNotesHoldNewState() {
        val old = """{"books": [{"id": 1, "name": "B", "marches": []}]}"""
        store.saveManifest("Horn_1", old)
        answers = mapOf(
            "GET /api/device/me" to me("""["Horn_1"]"""),
            "GET /api/device/manifest/Horn_1" to (200 to """{"books": []}"""),
        )
        val held = sync().run({ _, _ -> }, { _, _ -> }, background = true, hold = { true })
        assertTrue("$held", held is SyncResult.Held)
        assertEquals(1, store.loadManifest("Horn_1")!!.books.size)
        assertEquals(0L, store.lastSync) // „Stand“ gilt erst, wenn übernommen ist
        assertTrue(store.pageFile("Horn_1", 1).exists())
        val done = sync().run({ _, _ -> }, { _, _ -> }, background = true, hold = { false })
        assertTrue("$done", done is SyncResult.Done)
        assertTrue(store.lastSync > 0)
        assertTrue(!store.pageFile("Horn_1", 1).exists())
    }

    /** Stimme entzogen, während ihre Noten aufgeschlagen sind: gelöscht wird erst nach dem Schließen. */
    @Test
    fun openNotesOfRemovedInstrumentStay() {
        answers = mapOf(
            "GET /api/device/me" to me("""["Posaune_2"]"""),
            "GET /api/device/manifest/Posaune_2" to (200 to """{"books": []}"""),
        )
        val held = sync().run({ _, _ -> }, { _, _ -> }, background = true, hold = { true })
        assertTrue("$held", held is SyncResult.Held)
        assertTrue(store.pageFile("Horn_1", 1).exists())
        assertEquals("Horn_1", store.instrument)
        assertEquals("Horn 1", store.label("Horn_1"))
        sync().run({ _, _ -> }, { _, _ -> }, background = true, hold = { false })
        assertTrue(!store.pageFile("Horn_1", 1).exists())
        assertEquals("Posaune_2", store.instrument)
    }

    /** Update lässt sich nicht schreiben: Der Grund ist der Speicher, nicht der Server. */
    @Test
    fun updateNamesFullStorage() {
        answers = mapOf("GET $UPDATE_PATH" to (200 to "apk"))
        val blocked = java.io.File(context.cacheDir, "belegt").apply { writeText("x") } // Datei statt Ordner
        val e = runCatching { Api(store.server!!, "alt").downloadUpdate(java.io.File(blocked, "tutti.apk")) { _, _ -> } }.exceptionOrNull()
        assertEquals("storage", (e as ApiException).code)
    }

    /** Eine Seite lässt sich nicht speichern: klare Meldung, der alte Stand bleibt. */
    @Test
    fun syncNamesFullStorage() {
        val hash = "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881" // SHA-256 von "x"
        answers = mapOf(
            "GET /api/device/me" to me("""["Horn_1"]"""),
            "GET /api/device/manifest/Horn_1" to
                (200 to """{"books": [{"id": 1, "name": "B", "marches": [{"id": 1, "name": "M", "pages": [{"id": 7, "hash": "$hash"}]}]}]}"""),
            "GET /api/device/pages/7" to (200 to "x"),
        )
        java.io.File(store.pagesDir("Horn_1"), "7.png.part/belegt").mkdirs() // Ordner an der Stelle der Datei
        val r = sync().run({ _, _ -> }, { _, _ -> })
        assertTrue("$r", r is SyncResult.Failed && r.message.startsWith("Speicher"))
        assertTrue(store.pageFile("Horn_1", 1).exists())
    }
}
