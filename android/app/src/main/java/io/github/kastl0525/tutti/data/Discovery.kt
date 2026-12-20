package io.github.kastl0525.tutti.data

import android.content.Context
import android.net.wifi.WifiManager
import io.github.kastl0525.tutti.core.Protocol
import io.github.kastl0525.tutti.core.ServerAddress
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.SocketTimeoutException

/** Sucht Tutti-Server im WLAN (docs/discovery.md): Anfrage an 5001/47801, Ankündigungen auf 5002. */
class Discovery(private val context: Context) {
    data class Found(val address: ServerAddress, val name: String)

    fun search(saved: ServerAddress?, totalMs: Long = 3000, settleMs: Long = 700, max: Int = 4): List<Found> {
        val wifi = context.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        val lock = wifi.createMulticastLock("tutti-discovery").apply { setReferenceCounted(false) }
        val found = LinkedHashMap<String, Found>()
        lock.acquire()
        val query = DatagramSocket().apply { broadcast = true; soTimeout = 100 }
        val announce = try {
            DatagramSocket(null).apply {
                reuseAddress = true
                bind(InetSocketAddress(Protocol.ANNOUNCE_PORT))
                soTimeout = 100
            }
        } catch (e: Exception) {
            null
        }
        try {
            val start = System.currentTimeMillis()
            var firstHit = 0L
            var lastSend = 0L
            val buf = ByteArray(128)
            while (true) {
                val now = System.currentTimeMillis()
                if (now - start > totalMs || (firstHit > 0 && now - firstHit > settleMs) || found.size >= max) break
                if (now - lastSend >= 1000) {
                    send(query, saved)
                    lastSend = now
                }
                for (s in listOfNotNull(query, announce)) {
                    val p = DatagramPacket(buf, buf.size)
                    try {
                        s.receive(p)
                    } catch (e: SocketTimeoutException) {
                        continue
                    }
                    val reply = Protocol.parseReply(String(p.data, 0, p.length, Charsets.US_ASCII)) ?: continue
                    val host = p.address.hostAddress ?: continue
                    val key = "$host:${reply.first}"
                    if (key !in found) {
                        found[key] = Found(ServerAddress(host, reply.first), reply.second)
                        if (firstHit == 0L) firstHit = System.currentTimeMillis()
                    }
                }
            }
        } finally {
            query.close()
            announce?.close()
            lock.release()
        }
        return found.values.toList()
    }

    private fun send(s: DatagramSocket, saved: ServerAddress?) {
        val data = Protocol.QUERY.toByteArray(Charsets.US_ASCII)
        val targets = mutableListOf(InetAddress.getByName("255.255.255.255"))
        saved?.let { runCatching { InetAddress.getByName(it.host) }.getOrNull()?.let(targets::add) }
        for (t in targets) for (port in Protocol.QUERY_PORTS) {
            runCatching { s.send(DatagramPacket(data, data.size, t, port)) }
        }
    }
}
