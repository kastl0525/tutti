package io.github.kastl0525.tutti.core

/** Was sich beim Synchronisieren geändert hat. */
object Changes {
    /** Stücke/Märsche mit neuen oder geänderten Seiten. Beim ersten Synchronisieren ist nichts „neu“. */
    fun newPieces(old: Manifest?, new: Manifest): Set<Int> {
        if (old == null) return emptySet()
        val known = old.pages.map { it.id to it.hash }.toSet()
        return new.books.flatMap { it.pieces }
            .filter { p -> p.pages.any { (it.id to it.hash) !in known } }
            .map { it.id }
            .toSet()
    }
}
