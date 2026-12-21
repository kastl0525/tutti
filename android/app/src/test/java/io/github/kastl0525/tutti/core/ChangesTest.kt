package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Test

class ChangesTest {
    private fun m(vararg pieces: Pair<Int, List<PageRef>>) =
        Manifest("", listOf(Book(1, "B", BookKind.KONZERT, pieces.map { (id, pages) -> Piece(id, "S$id", "", pages) })))

    private val a = "a".repeat(64)
    private val b = "b".repeat(64)

    @Test
    fun firstSyncMarksNothing() {
        assertEquals(emptySet<Int>(), Changes.newPieces(null, m(1 to listOf(PageRef(1, a)))))
    }

    @Test
    fun newAndChangedPiecesOnly() {
        val old = m(1 to listOf(PageRef(1, a)), 2 to listOf(PageRef(2, a)))
        val new = m(
            1 to listOf(PageRef(1, a)),
            2 to listOf(PageRef(2, b)),
            3 to listOf(PageRef(3, a)),
        )
        assertEquals(setOf(2, 3), Changes.newPieces(old, new))
    }

    @Test
    fun removedPageIsNoNews() {
        val old = m(1 to listOf(PageRef(1, a), PageRef(2, a)))
        assertEquals(emptySet<Int>(), Changes.newPieces(old, m(1 to listOf(PageRef(1, a)))))
    }

    @Test
    fun replacedPagesAreThoseWithANewImage() {
        val old = m(1 to listOf(PageRef(1, a), PageRef(2, a)), 2 to listOf(PageRef(3, a)))
        val new = m(1 to listOf(PageRef(1, b), PageRef(2, a)), 2 to listOf(PageRef(4, a)))
        assertEquals(setOf(1), Changes.replacedPages(old, new))
        assertEquals(emptySet<Int>(), Changes.replacedPages(null, new))
    }
}
