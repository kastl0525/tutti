package io.github.kastl0525.tutti.core

/** App-Versionen (x.y.z) vergleichen; alles andere zählt nicht als Version. */
object Versions {
    private val SEMVER = Regex("""^(\d{1,4})\.(\d{1,4})\.(\d{1,4})$""")

    private fun parts(v: String?): List<Int>? = v?.let { SEMVER.matchEntire(it) }?.groupValues?.drop(1)?.map(String::toInt)

    /** true, wenn der Server eine neuere App anbietet als die installierte. */
    fun updateAvailable(own: String, offered: String?): Boolean {
        val a = parts(own) ?: return false
        val b = parts(offered) ?: return false
        for (i in 0..2) if (a[i] != b[i]) return b[i] > a[i]
        return false
    }
}
