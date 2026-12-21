package io.github.kastl0525.tutti.core

/** Vergrößern einer Notenseite: Faktor 1..[MAX], Verschiebung so, dass die Seite den Rahmen nie freigibt. */
data class Zoom(val scale: Float = 1f, val x: Float = 0f, val y: Float = 0f) {
    val zoomed: Boolean get() = scale > 1.01f

    /** Zwei Finger: um [cx]/[cy] (Rahmenkoordinaten) um [factor] vergrößern und um [dx]/[dy] schieben. */
    fun transform(factor: Float, cx: Float, cy: Float, dx: Float, dy: Float, w: Float, h: Float): Zoom {
        val s = (scale * factor).coerceIn(1f, MAX)
        val k = s / scale
        // Punkt unter den Fingern bleibt stehen: x' = c - (c - x) * k
        return Zoom(s, cx - (cx - x) * k + dx, cy - (cy - y) * k + dy).clamped(w, h)
    }

    fun pan(dx: Float, dy: Float, w: Float, h: Float) = copy(x = x + dx, y = y + dy).clamped(w, h)

    fun clamped(w: Float, h: Float): Zoom =
        if (scale <= 1f) Zoom() else copy(x = x.coerceIn(w - w * scale, 0f), y = y.coerceIn(h - h * scale, 0f))

    companion object {
        const val MAX = 4f
    }
}
