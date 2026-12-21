package io.github.kastl0525.tutti.core

import org.json.JSONObject

/** Markierungen einer Seite, wie der Server sie liefert; [data] null = gelöscht. */
data class RemoteMarks(val pageId: Int, val rev: Long, val data: String?)

/** Abgleich der Markierungen mit dem Server (GET/PUT /api/device/annotations, docs/api.md). */
object MarkSync {
    /** Antwort von GET /api/device/annotations → (neueste rev, Änderungen). */
    fun parse(json: String): Pair<Long, List<RemoteMarks>> {
        val root = JSONObject(json)
        val arr = root.getJSONArray("annotations")
        val rows = (0 until arr.length()).mapNotNull { i ->
            runCatching {
                val o = arr.getJSONObject(i)
                val id = o.getInt("page_id")
                if (id <= 0) return@runCatching null
                RemoteMarks(id, o.getLong("rev"), if (o.isNull("data")) null else o.getJSONObject("data").toString())
            }.getOrNull()
        }
        return root.getLong("rev") to rows
    }

    /** Body für PUT: {"data": <markierungen>} oder {"data": null} zum Löschen. */
    fun body(marksJson: String?): String = "{\"data\":${marksJson ?: "null"}}"

    /** Was lokal übernommen wird: je Seite die neueste Änderung, außer Seiten mit noch nicht gesicherten Änderungen. */
    fun toApply(rows: List<RemoteMarks>, dirty: Set<Int>): List<RemoteMarks> =
        rows.filter { it.pageId !in dirty }.groupBy { it.pageId }.map { (_, list) -> list.maxBy { it.rev } }
}
