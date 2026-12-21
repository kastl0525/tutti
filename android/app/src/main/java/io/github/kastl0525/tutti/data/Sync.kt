package io.github.kastl0525.tutti.data

import io.github.kastl0525.tutti.core.Changes
import io.github.kastl0525.tutti.core.Manifest
import io.github.kastl0525.tutti.core.MarkSync
import io.github.kastl0525.tutti.core.ServerAddress
import io.github.kastl0525.tutti.core.SyncPlan
import io.github.kastl0525.tutti.core.sha256Hex
import java.io.File

sealed interface SyncResult {
    /** [newPieces]: Stücke/Märsche mit neuen Noten; [marks]: Seiten mit Markierungen gesichert/übernommen; [marksFailed]: Markierungen nicht abgeglichen. */
    data class Done(
        val downloaded: Int,
        val unchanged: Int,
        val removed: Int,
        val newPieces: Int = 0,
        val marks: Int = 0,
        val marksFailed: Boolean = false,
    ) : SyncResult
    data class Waiting(val detail: String) : SyncResult
    data object PickInstrument : SyncResult
    data class Failed(val message: String, val detail: String = "") : SyncResult
}

/** Ablauf wie in der PocketBook-App (CLAUDE.md „Geräteablauf“), nur ohne Querformat-Zwang. */
class Sync(private val store: Store, private val discovery: Discovery) {

    fun run(status: (String, String) -> Unit, progress: (Int, Int) -> Unit): SyncResult {
        status("Server wird gesucht …", "")
        val saved = store.server
        val found = runCatching { discovery.search(saved) }.getOrDefault(emptyList())
        val candidates = (listOfNotNull(saved) + found.map { it.address }).distinct()
        if (candidates.isEmpty()) {
            return SyncResult.Failed(
                "Kein Tutti-Server im WLAN gefunden. Läuft Tutti am PC?",
                "Tablet und PC müssen im selben WLAN sein. Die Adresse lässt sich auch in den Einstellungen eingeben.",
            )
        }
        status("Verbindung zum Server …", if (found.isEmpty() && saved != null) "Suche ohne Treffer – gespeicherte Adresse $saved wird verwendet" else "")

        var server: ServerAddress? = null
        var me: Me? = null
        for (c in candidates) {
            try {
                me = connect(c, status)
                server = c
                break
            } catch (e: ApiException) {
                if (e.status != 0) return SyncResult.Failed(e.message ?: "Fehler vom Server")
            }
        }
        if (server == null || me == null) {
            return SyncResult.Failed(
                "Server nicht erreichbar",
                "Versucht: ${candidates.joinToString(", ")}. Firewall am PC prüfen oder Adresse in den Einstellungen eingeben.",
            )
        }
        store.server = server
        found.firstOrNull { it.address == server }?.let { store.serverName = it.name }
        store.musician = me.musician
        store.assigned = me.labels
        adoptMarks(me.musician)
        store.removeOtherInstruments(me.instruments)

        if (me.instruments.isEmpty()) {
            return SyncResult.Waiting(
                "Im Web unter „Musiker“ dieses Tablet einem Musiker zuordnen und ihm eine Stimme zuweisen, dann erneut synchronisieren. Seriennummer: ${store.serial}",
            )
        }
        val current = store.instrument
        val instrument = when {
            current != null && current in me.instruments -> current
            me.instruments.size == 1 -> me.instruments[0].also { store.instrument = it }
            else -> {
                store.instrument = null
                return SyncResult.PickInstrument
            }
        }
        return syncInstrument(Api(server, store.token), instrument, status, progress)
    }

    private fun connect(c: ServerAddress, status: (String, String) -> Unit): Me {
        val token = store.token
        if (token != null) {
            try {
                return Api(c, token).me(timeoutMs = 4000)
            } catch (e: ApiException) {
                if (e.status != 401) throw e
                store.token = null
            }
        }
        status("Gerät wird angemeldet …", "")
        store.token = Api(c, null).register(store.serial, store.model)
        return Api(c, store.token).me()
    }

