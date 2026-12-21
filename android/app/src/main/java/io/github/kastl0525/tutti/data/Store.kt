package io.github.kastl0525.tutti.data

import android.content.Context
import android.os.Build
import io.github.kastl0525.tutti.core.Annotations
import io.github.kastl0525.tutti.core.Mark
import io.github.kastl0525.tutti.core.Manifest
import io.github.kastl0525.tutti.core.Protocol
import io.github.kastl0525.tutti.core.ServerAddress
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

    // ---- Markierungen ----

    private fun annotationFile(pageId: Int): File {
        require(pageId > 0)
        return File(root, "annotations/$pageId.json")
    }

    fun loadMarks(pageId: Int): List<Mark> {
        val f = annotationFile(pageId)
        return if (f.isFile) Annotations.fromJson(f.readText()) else emptyList()
    }

    /** Inhalt der Datei (für den Server), null = keine Markierungen. */
    @Synchronized
    fun marksJson(pageId: Int): String? = annotationFile(pageId).takeIf { it.isFile }?.readText()

    /** Vom Tablet geändert: speichern und zum Sichern auf dem Server vormerken. */
    @Synchronized
    fun saveMarks(pageId: Int, marks: List<Mark>) {
        writeMarks(pageId, if (marks.isEmpty()) null else Annotations.toJson(marks))
        dirtyMarks = dirtyMarks + pageId
    }

    /** Vom Server übernommen (nicht vormerken). */
    @Synchronized
    fun applyRemoteMarks(pageId: Int, json: String?) {
        writeMarks(pageId, json?.let { Annotations.toJson(Annotations.fromJson(it)) }?.takeIf { Annotations.fromJson(it).isNotEmpty() })
    }

    /** Nach erfolgreichem Sichern: nur austragen, wenn seither nichts mehr geändert wurde. */
    @Synchronized
    fun marksSaved(pageId: Int, sent: String?) {
        if (marksJson(pageId) == sent) dirtyMarks = dirtyMarks - pageId
    }

    @Synchronized
    fun dropDirty(pageId: Int) {
        dirtyMarks = dirtyMarks - pageId
    }

    private fun writeMarks(pageId: Int, json: String?) {
        val f = annotationFile(pageId)
        if (json == null) {
            f.delete()
            return
        }
        f.parentFile?.mkdirs()
        val tmp = File(f.parentFile, "${f.name}.tmp")
        tmp.writeText(json)
        if (!tmp.renameTo(f)) {
            f.delete(); tmp.renameTo(f)
        }
    }

    /** Seiten mit Änderungen, die noch nicht auf dem Server gesichert sind. */
    var dirtyMarks: Set<Int>
        @Synchronized get() = prefs.getStringSet("marks_dirty", emptySet())!!.mapNotNull { it.toIntOrNull() }.filter { it > 0 }.toSet()
        @Synchronized set(v) = prefs.edit().putStringSet("marks_dirty", v.map(Int::toString).toSet()).apply()

    /** Stand der Markierungen vom Server (rev). */
    var marksRev: Long
        get() = prefs.getLong("marks_rev", 0L)
        set(v) = prefs.edit().putLong("marks_rev", v).apply()

    /** Musiker, dem die Markierungen auf dem Tablet gehören. */
    var marksOwner: String
        get() = prefs.getString("marks_owner", "") ?: ""
        set(v) = prefs.edit().putString("marks_owner", v).apply()

    /** Seiten-IDs mit Markierungen auf dem Tablet. */
    fun markedPages(): Set<Int> = File(root, "annotations").listFiles()
        ?.mapNotNull { f -> f.name.removeSuffix(".json").takeIf { f.name.endsWith(".json") }?.toIntOrNull() }
        ?.filter { it > 0 }?.toSet() ?: emptySet()

    /** Anderer Musiker auf diesem Tablet: seine Markierungen gelten hier nicht mehr. */
    @Synchronized
    fun clearMarks() {
        File(root, "annotations").deleteRecursively()
        dirtyMarks = emptySet()
        marksRev = 0
    }

    // ---- Synchronisieren ----

    /** Zeitpunkt des letzten erfolgreichen Synchronisierens (ms), 0 = nie. */
    var lastSync: Long
        get() = prefs.getLong("last_sync", 0L)
        set(v) = prefs.edit().putLong("last_sync", v).apply()

    /** Stücke/Märsche mit neuen Noten seit dem Synchronisieren, bis sie geöffnet werden. */
    fun newPieces(instrument: String): Set<Int> =
        prefs.getStringSet("new_$instrument", emptySet())!!.mapNotNull { it.toIntOrNull() }.toSet()

    fun setNewPieces(instrument: String, ids: Set<Int>) {
        require(Protocol.instrumentIdValid(instrument))
        prefs.edit().putStringSet("new_$instrument", ids.map(Int::toString).toSet()).apply()
    }

    /** Noten von Stimmen, die nicht mehr zugewiesen sind, vom Tablet löschen. */
    fun removeOtherInstruments(keep: Collection<String>) {
        root.listFiles()?.filter { it.isDirectory && Protocol.instrumentIdValid(it.name) && it.name !in keep }?.forEach {
            it.deleteRecursively()
            prefs.edit().remove("new_${it.name}").apply()
        }
    }

    /** Belegter Speicher: (Noten, Markierungen) in Bytes. */
    fun usage(): Pair<Long, Long> {
        val marks = File(root, "annotations").walk().filter { it.isFile }.sumOf { it.length() }
        val all = root.walk().filter { it.isFile }.sumOf { it.length() }
        return (all - marks) to marks
    }
}
