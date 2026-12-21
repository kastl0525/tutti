package io.github.kastl0525.tutti.core

import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.sqrt

/**
 * Markierungen auf einer Seite. Koordinaten 0..1 (x über die Breite, y über die Höhe der Seite),
 * Größen und Breiten relativ zur Seitenbreite, Farben als ARGB.
 */
sealed interface Mark {
    val color: Long
}

/** Freihand-Linie mit dem Stift oder Textmarker. */
data class Stroke(override val color: Long, val width: Float, val points: List<Pair<Float, Float>>) : Mark

/** Musikzeichen, mittig auf (x, y). */
data class Stamp(val symbol: Symbol, val x: Float, val y: Float, val size: Float, override val color: Long) : Mark

/** Kurzer Text, linke obere Ecke auf (x, y); size = Schrifthöhe. */
data class Note(val text: String, val x: Float, val y: Float, val size: Float, override val color: Long) : Mark

/** Zeichen, die Musiker in Noten schreiben. [id] steht so in der Datei, [label] ist für Vorlesen und Tooltips. */
enum class Symbol(val id: String, val label: String, val dynamic: Boolean = false) {
    ATEM("atem", "Atemzeichen"),
    FERMATE("fermate", "Fermate"),
    BRILLE("brille", "Achtung (Brille)"),
    PP("pp", "pianissimo", true),
    P("p", "piano", true),
    MP("mp", "mezzopiano", true),
    MF("mf", "mezzoforte", true),
    F("f", "forte", true),
    FF("ff", "fortissimo", true),
    CRESC("cresc", "Crescendo"),
    DECRESC("decresc", "Decrescendo"),
    ;

    companion object {
        fun of(id: String): Symbol? = entries.firstOrNull { it.id == id }
    }
}

/** Strichstärken des Stifts (relativ zur Seitenbreite). */
enum class Width(val value: Float, val label: String) {
    FEIN(0.0025f, "Fein"),
    MITTEL(0.004f, "Mittel"),
    BREIT(0.007f, "Breit"),
}

/** Größen für Zeichen und Text (relativ zur Seitenbreite). */
enum class MarkSize(val stamp: Float, val note: Float, val label: String) {
    KLEIN(0.028f, 0.018f, "Klein"),
    MITTEL(0.04f, 0.024f, "Mittel"),
    GROSS(0.06f, 0.034f, "Groß"),
    ;

    companion object {
        /** Nächstliegende Größe eines gesetzten Zeichens oder Texts. */
        fun of(m: Mark): MarkSize = when (m) {
            is Stamp -> entries.minBy { kotlin.math.abs(it.stamp - m.size) }
            is Note -> entries.minBy { kotlin.math.abs(it.note - m.size) }
            is Stroke -> MITTEL
        }
    }
}

object Annotations {
    /** Stiftfarben: Rot, Blau, Grün, Schwarz. */
    val COLORS = listOf(0xFFD32F2FL, 0xFF1565C0L, 0xFF2E7D32L, 0xFF1C1C1CL)
    val COLOR_NAMES = listOf("Rot", "Blau", "Grün", "Schwarz")

    /** Textmarker: durchscheinendes Gelb, breit. */
    const val MARKER = 0x66FFD600L
    const val MARKER_WIDTH = 0.018f

    val STAMP_SIZE = MarkSize.MITTEL.stamp
    val NOTE_SIZE = MarkSize.MITTEL.note
    const val MAX_TEXT = 200

    fun isMarker(color: Long) = (color ushr 24) < 0xFF

    fun toJson(marks: List<Mark>): String {
        val arr = JSONArray()
        for (m in marks) {
            val o = when (m) {
                is Stroke -> {
                    val pts = JSONArray()
                    for ((x, y) in m.points) {
                        pts.put(round(x)); pts.put(round(y))
                    }
                    JSONObject().put("t", "stroke").put("w", round(m.width)).put("p", pts)
                }
                is Stamp -> JSONObject().put("t", "stamp").put("s", m.symbol.id)
                    .put("x", round(m.x)).put("y", round(m.y)).put("z", round(m.size))
                is Note -> JSONObject().put("t", "text").put("s", m.text)
                    .put("x", round(m.x)).put("y", round(m.y)).put("z", round(m.size))
            }
            arr.put(o.put("c", m.color))
        }
        return JSONObject().put("v", 2).put("items", arr).toString()
    }

