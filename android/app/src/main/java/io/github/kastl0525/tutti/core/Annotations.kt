package io.github.kastl0525.tutti.core

import org.json.JSONArray
import org.json.JSONObject

/** Eine Markierung: Linienzug in Seitenkoordinaten 0..1, Farbe als ARGB, Breite relativ zur Seitenbreite. */
data class Stroke(val color: Long, val width: Float, val points: List<Pair<Float, Float>>)

object Annotations {
    /** Farben der Stifte (Rot, Blau, Grün, Gelb als Textmarker). */
    val COLORS = listOf(0xFFD32F2FL, 0xFF1565C0L, 0xFF2E7D32L, 0x66FFD600L)

    fun toJson(strokes: List<Stroke>): String {
        val arr = JSONArray()
        for (s in strokes) {
            val pts = JSONArray()
            for ((x, y) in s.points) {
                pts.put(round(x)); pts.put(round(y))
            }
            arr.put(JSONObject().put("c", s.color).put("w", s.width.toDouble()).put("p", pts))
        }
        return JSONObject().put("v", 1).put("strokes", arr).toString()
    }

    fun fromJson(json: String): List<Stroke> = try {
        val arr = JSONObject(json).getJSONArray("strokes")
        (0 until arr.length()).mapNotNull { i ->
            val o = arr.getJSONObject(i)
            val p = o.getJSONArray("p")
            val pts = (0 until p.length() / 2).map { k ->
                p.getDouble(2 * k).toFloat().coerceIn(0f, 1f) to p.getDouble(2 * k + 1).toFloat().coerceIn(0f, 1f)
            }
            if (pts.isEmpty()) null else Stroke(o.getLong("c"), o.getDouble("w").toFloat().coerceIn(0.0005f, 0.05f), pts)
        }
    } catch (e: Exception) {
        emptyList()
    }

    private fun round(v: Float): Double = Math.round(v * 10000.0) / 10000.0
}
