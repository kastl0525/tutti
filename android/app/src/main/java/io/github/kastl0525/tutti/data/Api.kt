package io.github.kastl0525.tutti.data

import io.github.kastl0525.tutti.BuildConfig
import io.github.kastl0525.tutti.core.Protocol
import io.github.kastl0525.tutti.core.ServerAddress
import org.json.JSONException
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Fehler vom Server ({"error": {"code", "message"}}) oder Netz (status 0). */
class ApiException(val status: Int, val code: String, message: String) : Exception(message) {
    /** Fehler eines Tutti-Servers; sonst Netz oder ein anderes Gerät unter dieser Adresse (Router, Fernseher). */
    val fromTutti: Boolean get() = status != 0 && !code.startsWith("http_")
}

/** [updateVersion]/[updateUrl]: App-Version, die der Server anbietet (URL nur, wenn er die APK mitbringt). */
data class Me(
    val musician: String,
    val instruments: List<String>,
    val labels: Map<String, String>,
    val updateVersion: String? = null,
    val updateUrl: String? = null,
)

const val STORAGE_FULL = "Speicher auf dem Tablet voll oder nicht beschreibbar"

/** Fehler beim Schreiben auf dem Tablet nicht mit einem Netzfehler verwechseln. */
private inline fun <T> storing(write: () -> T): T = try {
    write()
} catch (e: IOException) {
    throw ApiException(0, "storage", STORAGE_FULL)
}

/** Einziger Pfad, von dem die App ein Update lädt. */
const val UPDATE_PATH = "/api/device/app/android"

/** Geräte-API des Tutti-Servers (docs/api.md, /api/device/…). */
class Api(private val server: ServerAddress, private val token: String?) {
    private fun open(path: String, method: String = "GET", timeoutMs: Int = 8000): HttpURLConnection {
        val c = URL("http", server.host, server.port, path).openConnection() as HttpURLConnection
        c.requestMethod = method
        c.connectTimeout = timeoutMs
        c.readTimeout = 20000
        c.useCaches = false
        token?.let { c.setRequestProperty("Authorization", "Bearer $it") }
        // Server zeigt im Web, welche App-Version jedes Gerät hat
        c.setRequestProperty("X-Tutti-Version", BuildConfig.VERSION_NAME)
        return c
    }

    private fun <T> call(c: HttpURLConnection, body: String? = null, read: (HttpURLConnection) -> T): T {
        try {
            if (body != null) {
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json")
                c.outputStream.use { it.write(body.toByteArray()) }
            }
            val status = c.responseCode
            if (status !in 200..299) {
                val text = c.errorStream?.use { it.readBytes().decodeToString() } ?: ""
                val err = try {
                    JSONObject(text).getJSONObject("error")
                } catch (e: Exception) {
                    null
                }
                throw ApiException(status, err?.optString("code") ?: "http_$status", err?.optString("message") ?: "Fehler vom Server ($status)")
            }
            return read(c)
        } catch (e: IOException) {
            throw ApiException(0, "unreachable", "Server nicht erreichbar")
        } finally {
            c.disconnect()
        }
    }

    private fun json(c: HttpURLConnection, body: String? = null): JSONObject =
        call(c, body) {
            val text = it.inputStream.use { s -> s.readBytes().decodeToString() }
            try {
                JSONObject(text)
            } catch (e: JSONException) {
                throw ApiException(it.responseCode, "http_${it.responseCode}", "Antwort nicht von einem Tutti-Server")
            }
        }

    fun register(serial: String, model: String): String {
        val body = JSONObject().put("serial", serial).put("model", model).put("platform", "android").toString()
        return json(open("/api/device/register", "POST"), body).getString("token")
    }

    fun me(timeoutMs: Int = 8000): Me {
        val o = json(open("/api/device/me", timeoutMs = timeoutMs))
        val arr = o.getJSONArray("instruments")
        val ids = (0 until arr.length()).map { arr.getString(it) }.filter(Protocol::instrumentIdValid)
        val labels = o.optJSONObject("labels")
        val update = o.optJSONObject("update")
        return Me(
            musician = o.optString("musician", "").takeUnless { o.isNull("musician") } ?: "",
            instruments = ids,
            labels = ids.associateWith { labels?.optString(it)?.takeIf(String::isNotEmpty) ?: it },
            updateVersion = update?.optString("version")?.takeIf(String::isNotEmpty),
            updateUrl = update?.takeUnless { it.isNull("url") }?.optString("url")?.takeIf { it == UPDATE_PATH },
        )
    }

    fun manifest(instrument: String): String {
        require(Protocol.instrumentIdValid(instrument))
        return call(open("/api/device/manifest/$instrument")) { it.inputStream.use { s -> s.readBytes().decodeToString() } }
    }

    fun page(pageId: Int): ByteArray {
        require(pageId > 0)
        return call(open("/api/device/pages/$pageId")) { it.inputStream.use { s -> s.readBytes() } }
    }

    /** Update-APK in [target] laden (erst .part, dann umbenennen); [progress] in Bytes. */
    fun downloadUpdate(target: java.io.File, progress: (Long, Long) -> Unit) {
        val c = open(UPDATE_PATH, timeoutMs = 10000)
        c.readTimeout = 60000
        call(c) { conn ->
            val total = conn.contentLengthLong
            val part = java.io.File(target.parentFile, target.name + ".part")
            target.parentFile?.mkdirs()
            conn.inputStream.use { input ->
                storing { part.outputStream() }.use { out ->
                    val buf = ByteArray(64 * 1024)
                    var done = 0L
                    while (true) {
                        val n = input.read(buf)
                        if (n < 0) break
                        storing { out.write(buf, 0, n) }
                        done += n
                        progress(done, total)
                    }
                }
            }
            if (!part.renameTo(target)) {
                target.delete()
                storing { if (!part.renameTo(target)) throw IOException("$target") }
            }
        }
    }
}
