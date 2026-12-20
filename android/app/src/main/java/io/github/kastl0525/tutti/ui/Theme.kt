package io.github.kastl0525.tutti.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// Farben aus dem Design System (web/src/styles/tokens.css): Moos, Senf, Wiese, Graphit warm.
object Tutti {
    val Moos = Color(0xFF34502A)
    val MoosInk = Color(0xFF243A1C)
    val MoosSoft = Color(0xFFE5EDDE)
    val Brass = Color(0xFFECBD4C)
    val BrassInk = Color(0xFF2B2100)
    val Wiese = Color(0xFFF2F4EE)
    val Text = Color(0xFF1C2618)
    val Muted = Color(0xFF535E4C)
    val Danger = Color(0xFFB42318)
}

private val Light = lightColorScheme(
    primary = Tutti.Moos,
    onPrimary = Color.White,
    primaryContainer = Tutti.MoosSoft,
    onPrimaryContainer = Tutti.MoosInk,
    secondary = Tutti.Brass,
    onSecondary = Tutti.BrassInk,
    background = Tutti.Wiese,
    onBackground = Tutti.Text,
    surface = Color.White,
    onSurface = Tutti.Text,
    surfaceVariant = Color(0xFFE7EBE1),
    onSurfaceVariant = Tutti.Muted,
    outline = Color(0xFF808A77),
    outlineVariant = Color(0xFFDDE2D6),
    error = Tutti.Danger,
)

private val Dark = darkColorScheme(
    primary = Color(0xFFA9C98F),
    onPrimary = Color(0xFF16220F),
    primaryContainer = Color(0xFF33382D),
    onPrimaryContainer = Color(0xFFC4DCAE),
    secondary = Color(0xFFC9A54E),
    onSecondary = Color(0xFF231B00),
    background = Color(0xFF232220),
    onBackground = Color(0xFFF0EEE9),
    surface = Color(0xFF2D2C29),
    onSurface = Color(0xFFF0EEE9),
    surfaceVariant = Color(0xFF1C1B19),
    onSurfaceVariant = Color(0xFFB9B5AC),
    outline = Color(0xFF7F7A71),
    outlineVariant = Color(0xFF403E3A),
    error = Color(0xFFF2A097),
)

@Composable
fun TuttiTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) Dark else Light, content = content)
}
