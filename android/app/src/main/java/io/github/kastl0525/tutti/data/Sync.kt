package io.github.kastl0525.tutti.data

import io.github.kastl0525.tutti.core.Changes
import io.github.kastl0525.tutti.core.Manifest
import io.github.kastl0525.tutti.core.ServerAddress
import io.github.kastl0525.tutti.core.SyncPlan
import io.github.kastl0525.tutti.core.sha256Hex
import java.io.File
import java.io.IOException

sealed interface SyncResult {
    /** [newPieces]: Stücke/Märsche mit neuen Noten; [marksToCheck]: ersetzte Seiten mit Markierungen. */
    data class Done(
        val downloaded: Int,
        val unchanged: Int,
        val removed: Int,
        val newPieces: Int = 0,
        val marksToCheck: Int = 0,
    ) : SyncResult
    data class Waiting(val detail: String) : SyncResult
    data object PickInstrument : SyncResult

    /** Noten sind gerade aufgeschlagen: geladen, aber noch nicht übernommen (nächster Sync holt es nach). */
    data object Held : SyncResult
    data class Failed(val message: String, val detail: String = "") : SyncResult
}

/** Ablauf wie in der PocketBook-App (CLAUDE.md „Geräteablauf“), nur ohne Querformat-Zwang. */
class Sync(private val store: Store, private val search: (ServerAddress?) -> List<Discovery.Found>) {

    /**
     * [background]: von selbst gestartet; meldet das Tablet dann nicht neu an.
     * [hold]: true, solange der neue Stand nicht übernommen werden darf.
     */
    fun run(
        status: (String, String) -> Unit,
        progress: (Int, Int) -> Unit,
        background: Boolean = false,
        hold: () -> Boolean = { false },
    ): SyncResult {
        status("Server wird gesucht …", "")
        val saved = store.server
        val found = runCatching { search(saved) }.getOrDefault(emptyList())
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
        // Erst mit der vorhandenen Anmeldung bei allen Servern: im WLAN kann auch ein fremder Tutti laufen.
        val token = store.token
        var refusedBy: ServerAddress? = null
        if (token != null) {
            for (c in candidates) {
                try {
                    me = Api(c, token).me(timeoutMs = 4000)
                    server = c
                    break
                } catch (e: ApiException) {
                    if (!e.fromTutti) continue // nicht erreichbar oder kein Tutti: nächste Adresse
                    if (e.status == 401) refusedBy = refusedBy ?: c
                    else return SyncResult.Failed(e.message ?: "Fehler vom Server")
                }
            }
        }
        // Neu anmelden löst die Zuordnung zum Musiker: nie von selbst im Hintergrund.
        if (me == null && background && (refusedBy != null || token == null)) {
            return SyncResult.Waiting("Tablet ist am Server nicht angemeldet.")
        }
        // Auch von Hand nur dort, wo das Tablet hingehört: Ein fremder Tutti im selben WLAN
        // darf die Anmeldung zu Hause nicht ersetzen. Ohne gespeicherte Adresse gilt der gefundene Server.
        if (me == null && refusedBy != null && saved != null && refusedBy != saved) {
            return SyncResult.Failed(
                "Anderer Tutti-Server im WLAN",
                "Das Tablet ist an diesem Server nicht angemeldet. Zum Wechseln $refusedBy in den Einstellungen als Server-Adresse eingeben.",
            )
        }
        if (me == null) {
            for (c in if (token == null) candidates else listOfNotNull(refusedBy)) {
                try {
                    status("Gerät wird angemeldet …", "")
                    store.token = Api(c, null).register(store.serial, store.model)
                    me = Api(c, store.token).me()
                    server = c
                    break
                } catch (e: ApiException) {
                    if (e.fromTutti) return SyncResult.Failed(e.message ?: "Fehler vom Server")
                }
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
        store.updateVersion = me.updateVersion ?: ""
        store.updateDownloadable = me.updateUrl != null

        // Ohne Stimmen (neu angemeldet, noch niemandem zugeordnet) bleiben die Noten auf dem Tablet lesbar.
        if (me.instruments.isEmpty()) {
            return SyncResult.Waiting(
                "Im Web unter „Musiker“ dieses Tablet einem Musiker zuordnen und ihm eine Stimme zuweisen, dann erneut synchronisieren. Seriennummer: ${store.serial}",
            )
        }
        // Die aufgeschlagenen Noten gehören zu einer entzogenen Stimme: erst nach dem Schließen übernehmen
        if (store.instrument !in me.instruments && hold()) return SyncResult.Held
        store.assigned = me.labels
        store.removeOtherInstruments(me.instruments)
        val current = store.instrument
        val instrument = when {
            current != null && current in me.instruments -> current
            me.instruments.size == 1 -> me.instruments[0].also { store.instrument = it }
            else -> {
                store.instrument = null
                return SyncResult.PickInstrument
            }
        }
        return syncInstrument(Api(server, store.token), instrument, status, progress, hold)
    }

    fun syncInstrument(
        api: Api,
        instrument: String,
        status: (String, String) -> Unit,
        progress: (Int, Int) -> Unit,
        hold: () -> Boolean = { false },
    ): SyncResult {
        status("Noten werden geladen …", store.label(instrument))
        val json = try {
            api.manifest(instrument)
        } catch (e: ApiException) {
            if (e.code == "instrument_not_assigned") {
                if (hold()) return SyncResult.Held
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
            try {
                part.writeBytes(bytes)
                if (!part.renameTo(target)) {
                    target.delete()
                    if (!part.renameTo(target)) throw IOException("$target")
                }
            } catch (e: IOException) {
                return SyncResult.Failed(STORAGE_FULL, "Die bisherigen Noten bleiben erhalten.")
            }
            progress(i + 1, plan.download.size)
        }
        val previous = store.loadManifest(instrument)
        if (hold() && previous?.books != remote.books) return SyncResult.Held
        store.saveManifest(instrument, json)
        for (id in plan.remove) store.pageFile(instrument, id).delete()
        val pieceIds = remote.books.flatMap { b -> b.pieces.map { it.id } }.toSet()
        val fresh = Changes.newPieces(previous, remote)
        store.setNewPieces(instrument, (store.newPieces(instrument) + fresh) intersect pieceIds)
        // Ersetzte Seiten mit Markierungen: Markierungen bleiben, das Tablet weist darauf hin
        val check = Changes.replacedPages(previous, remote) intersect store.markedPages()
        store.marksToCheck = store.marksToCheck + check
        store.lastSync = System.currentTimeMillis()
        return SyncResult.Done(
            plan.download.size,
            plan.unchanged,
            plan.remove.size,
            newPieces = fresh.size,
            marksToCheck = check.size,
        )
    }
}
