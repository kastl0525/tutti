package io.github.kastl0525.tutti.core

import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/**
 * Speichert Markierungen im Hintergrund, in der Reihenfolge, in der sie entstehen.
 * Was noch nicht auf dem Speicher liegt, liefert [get] aus dem Arbeitsspeicher; scheitert das
 * Schreiben (Speicher voll), bleibt es dort und [retry] versucht es erneut.
 * [onState]: true, solange etwas nicht gespeichert werden konnte (Aufruf aus dem Hintergrund).
 */
class MarksQueue(
    private val load: (Int) -> List<Mark>,
    private val save: (Int, List<Mark>) -> Unit,
    private val onState: (Boolean) -> Unit,
) {
    private val writer = Executors.newSingleThreadExecutor()
    private val unsaved = ConcurrentHashMap<Int, List<Mark>>()
    private val failed = mutableSetOf<Int>() // nur im Schreib-Faden

    fun get(pageId: Int): List<Mark> = unsaved[pageId] ?: load(pageId)

    fun put(pageId: Int, marks: List<Mark>) {
        unsaved[pageId] = marks
        writer.execute { write(pageId, marks) }
    }

    fun retry() = unsaved.forEach { (id, marks) -> writer.execute { write(id, marks) } }

    /** Ausstehendes noch speichern, dann beenden. */
    fun close() {
        writer.shutdown()
        writer.awaitTermination(2, TimeUnit.SECONDS)
    }

    private fun write(pageId: Int, marks: List<Mark>) {
        if (unsaved[pageId] !== marks) return // schon überholt
        try {
            save(pageId, marks)
            unsaved.remove(pageId, marks)
            failed -= pageId
        } catch (e: Exception) {
            failed += pageId
        }
        onState(failed.isNotEmpty())
    }
}