    fun syncInstrument(api: Api, instrument: String, status: (String, String) -> Unit, progress: (Int, Int) -> Unit): SyncResult {
        status("Noten werden geladen …", store.label(instrument))
        val json = try {
            api.manifest(instrument)
        } catch (e: ApiException) {
            if (e.code == "instrument_not_assigned") {
                store.instrument = null
                return SyncResult.PickInstrument
            }
            return SyncResult.Failed(e.message ?: "Fehler vom Server", "Die bisherigen Noten bleiben erhalten.")
        }
        val remote = try {
            Manifest.parse(json)
        } catch (e: IllegalArgumentException) {
            return SyncResult.Failed("Antwort des Servers unlesbar", "Die bisherigen Noten bleiben erhalten.")
        }
        val plan = SyncPlan.build(remote, store.loadManifest(instrument), store.localPageIds(instrument))
        progress(0, plan.download.size)
        for ((i, page) in plan.download.withIndex()) {
            val bytes = try {
                api.page(page.id)
            } catch (e: ApiException) {
                return SyncResult.Failed(e.message ?: "Fehler vom Server", "Die bisherigen Noten bleiben erhalten.")
            }
            if (sha256Hex(bytes) != page.hash) {
                return SyncResult.Failed("Eine Seite kam beschädigt an. Erneut synchronisieren.", "Die bisherigen Noten bleiben erhalten.")
            }
            val target = store.pageFile(instrument, page.id)
            val part = File(target.parentFile, "${page.id}.png.part")
            part.writeBytes(bytes)
            if (!part.renameTo(target)) {
                target.delete()
                part.renameTo(target)
            }
            progress(i + 1, plan.download.size)
        }
        val previous = store.loadManifest(instrument)
        store.saveManifest(instrument, json)
        for (id in plan.remove) store.pageFile(instrument, id).delete()
        val pieceIds = remote.books.flatMap { b -> b.pieces.map { it.id } }.toSet()
        val fresh = Changes.newPieces(previous, remote)
        store.setNewPieces(instrument, (store.newPieces(instrument) + fresh) intersect pieceIds)
        store.lastSync = System.currentTimeMillis()
        status("Markierungen werden abgeglichen …", "")
        val marks = runCatching { syncMarks(api) }
        return SyncResult.Done(
            plan.download.size,
            plan.unchanged,
            plan.remove.size,
            newPieces = fresh.size,
            marks = marks.getOrDefault(0),
            marksFailed = marks.isFailure,
        )
    }

    /**
     * Markierungen gehören dem Musiker. Erstes Mal (Version ≤ 2.4): alle vorhandenen zum Sichern vormerken.
     * Anderer Musiker auf dem Tablet: die alten gelten nicht mehr.
     */
    private fun adoptMarks(musician: String) {
        if (musician.isEmpty() || musician == store.marksOwner) return
        if (store.marksOwner.isEmpty()) {
            store.dirtyMarks = store.dirtyMarks + store.markedPages()
        } else {
            store.clearMarks()
        }
        store.marksOwner = musician
    }

    /**
     * Erst geänderte Seiten hochladen, dann Änderungen anderer Tablets übernehmen.
     * Gibt die Zahl der gesicherten und übernommenen Seiten zurück; Netzfehler werfen ApiException.
     */
    fun syncMarks(api: Api): Int {
        if (store.musician.isEmpty() || store.marksOwner != store.musician) return 0
        var count = 0
        val pushed = HashMap<Int, Long>()
        for (pageId in store.dirtyMarks.sorted()) {
            val sent = store.marksJson(pageId)
            try {
                pushed[pageId] = api.putAnnotations(pageId, sent)
                store.marksSaved(pageId, sent)
                count++
            } catch (e: ApiException) {
                when {
                    e.status == 0 || e.status >= 500 -> throw e
                    e.status == 404 -> {
                        // Seite gibt es nicht mehr
                        store.applyRemoteMarks(pageId, null)
                        store.dropDirty(pageId)
                    }
                    e.code == "no_musician" -> return count
                    else -> store.dropDirty(pageId) // z. B. Stimme nicht mehr zugewiesen: bleibt nur lokal
                }
            }
        }
        val (rev, rows) = MarkSync.parse(api.annotations(store.marksRev))
        for (row in MarkSync.toApply(rows, store.dirtyMarks)) {
            if (pushed[row.pageId] == row.rev) continue
            store.applyRemoteMarks(row.pageId, row.data)
            count++
        }
        store.marksRev = rev
        return count
    }
}
