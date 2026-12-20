package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Test

class SyncPlanTest {
    private fun manifest(vararg pages: Pair<Int, String>) =
        Manifest("", listOf(Book(1, "B", BookKind.MARSCH, listOf(Piece(1, "M", "", pages.map { PageRef(it.first, it.second) })))))

    @Test
    fun firstSyncDownloadsEverything() {
        val plan = SyncPlan.build(manifest(1 to "a", 2 to "b"), null, emptySet())
        assertEquals(listOf(1, 2), plan.download.map { it.id })
        assertEquals(emptyList<Int>(), plan.remove)
    }

    @Test
    fun onlyChangedMissingAndStale() {
        val previous = manifest(1 to "a", 2 to "b", 3 to "c")
        val remote = manifest(1 to "a", 2 to "B", 4 to "d")
        val plan = SyncPlan.build(remote, previous, setOf(1, 2, 3))
        assertEquals(listOf(2, 4), plan.download.map { it.id })
        assertEquals(listOf(3), plan.remove)
        assertEquals(1, plan.unchanged)
    }

    @Test
    fun missingFileIsDownloadedAgain() {
        val m = manifest(1 to "a")
        assertEquals(listOf(1), SyncPlan.build(m, m, emptySet()).download.map { it.id })
    }
}
