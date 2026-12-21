package io.github.kastl0525.tutti.core

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VersionsTest {
    @Test
    fun newerOnlyWhenOfferedIsHigher() {
        assertTrue(Versions.updateAvailable("2.6.0", "2.7.0"))
        assertTrue(Versions.updateAvailable("2.9.0", "2.10.0"))
        assertFalse(Versions.updateAvailable("2.7.0", "2.7.0"))
        assertFalse(Versions.updateAvailable("2.8.0", "2.7.0"))
    }

    @Test
    fun ignoresAnythingThatIsNotAVersion() {
        assertFalse(Versions.updateAvailable("2.6.0", null))
        assertFalse(Versions.updateAvailable("2.6.0", ""))
        assertFalse(Versions.updateAvailable("0.0.0-dev", "2.7.0"))
        assertFalse(Versions.updateAvailable("2.6.0", "3.0.0; rm -rf"))
    }
}
