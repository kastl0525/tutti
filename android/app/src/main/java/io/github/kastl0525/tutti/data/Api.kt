package io.github.kastl0525.tutti.data

import io.github.kastl0525.tutti.core.MarkSync
import io.github.kastl0525.tutti.core.Protocol
import io.github.kastl0525.tutti.core.ServerAddress
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Fehler vom Server ({"error": {"code", "message"}}) oder Netz (status 0). */
class ApiException(val status: Int, val code: String, message: String) : Exception(message)

data class Me(val musician: String, val instruments: List<String>, val labels: Map<String, String>)

/** Geräte-API des Tutti-Servers (docs/api.md, /api/device/…). */
class Api(private val server: ServerAddress, private val token: String?) {
    private fun open(path: String, method: String = "GET", timeoutMs: Int = 8000): HttpURLConnection {
        val c = URL("http", server.host, server.port, path).openConnection() as HttpURLConnection
        c.requestMethod = method
        c.connectTimeout = timeoutMs
        c.readTimeout = 20000
        c.useCaches = false
        token?.let { c.setRequestProperty("Authorization", "Bearer $it") }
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
        call(c, body) { JSONObject(it.inputStream.use { s -> s.readBytes().decodeToString() }) }

    fun register(serial: String, model: String): String {
        val body = JSONObject().put("serial", serial).put("model", model).put("platform", "android").toString()
        return json(open("/api/device/register", "POST"), body).getString("token")
    }

    fun me(timeoutMs: Int = 8000): Me {
        val o = json(open("/api/device/me", timeoutMs = timeoutMs))
        val arr = o.getJSONArray("instruments")
        val ids = (0 until arr.length()).map { arr.getString(it) }.filter(Protocol::instrumentIdValid)
        val labels = o.optJSONObject("labels")
        return Me(
            musician = o.optString("musician", "").takeUnless { o.isNull("musician") } ?: "",
            instruments = ids,
            labels = ids.associateWith { labels?.optString(it)?.takeIf(String::isNotEmpty) ?: it },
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

    /** Markierungen des Musikers, geändert nach [since] (JSON, siehe MarkSync.parse). */
    fun annotations(since: Long): String =
        call(open("/api/device/annotations?since=${since.coerceAtLeast(0)}")) { it.inputStream.use { s -> s.readBytes().decodeToString() } }

    /** Markierungen einer Seite sichern ([marksJson] null = löschen) → neue rev. */
    fun putAnnotations(pageId: Int, marksJson: String?): Long {
        require(pageId > 0)
        return json(open("/api/device/annotations/$pageId", "PUT"), MarkSync.body(marksJson)).getLong("rev")
    }
}
