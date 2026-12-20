package io.github.kastl0525.tutti.core

/**
 * Was ein Sync tun muss: fehlende oder geänderte Seiten laden, nicht mehr gelistete löschen.
 * [localFiles]: Seiten-IDs, deren Datei auf dem Gerät liegt; [previous]: zuletzt gültiges Manifest.
 */
data class SyncPlan(val download: List<PageRef>, val remove: List<Int>, val unchanged: Int) {
    companion object {
        fun build(remote: Manifest, previous: Manifest?, localFiles: Set<Int>): SyncPlan {
            val download = mutableListOf<PageRef>()
            var unchanged = 0
            val seen = HashSet<Int>()
            for (p in remote.pages) {
                if (!seen.add(p.id)) continue
                if (p.id in localFiles && previous?.hashOf(p.id) == p.hash) unchanged++ else download += p
            }
            val remove = localFiles.filter { it !in seen }.sorted()
            return SyncPlan(download, remove, unchanged)
        }
    }
}
