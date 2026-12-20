package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class ManifestTest {
    private val h1 = "a".repeat(64)
    private val h2 = "b".repeat(64)
    private val json = """
        {"generated_at": "2026-12-20T18:00:00Z", "books": [
          {"id": 4, "name": "Frühjahrskonzert", "kind": "konzert", "marches": [
            {"id": 9, "name": "Arsenal", "label": "3", "pages": [{"id": 11, "hash": "$h1"}, {"id": 12, "hash": "$h2"}]}]},
          {"id": 1, "name": "Marschbuch 1", "marches": [
            {"id": 2, "name": "Kaiser's / Marsch", "label": "", "pages": [{"id": 13, "hash": "$h1"}]}]}
        ]}
    """.trimIndent()

    @Test
    fun parsesBooksKindsAndPages() {
        val m = Manifest.parse(json)
        assertEquals(listOf(BookKind.KONZERT, BookKind.MARSCH), m.books.map { it.kind })
        assertEquals("3", m.books[0].pieces[0].label)
        assertEquals(listOf(11, 12, 13), m.pages.map { it.id })
        assertEquals(h2, m.hashOf(12))
        assertEquals("Kaiser's / Marsch", m.books[1].pieces[0].name)
    }

    @Test
    fun rejectsInvalidContent() {
        assertThrows(IllegalArgumentException::class.java) { Manifest.parse("nicht json") }
        assertThrows(IllegalArgumentException::class.java) { Manifest.parse("{}") }
        assertThrows(Exception::class.java) {
            Manifest.parse("""{"books":[{"id":1,"name":"x","marches":[{"id":2,"name":"y","pages":[{"id":3,"hash":"../x"}]}]}]}""")
        }
        assertThrows(Exception::class.java) {
            Manifest.parse("""{"books":[{"id":-1,"name":"x","marches":[]}]}""")
        }
    }
}
