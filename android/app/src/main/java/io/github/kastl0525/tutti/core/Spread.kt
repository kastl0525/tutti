package io.github.kastl0525.tutti.core

enum class TapAction { BACK, FORWARD, TOGGLE_HEADER }

/** Rechnen mit Blättern ([sheet], fortlaufend im Buch) und dem, was gleichzeitig zu sehen ist (1 oder 2 Blätter). */
object Spread {
    private const val EDGE = 0.3f

    /** Tipp auf Blatt [index] von [count] nebeneinander, [x] 0..1 auf diesem Blatt: es zählt der Rand des Bildschirms. */
    fun tap(index: Int, count: Int, x: Float): TapAction {
        val onScreen = (index + x) / count
        return when {
            onScreen < EDGE -> TapAction.BACK
            onScreen > 1 - EDGE -> TapAction.FORWARD
            else -> TapAction.TOGGLE_HEADER
        }
    }

    fun pageOf(sheet: Int, perSpread: Int): Int = sheet / perSpread

    /** Gemerktes Blatt, wenn [page] aufgeschlagen ist; bleibt, solange es dort zu sehen ist (Drehen hin und zurück). */
    fun sheetAfter(sheet: Int, page: Int, perSpread: Int): Int =
        if (pageOf(sheet, perSpread) == page) sheet else page * perSpread
}
