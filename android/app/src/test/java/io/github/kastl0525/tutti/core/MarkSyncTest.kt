package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MarkSyncTest {
    @Test
    fun parsesServerResponse() {
        val (rev, rows) = MarkSync.parse(
            """{"rev": 7, "annotations": [
                 {"page_id": 3, "rev": 5, "data": {"v": 2, "items": []}},
                 {"page_id": 4, "rev": 7, "data": null}]}""",
        )
        assertEquals(7L, rev)
        assertEquals(listOf(3, 4), rows.map { it.pageId })
        assertTrue(rows[0].data!!.contains("\"items\""))
        assertNull(rows[1].data)
    }

    @Test
    fun ignoresInvalidRows() {
        val (_, rows) = MarkSync.parse("""{"rev":2,"annotations":[{"page_id":0,"rev":1,"data":null},{"page_id":"x"}]}""")
        assertTrue(rows.isEmpty())
    }

    @Test
    fun requestBody() {
        assertEquals("""{"data":null}""", MarkSync.body(null))
        assertEquals("""{"data":{"v":2,"items":[]}}""", MarkSync.body("""{"v":2,"items":[]}"""))
    }

    @Test
    fun localUnsavedChangesWinAndNewestRowPerPage() {
        val rows = listOf(
            RemoteMarks(1, 3, "a"),
            RemoteMarks(2, 4, "b"),
            RemoteMarks(1, 6, "c"),
        )
        assertEquals(listOf(RemoteMarks(1, 6, "c")), MarkSync.toApply(rows, dirty = setOf(2)))
    }
}
