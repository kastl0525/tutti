package io.github.kastl0525.tutti.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ProtocolTest {
    @Test
    fun parsesValidReplies() {
        assertEquals(5000 to "Tutti", Protocol.parseReply("TUTTI!2 5000 Tutti"))
        assertEquals(5000 to "Musikkapelle", Protocol.parseReply("TUTTI!2 5000 Musikkapelle\r\n"))
    }

    @Test
    fun rejectsEverythingElse() {
        listOf(
            "TUTTI!1 5000 Tutti", "TUTTI!2 0 Tutti", "TUTTI!2 70000 Tutti", "TUTTI!2 +500 Tutti",
            "TUTTI!2 5000", "TUTTI!2 5000 zwei worte", "TUTTI!2 05000 x", "xTUTTI!2 5000 a",
        ).forEach { assertNull(it, Protocol.parseReply(it)) }
    }

    @Test
    fun instrumentIds() {
        listOf("Horn_1", "Klarinette_Es", "Schlagwerk_Kleine_Trommel", "Eigen_1", "Eigen_123456789")
            .forEach { assertTrue(it, Protocol.instrumentIdValid(it)) }
        listOf("", "horn_1", "Horn", "Horn_1/../x", "Eigen_0", "Eigen_1234567890", "Eigen_", "Horn_1.png", "../Horn_1")
            .forEach { assertFalse(it, Protocol.instrumentIdValid(it)) }
    }

    @Test
    fun addresses() {
        assertEquals(ServerAddress("10.0.0.48", 5000), ServerAddress.parse("10.0.0.48"))
        assertEquals(ServerAddress("10.0.0.48", 5050), ServerAddress.parse(" http://10.0.0.48:5050/ "))
        assertEquals(ServerAddress("tutti-pc.local", 5000), ServerAddress.parse("tutti-pc.local"))
        listOf("", "10.0.0.48:", "10.0.0.48:0", "10.0.0.48:99999", "a b", "-x", "host:08").forEach {
            assertNull(it, ServerAddress.parse(it))
        }
        assertEquals("10.0.0.48", ServerAddress("10.0.0.48", 5000).toString())
        assertEquals("10.0.0.48:5050", ServerAddress("10.0.0.48", 5050).toString())
    }
}
