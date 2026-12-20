package io.github.kastl0525.tutti.core

/** Gemeinsame Regeln mit Server und PocketBook-App (docs/discovery.md, CLAUDE.md). */
object Protocol {
    const val DEFAULT_PORT = 5000
    val QUERY_PORTS = intArrayOf(5001, 47801)
    const val ANNOUNCE_PORT = 5002
    const val QUERY = "TUTTI?2"

    private val REPLY = Regex("^TUTTI!2 ([1-9][0-9]{0,4}) ([\\x21-\\x7e]{1,32})$")

    /** "TUTTI!2 <port> <name>" → (port, name); alles andere → null. */
    fun parseReply(raw: String): Pair<Int, String>? {
        val text = raw.removeSuffix("\n").removeSuffix("\r")
        val m = REPLY.matchEntire(text) ?: return null
        val port = m.groupValues[1].toInt()
        if (port !in 1..65535) return null
        return port to m.groupValues[2]
    }

    private val CATALOG_ID = Regex("^[A-Z][A-Za-z]{1,30}(_[A-Za-z0-9]{1,16}){1,3}$")
    private val CUSTOM_ID = Regex("^Eigen_[1-9][0-9]{0,8}$")

    /** Nur Katalog-IDs und "Eigen_<n>" gelangen in URLs und Dateipfade. */
    fun instrumentIdValid(id: String): Boolean =
        if (id.startsWith("Eigen_")) CUSTOM_ID.matches(id) else CATALOG_ID.matches(id)
}

data class ServerAddress(val host: String, val port: Int) {
    override fun toString() = if (port == Protocol.DEFAULT_PORT) host else "$host:$port"

    companion object {
        private val HOST = Regex("^[A-Za-z0-9.-]{1,253}$")

        /** Akzeptiert host, host:port, http://host:port/ (wie die PocketBook-App). */
        fun parse(input: String): ServerAddress? {
            var s = input.trim()
            if (s.startsWith("http://", ignoreCase = true)) s = s.substring(7)
            s = s.trimEnd('/')
            if (s.isEmpty()) return null
            val colon = s.lastIndexOf(':')
            val host: String
            val port: Int
            if (colon >= 0) {
                host = s.substring(0, colon)
                val p = s.substring(colon + 1)
                if (p.isEmpty() || p.length > 5 || !p.all { it.isDigit() } || p.startsWith("0")) return null
                port = p.toInt()
                if (port !in 1..65535) return null
            } else {
                host = s
                port = Protocol.DEFAULT_PORT
            }
            if (!HOST.matches(host) || host.startsWith(".") || host.startsWith("-")) return null
            return ServerAddress(host, port)
        }
    }
}