    /** Liest Version 1 (nur Linien) und 2; Unbekanntes und Kaputtes wird übergangen. */
    fun fromJson(json: String): List<Mark> = try {
        val root = JSONObject(json)
        val arr = root.optJSONArray("items") ?: root.optJSONArray("strokes") ?: JSONArray()
        (0 until arr.length()).mapNotNull { i -> runCatching { item(arr.getJSONObject(i)) }.getOrNull() }
    } catch (e: Exception) {
        emptyList()
    }

    private fun item(o: JSONObject): Mark? {
        val color = o.getLong("c")
        return when (o.optString("t", "stroke")) {
            "stroke" -> {
                val p = o.getJSONArray("p")
                val pts = (0 until p.length() / 2).map { k -> unit(p.getDouble(2 * k)) to unit(p.getDouble(2 * k + 1)) }
                if (pts.isEmpty()) null else Stroke(color, o.getDouble("w").toFloat().coerceIn(0.0005f, 0.05f), pts)
            }
            "stamp" -> Symbol.of(o.getString("s"))?.let {
                Stamp(it, unit(o.getDouble("x")), unit(o.getDouble("y")), size(o), color)
            }
            "text" -> o.getString("s").trim().take(MAX_TEXT).takeIf(String::isNotEmpty)?.let {
                Note(it, unit(o.getDouble("x")), unit(o.getDouble("y")), size(o), color)
            }
            else -> null
        }
    }

    private fun unit(v: Double) = v.toFloat().coerceIn(0f, 1f)
    private fun size(o: JSONObject) = o.getDouble("z").toFloat().coerceIn(0.01f, 0.08f)

    /**
     * Radierer: Index der obersten Markierung bei (x, y), sonst -1.
     * [aspect] = Seitenhöhe / Seitenbreite; Abstände werden in Seitenbreiten gemessen.
     */
    fun hit(marks: List<Mark>, x: Float, y: Float, aspect: Float, tolerance: Float): Int {
        for (i in marks.indices.reversed()) {
            val hit = when (val m = marks[i]) {
                is Stroke -> m.points.zipWithNext().ifEmpty { listOf(m.points[0] to m.points[0]) }.any { (a, b) ->
                    segmentDistance(x, y * aspect, a.first, a.second * aspect, b.first, b.second * aspect) <= tolerance + m.width / 2
                }
                is Stamp -> distance(x - m.x, (y - m.y) * aspect) <= m.size * 0.7f + tolerance
                is Note -> {
                    val w = m.text.length * m.size * 0.55f
                    val dy = (y - m.y) * aspect
                    x >= m.x - tolerance && x <= m.x + w + tolerance && dy >= -tolerance && dy <= m.size * 1.2f + tolerance
                }
            }
            if (hit) return i
        }
        return -1
    }

    /** Wie [hit], aber nur Zeichen und Texte (die lassen sich verschieben und ändern). */
    fun hitMovable(marks: List<Mark>, x: Float, y: Float, aspect: Float, tolerance: Float): Int {
        for (i in marks.indices.reversed()) {
            val m = marks[i]
            if (m !is Stroke && hit(listOf(m), x, y, aspect, tolerance) == 0) return i
        }
        return -1
    }

    /** Zeichen oder Text um (dx, dy) verschoben, bleibt auf der Seite; Linien bleiben, wo sie sind. */
    fun moved(m: Mark, dx: Float, dy: Float): Mark = when (m) {
        is Stamp -> m.copy(x = (m.x + dx).coerceIn(0f, 1f), y = (m.y + dy).coerceIn(0f, 1f))
        is Note -> m.copy(x = (m.x + dx).coerceIn(0f, 1f), y = (m.y + dy).coerceIn(0f, 1f))
        is Stroke -> m
    }

    /** Zeichen oder Text in einer anderen Größe; Linien bleiben, wie sie sind. */
    fun resized(m: Mark, size: MarkSize): Mark = when (m) {
        is Stamp -> m.copy(size = size.stamp)
        is Note -> m.copy(size = size.note)
        is Stroke -> m
    }

    private fun distance(dx: Float, dy: Float) = sqrt(dx * dx + dy * dy)

    private fun segmentDistance(px: Float, py: Float, ax: Float, ay: Float, bx: Float, by: Float): Float {
        val dx = bx - ax
        val dy = by - ay
        val len2 = dx * dx + dy * dy
        val t = if (len2 == 0f) 0f else (((px - ax) * dx + (py - ay) * dy) / len2).coerceIn(0f, 1f)
        return distance(px - (ax + t * dx), py - (ay + t * dy))
    }

    private fun round(v: Float): Double = Math.round(v * 10000.0) / 10000.0
}
