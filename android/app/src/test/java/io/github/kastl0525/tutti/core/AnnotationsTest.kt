package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AnnotationsTest {
    private val red = Annotations.COLORS[0]

    @Test
    fun roundTripAllKinds() {
        val marks = listOf(
            Stroke(red, 0.004f, listOf(0.1f to 0.2f, 0.3f to 0.4f)),
            Stamp(Symbol.MF, 0.5f, 0.6f, 0.04f, red),
            Note("Wiederholung nur 1×", 0.2f, 0.7f, 0.022f, Annotations.COLORS[1]),
        )
        val json = Annotations.toJson(marks)
        assertTrue(json.contains("\"v\":2"))
        val back = Annotations.fromJson(json)
        assertEquals(3, back.size)
        val s = back[0] as Stroke
        assertEquals(red, s.color)
        assertEquals(0.3f, s.points[1].first, 1e-4f)
        assertEquals(Symbol.MF, (back[1] as Stamp).symbol)
        assertEquals(0.6f, (back[1] as Stamp).y, 1e-4f)
        assertEquals("Wiederholung nur 1×", (back[2] as Note).text)
    }

    @Test
    fun readsVersion1Strokes() {
        val back = Annotations.fromJson("""{"v":1,"strokes":[{"c":4292030255,"w":0.004,"p":[0.1,0.2,0.3,0.4]}]}""")
        assertEquals(1, back.size)
        assertEquals(0.2f, (back[0] as Stroke).points[0].second, 1e-4f)
    }

    @Test
    fun brokenOrHostileInputIsHarmless() {
        assertTrue(Annotations.fromJson("kaputt").isEmpty())
        val clamped = Annotations.fromJson("""{"v":1,"strokes":[{"c":1,"w":9,"p":[5,-3]}]}""")
        assertEquals(1f to 0f, (clamped[0] as Stroke).points[0])
        assertEquals(0.05f, (clamped[0] as Stroke).width, 1e-6f)
        val mixed = Annotations.fromJson(
            """{"v":2,"items":[{"t":"stamp","s":"gibtsnicht","x":0.1,"y":0.1,"z":0.04,"c":1},
               {"t":"text","s":"","x":0.1,"y":0.1,"z":0.02,"c":1},{"t":"neu"},
               {"t":"text","s":"${"x".repeat(500)}","x":3,"y":0.1,"z":9,"c":1}]}""",
        )
        assertEquals(1, mixed.size)
        val n = mixed[0] as Note
        assertEquals(Annotations.MAX_TEXT, n.text.length)
        assertEquals(1f, n.x, 1e-6f)
        assertEquals(0.08f, n.size, 1e-6f)
    }

    @Test
    fun eraserHitsTopmostMarkNearPoint() {
        val line = Stroke(red, 0.004f, listOf(0.1f to 0.5f, 0.9f to 0.5f))
        val stamp = Stamp(Symbol.FERMATE, 0.5f, 0.5f, 0.04f, red)
        val marks = listOf(line, stamp)
        // auf der Fermate: sie liegt oben
        assertEquals(1, Annotations.hit(marks, 0.51f, 0.5f, aspect = 1.4f, tolerance = 0.01f))
        // auf der Linie, fern der Fermate
        assertEquals(0, Annotations.hit(marks, 0.2f, 0.503f, aspect = 1.4f, tolerance = 0.01f))
        // daneben
        assertEquals(-1, Annotations.hit(marks, 0.2f, 0.6f, aspect = 1.4f, tolerance = 0.01f))
    }

    @Test
    fun eraserUsesPageAspectForVerticalDistance() {
        val line = Stroke(red, 0.002f, listOf(0.1f to 0.5f, 0.9f to 0.5f))
        // 0.01 Seitenhöhe = 0.014 Seitenbreite bei A4 hoch: außerhalb einer Toleranz von 0.012
        assertEquals(-1, Annotations.hit(listOf(line), 0.5f, 0.51f, aspect = 1.414f, tolerance = 0.012f))
        assertEquals(0, Annotations.hit(listOf(line), 0.5f, 0.51f, aspect = 0.75f, tolerance = 0.012f))
    }

    @Test
    fun textHitUsesItsBox() {
        val note = Note("Atmen", 0.3f, 0.3f, 0.03f, red)
        assertEquals(0, Annotations.hit(listOf(note), 0.35f, 0.315f, aspect = 1f, tolerance = 0f))
        assertEquals(-1, Annotations.hit(listOf(note), 0.6f, 0.315f, aspect = 1f, tolerance = 0f))
    }

    @Test
    fun hash() {
        assertEquals(
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            sha256Hex(ByteArray(0)),
        )
    }

    @Test
    fun onlySymbolsAndTextsCanBeGrabbed() {
        val line = Stroke(red, 0.004f, listOf(0.1f to 0.5f, 0.9f to 0.5f))
        val stamp = Stamp(Symbol.MF, 0.3f, 0.5f, 0.04f, red)
        val marks = listOf(stamp, line)
        // Linie liegt oben, wird aber übergangen
        assertEquals(0, Annotations.hitMovable(marks, 0.3f, 0.5f, aspect = 1f, tolerance = 0.01f))
        assertEquals(-1, Annotations.hitMovable(marks, 0.7f, 0.5f, aspect = 1f, tolerance = 0.01f))
    }

    @Test
    fun movingStaysOnThePage() {
        val s = Annotations.moved(Stamp(Symbol.P, 0.5f, 0.5f, 0.04f, red), 0.1f, -0.7f) as Stamp
        assertEquals(0.6f, s.x, 1e-5f)
        assertEquals(0f, s.y, 1e-5f)
        val n = Annotations.moved(Note("x", 0.95f, 0.2f, 0.02f, red), 0.2f, 0.1f) as Note
        assertEquals(1f, n.x, 1e-5f)
        assertEquals(0.3f, n.y, 1e-5f)
        val line = Stroke(red, 0.004f, listOf(0.1f to 0.5f))
        assertEquals(line, Annotations.moved(line, 0.1f, 0.1f))
    }

    @Test
    fun threeSizesForSymbolsAndText() {
        assertTrue(MarkSize.KLEIN.stamp < MarkSize.MITTEL.stamp && MarkSize.MITTEL.stamp < MarkSize.GROSS.stamp)
        assertTrue(MarkSize.KLEIN.note < MarkSize.MITTEL.note && MarkSize.MITTEL.note < MarkSize.GROSS.note)
        assertEquals(Annotations.STAMP_SIZE, MarkSize.MITTEL.stamp, 1e-6f)
        assertEquals(Annotations.NOTE_SIZE, MarkSize.MITTEL.note, 1e-6f)
    }

    @Test
    fun resizingKeepsEverythingElse() {
        val s = Annotations.resized(Stamp(Symbol.F, 0.4f, 0.5f, 0.04f, red), MarkSize.GROSS) as Stamp
        assertEquals(MarkSize.GROSS.stamp, s.size, 1e-6f)
        assertEquals(0.4f, s.x, 1e-6f)
        val n = Annotations.resized(Note("pp", 0.1f, 0.1f, 0.024f, red), MarkSize.KLEIN) as Note
        assertEquals(MarkSize.KLEIN.note, n.size, 1e-6f)
        assertEquals("pp", n.text)
        val line = Stroke(red, 0.004f, listOf(0.1f to 0.5f))
        assertEquals(line, Annotations.resized(line, MarkSize.GROSS))
    }

    @Test
    fun sizeOfExistingMarkIsRecognised() {
        assertEquals(MarkSize.GROSS, MarkSize.of(Stamp(Symbol.P, 0f, 0f, MarkSize.GROSS.stamp, red)))
        assertEquals(MarkSize.KLEIN, MarkSize.of(Note("x", 0f, 0f, MarkSize.KLEIN.note, red)))
        assertEquals(MarkSize.MITTEL, MarkSize.of(Stamp(Symbol.P, 0f, 0f, 0.041f, red)))
    }
}
