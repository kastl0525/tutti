package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Test

class SpreadTest {
    @Test
    fun singlePageTurnsAtItsEdges() {
        assertEquals(TapAction.BACK, Spread.tap(0, 1, 0.1f))
        assertEquals(TapAction.TOGGLE_HEADER, Spread.tap(0, 1, 0.5f))
        assertEquals(TapAction.FORWARD, Spread.tap(0, 1, 0.9f))
    }

    @Test
    fun twoPagesTurnOnlyAtTheScreenEdges() {
        assertEquals(TapAction.BACK, Spread.tap(0, 2, 0.1f))
        assertEquals(TapAction.TOGGLE_HEADER, Spread.tap(0, 2, 0.9f)) // Falz, linke Seite
        assertEquals(TapAction.TOGGLE_HEADER, Spread.tap(1, 2, 0.1f)) // Falz, rechte Seite
        assertEquals(TapAction.FORWARD, Spread.tap(1, 2, 0.9f))
    }

    @Test
    fun rotatingKeepsTheSheet() {
        assertEquals(1, Spread.pageOf(sheet = 2, perSpread = 2)) // Seite 3 liegt quer auf Doppelseite 3/4
        assertEquals(2, Spread.sheetAfter(sheet = 2, page = 1, perSpread = 2))
        assertEquals(3, Spread.sheetAfter(sheet = 3, page = 1, perSpread = 2)) // rechte Seite bleibt gemerkt
    }

    @Test
    fun turningMovesToTheFirstSheetOfTheSpread() {
        assertEquals(4, Spread.sheetAfter(sheet = 3, page = 2, perSpread = 2))
        assertEquals(5, Spread.sheetAfter(sheet = 4, page = 5, perSpread = 1))
    }
}
