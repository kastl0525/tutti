package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.io.IOException
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch

class MarksQueueTest {
    private val disk = ConcurrentHashMap<Int, List<Mark>>()
    private fun mark(text: String): List<Mark> = listOf(Note(text, 0.1f, 0.1f, 0.02f, Annotations.COLORS[0]))

    @Test
    fun readsWhatIsNotYetSaved() {
        val gate = CountDownLatch(1)
        val q = MarksQueue({ disk[it].orEmpty() }, { id, m -> gate.await(); disk[id] = m }, {})
        q.put(1, mark("a"))
        q.put(1, mark("b"))
        assertNull(disk[1])
        assertEquals(mark("b"), q.get(1))
        gate.countDown()
        q.close()
        assertEquals(mark("b"), disk[1])
        assertEquals(mark("b"), q.get(1))
    }

    @Test
    fun fullStorageKeepsMarksAndRetrySavesThem() {
        var full = true
        val states = mutableListOf<Boolean>()
        val q = MarksQueue({ disk[it].orEmpty() }, { id, m -> if (full) throw IOException("voll") else disk[id] = m }, { synchronized(states) { states += it } })
        q.put(1, mark("a"))
        while (synchronized(states) { states.isEmpty() }) Thread.sleep(5)
        assertEquals(mark("a"), q.get(1))
        assertNull(disk[1])
        full = false
        q.retry()
        q.close()
        assertEquals(mark("a"), disk[1])
        assertEquals(listOf(true, false), states)
    }
}
