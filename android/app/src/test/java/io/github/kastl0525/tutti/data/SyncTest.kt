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

    private fun sync() = Sync(store, Discovery(context))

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
}
