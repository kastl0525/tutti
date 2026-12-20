package io.github.kastl0525.tutti.core

import org.json.JSONArray
import org.json.JSONObject

/** Notenbestand einer Stimme, wie GET /api/device/manifest/<stimme> ihn liefert. */
data class PageRef(val id: Int, val hash: String)

data class Piece(val id: Int, val name: String, val label: String, val pages: List<PageRef>)

enum class BookKind { MARSCH, KONZERT }

data class Book(val id: Int, val name: String, val kind: BookKind, val pieces: List<Piece>)

data class Manifest(val generatedAt: String, val books: List<Book>) {
    val pages: List<PageRef> get() = books.flatMap { b -> b.pieces.flatMap { it.pages } }

    fun hashOf(pageId: Int): String? = pages.firstOrNull { it.id == pageId }?.hash

    companion object {
        private val HASH = Regex("^[0-9a-f]{64}$")

        /** Wirft IllegalArgumentException bei ungültigem Inhalt (dann bleibt das alte Manifest gültig). */
        fun parse(json: String): Manifest {
            val root = try {
                JSONObject(json)
            } catch (e: Exception) {
                throw IllegalArgumentException("Manifest ist kein JSON", e)
            }
            val books = root.optJSONArray("books") ?: throw IllegalArgumentException("books fehlt")
            return Manifest(root.optString("generated_at", ""), books.objects().map(::book))
        }

        private fun book(o: JSONObject) = Book(
            id = positive(o, "id"),
            name = o.getString("name"),
            kind = if (o.optString("kind", "marsch") == "konzert") BookKind.KONZERT else BookKind.MARSCH,
            pieces = (o.optJSONArray("marches") ?: JSONArray()).objects().map(::piece),
        )

        private fun piece(o: JSONObject) = Piece(
            id = positive(o, "id"),
            name = o.getString("name"),
            label = o.optString("label", ""),
            pages = (o.optJSONArray("pages") ?: JSONArray()).objects().map {
                val hash = it.getString("hash")
                require(HASH.matches(hash)) { "Ungültiger Seiten-Hash" }
                PageRef(positive(it, "id"), hash)
            },
        )

        private fun positive(o: JSONObject, key: String): Int {
            val v = o.getInt(key)
            require(v > 0) { "$key muss positiv sein" }
            return v
        }

        private fun JSONArray.objects(): List<JSONObject> = (0 until length()).map { getJSONObject(it) }
    }
}
