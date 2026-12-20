package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AnnotationsTest {
    @Test
    fun roundTrip() {
        val strokes = listOf(Stroke(0xFFD32F2FL, 0.004f, listOf(0.1f to 0.2f, 0.3f to 0.4f)))
        val back = Annotations.fromJson(Annotations.toJson(strokes))
        assertEquals(1, back.size)
        assertEquals(0xFFD32F2FL, back[0].color)
        assertEquals(0.3f, back[0].points[1].first, 1e-4f)
    }

    @Test
    fun brokenOrHostileInputIsHarmless() {
        assertTrue(Annotations.fromJson("kaputt").isEmpty())
        val clamped = Annotations.fromJson("""{"v":1,"strokes":[{"c":1,"w":9,"p":[5,-3]}]}""")
        assertEquals(1f to 0f, clamped[0].points[0])
        assertEquals(0.05f, clamped[0].width, 1e-6f)
    }

    @Test
    fun hash() {
        assertEquals(
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            sha256Hex(ByteArray(0)),
        )
    }
}
