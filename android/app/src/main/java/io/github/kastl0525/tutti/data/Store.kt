package io.github.kastl0525.tutti.data

import android.content.Context
import android.os.Build
import io.github.kastl0525.tutti.core.Annotations
import io.github.kastl0525.tutti.core.Manifest
import io.github.kastl0525.tutti.core.Protocol
import io.github.kastl0525.tutti.core.ServerAddress
import io.github.kastl0525.tutti.core.Stroke
import org.json.JSONObject
import java.io.File
import java.util.UUID

/**
 * Alles, was die App speichert. Dateien liegen nur unter Seiten-IDs und Stimmen-IDs,
 * nie unter Buch-, Stück- oder Gerätenamen:
 *   files/tutti/<stimme>/manifest.json, files/tutti/<stimme>/pages/<seiten-id>.png,
 *   files/tutti/annotations/<seiten-id>.json
 */
class Store(context: Context) {
    private val prefs = context.getSharedPreferences("tutti", Context.MODE_PRIVATE)
    private val root = File(context.filesDir, "tutti")

    /** Kennung des Geräts für den Server (nicht geheim, aber stabil). */
    val serial: String
        get() = prefs.getString("serial", null) ?: ("tutti-" + UUID.randomUUID().toString().replace("-", "").take(16))
            .also { prefs.edit().putString("serial", it).apply() }

    val model: String = "${Build.MANUFACTURER} ${Build.MODEL}".trim().take(40)

    var token: String?
        get() = prefs.getString("token", null)
        set(v) = prefs.edit().putString("token", v).apply()

    var server: ServerAddress?
        get() = prefs.getString("server", null)?.let(ServerAddress::parse)
        set(v) = prefs.edit().putString("server", v?.let { "${it.host}:${it.port}" }).apply()

    var serverName: String
        get() = prefs.getString("server_name", "") ?: ""
        set(v) = prefs.edit().putString("server_name", v).apply()

    var musician: String
        get() = prefs.getString("musician", "") ?: ""
        set(v) = prefs.edit().putString("musician", v).apply()

    /** Gewählte Stimme; nur gültige IDs. */
    var instrument: String?
        get() = prefs.getString("instrument", null)?.takeIf(Protocol::instrumentIdValid)
        set(v) = prefs.edit().putString("instrument", v?.takeIf(Protocol::instrumentIdValid)).apply()

    /** Zugewiesene Stimmen mit Anzeigenamen (Stand des letzten Syncs). */
    var assigned: Map<String, String>
        get() = try {
            val o = JSONObject(prefs.getString("assigned", "{}") ?: "{}")
            o.keys().asSequence().filter(Protocol::instrumentIdValid).associateWith { o.getString(it) }
        } catch (e: Exception) {
            emptyMap()
        }
        set(v) = prefs.edit().putString("assigned", JSONObject(v.filterKeys(Protocol::instrumentIdValid)).toString()).apply()

    fun label(instrument: String?): String = instrument?.let { assigned[it] ?: it.replace('_', ' ') } ?: "Keine Stimme"

    private fun dir(instrument: String): File {
        require(Protocol.instrumentIdValid(instrument)) { "Ungültige Stimme" }
        return File(root, instrument)
    }

    fun pagesDir(instrument: String) = File(dir(instrument), "pages").apply { mkdirs() }

    fun pageFile(instrument: String, pageId: Int): File {
        require(pageId > 0)
        return File(pagesDir(instrument), "$pageId.png")
    }

    fun localPageIds(instrument: String): Set<Int> {
        val dir = pagesDir(instrument)
        dir.listFiles { f -> f.name.endsWith(".part") }?.forEach { it.delete() }
        return dir.listFiles()?.mapNotNull { f ->
            f.name.removeSuffix(".png").takeIf { f.name.endsWith(".png") && !it.startsWith("0") }?.toIntOrNull()
        }?.toSet() ?: emptySet()
    }

    fun loadManifest(instrument: String): Manifest? = try {
        Manifest.parse(File(dir(instrument), "manifest.json").readText())
    } catch (e: Exception) {
        null
    }

    /** Ersetzt das Manifest atomar (erst schreiben, dann umbenennen). */
    fun saveManifest(instrument: String, json: String) {
        val d = dir(instrument).apply { mkdirs() }
        val tmp = File(d, "manifest.json.tmp")
        tmp.writeText(json)
        if (!tmp.renameTo(File(d, "manifest.json"))) {
            File(d, "manifest.json").delete()
            check(tmp.renameTo(File(d, "manifest.json"))) { "Manifest konnte nicht gespeichert werden" }
        }
    }

    private fun annotationFile(pageId: Int): File {
        require(pageId > 0)
        return File(root, "annotations/$pageId.json")
    }

    fun loadAnnotations(pageId: Int): List<Stroke> {
        val f = annotationFile(pageId)
        return if (f.isFile) Annotations.fromJson(f.readText()) else emptyList()
    }

    fun saveAnnotations(pageId: Int, strokes: List<Stroke>) {
        val f = annotationFile(pageId)
        if (strokes.isEmpty()) {
            f.delete()
            return
        }
        f.parentFile?.mkdirs()
        val tmp = File(f.parentFile, "${f.name}.tmp")
        tmp.writeText(Annotations.toJson(strokes))
        if (!tmp.renameTo(f)) {
            f.delete(); tmp.renameTo(f)
        }
    }
}
