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

    /** Seiten mit neuem Bild unter derselben ID (Seite im Web ersetzt): Markierungen darauf passen evtl. nicht mehr. */
    fun replacedPages(old: Manifest?, new: Manifest): Set<Int> {
        if (old == null) return emptySet()
        val before = old.pages.associate { it.id to it.hash }
        return new.pages.filter { before[it.id] != null && before[it.id] != it.hash }.map { it.id }.toSet()
    }
}
