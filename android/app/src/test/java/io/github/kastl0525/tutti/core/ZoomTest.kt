package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ZoomTest {
    @Test
    fun pinchKeepsPointUnderFingers() {
        val z = Zoom().transform(2f, cx = 100f, cy = 50f, dx = 0f, dy = 0f, w = 400f, h = 300f)
        assertEquals(2f, z.scale, 1e-4f)
        // Seitenpunkt (100, 50) liegt nach dem Vergrößern wieder bei (100, 50)
        assertEquals(100f, z.x + 100f * z.scale, 1e-3f)
        assertEquals(50f, z.y + 50f * z.scale, 1e-3f)
        assertTrue(z.zoomed)
    }

    @Test
    fun neverShowsBeyondThePage() {
        val z = Zoom(2f).pan(500f, -900f, 400f, 300f)
        assertEquals(0f, z.x, 1e-4f)
        assertEquals(-300f, z.y, 1e-4f)
    }

    @Test
    fun limitsAndResets() {
        assertEquals(Zoom.MAX, Zoom().transform(10f, 0f, 0f, 0f, 0f, 400f, 300f).scale, 1e-4f)
        val back = Zoom(2f, -100f, -50f).transform(0.3f, 0f, 0f, 0f, 0f, 400f, 300f)
        assertEquals(Zoom(), back)
        assertFalse(back.zoomed)
    }
}
