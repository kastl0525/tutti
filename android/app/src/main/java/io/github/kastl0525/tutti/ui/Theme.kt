package io.github.kastl0525.tutti.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.kastl0525.tutti.R

/*
 * Design System „Tutti“ (web/src/styles/tokens.css, claude.ai-Artefakt): Moos, Senf, Wiese, Graphit warm,
 * Instrument Sans, Karten mit Rahmen statt Schatten, Messing-Plakette für Nummern.
 * Auf dem Tablet etwas größer als im Web: es steht auf dem Notenpult, eine Armlänge entfernt.
 */

/** Farben, die Material 3 nicht kennt (Messing, Papier, Rahmen …). */
@Immutable
data class TuttiColors(
    val bg: Color,
    val surface: Color,
    val surface2: Color,
    val text: Color,
    val muted: Color,
    val border: Color,
    val borderStrong: Color,
    val accent: Color,
    val accentText: Color,
    val accentInk: Color,
    val accentSoft: Color,
    val brass: Color,
    val brassInk: Color,
    val danger: Color,
    val dangerBg: Color,
    val paper: Color,
    val focus: Color,
)

private val LightColors = TuttiColors(
    bg = Color(0xFFF2F4EE),
    surface = Color(0xFFFFFFFF),
    surface2 = Color(0xFFF8F9F5),
    text = Color(0xFF1C2618),
    muted = Color(0xFF535E4C),
    border = Color(0xFFDDE2D6),
    borderStrong = Color(0xFF808A77),
    accent = Color(0xFF34502A),
    accentText = Color(0xFFFFFFFF),
    accentInk = Color(0xFF243A1C),
    accentSoft = Color(0xFFE5EDDE),
    brass = Color(0xFFECBD4C),
    brassInk = Color(0xFF2B2100),
    danger = Color(0xFFB42318),
    dangerBg = Color(0xFFFDECEA),
    paper = Color(0xFFFFFFFF),
    focus = Color(0xFF2563EB),
)

private val DarkColors = TuttiColors(
    bg = Color(0xFF232220),
    surface = Color(0xFF2D2C29),
    surface2 = Color(0xFF282725),
    text = Color(0xFFF0EEE9),
    muted = Color(0xFFB9B5AC),
    border = Color(0xFF403E3A),
    borderStrong = Color(0xFF7F7A71),
    accent = Color(0xFFA9C98F),
    accentText = Color(0xFF16220F),
    accentInk = Color(0xFFC4DCAE),
    accentSoft = Color(0xFF33382D),
    brass = Color(0xFFC9A54E),
    brassInk = Color(0xFF231B00),
    danger = Color(0xFFF2A097),
    dangerBg = Color(0xFF3D2826),
    paper = Color(0xFFFFFFFF),
    focus = Color(0xFF8FB2FF),
)

val LocalTutti = staticCompositionLocalOf { LightColors }

/** Kurzzugriff in Composables: `T.colors.brass`. */
object T {
    val colors: TuttiColors @Composable get() = LocalTutti.current
}

val Sans = FontFamily(
    Font(R.font.instrument_sans_regular, FontWeight.Normal),
    Font(R.font.instrument_sans_medium, FontWeight.Medium),
    Font(R.font.instrument_sans_semibold, FontWeight.SemiBold),
    Font(R.font.instrument_sans_bold, FontWeight.Bold),
)

/** Überschriften: halbfett, leicht schmal wie h1 im Web (font-stretch 92 %). */
val TitleSans = FontFamily(Font(R.font.instrument_sans_title, FontWeight.SemiBold))

/** Schriftgrößen (Web: fs-h1 32 · h2 21 · h3 17 · body 16 · ui 15 · sm 14; Tablet je etwas größer). */
object Type {
    val h1 = TextStyle(fontFamily = TitleSans, fontWeight = FontWeight.SemiBold, fontSize = 30.sp, lineHeight = 36.sp)
    val h2 = TextStyle(fontFamily = TitleSans, fontWeight = FontWeight.SemiBold, fontSize = 22.sp, lineHeight = 28.sp)
    val h3 = TextStyle(fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 18.sp, lineHeight = 24.sp)
    val body = TextStyle(fontFamily = Sans, fontSize = 17.sp, lineHeight = 25.sp)
    val ui = TextStyle(fontFamily = Sans, fontWeight = FontWeight.Medium, fontSize = 16.sp, lineHeight = 20.sp)
    val sm = TextStyle(fontFamily = Sans, fontSize = 14.sp, lineHeight = 19.sp)
}

/** Ecken: Bedienelemente 8, Karten/Panels 12, Plakette 6 (wie radius, radius-lg, radius-sm im Web). */
object Radius {
    val sm = RoundedCornerShape(6.dp)
    val md = RoundedCornerShape(8.dp)
    val lg = RoundedCornerShape(12.dp)
    val pill = RoundedCornerShape(999.dp)
}

/** 4-dp-Raster wie space-N im Web. */
object Space {
    val s1 = 4.dp
    val s2 = 8.dp
    val s3 = 12.dp
    val s4 = 16.dp
    val s5 = 20.dp
    val s6 = 24.dp
    val s8 = 32.dp
    val s10 = 40.dp
}

/** Mindesthöhe für alles Tippbare (Web: control-h 42px; am Tablet 48dp). */
val ControlH = 48.dp

@Composable
fun TuttiTheme(content: @Composable () -> Unit) {
    val dark = isSystemInDarkTheme()
    val c = if (dark) DarkColors else LightColors
    val scheme = (if (dark) darkColorScheme() else lightColorScheme()).copy(
        primary = c.accent,
        onPrimary = c.accentText,
        primaryContainer = c.accentSoft,
        onPrimaryContainer = c.accentInk,
        secondary = c.brass,
        onSecondary = c.brassInk,
        background = c.bg,
        onBackground = c.text,
        surface = c.surface,
        onSurface = c.text,
        surfaceVariant = c.surface2,
        onSurfaceVariant = c.muted,
        surfaceContainerHigh = c.surface,
        surfaceContainerHighest = c.surface,
        outline = c.borderStrong,
        outlineVariant = c.border,
        error = c.danger,
        errorContainer = c.dangerBg,
    )
    val type = Typography().run {
        copy(
            headlineLarge = Type.h1, headlineMedium = Type.h1, headlineSmall = Type.h2,
            titleLarge = Type.h2, titleMedium = Type.h3, titleSmall = Type.ui,
            bodyLarge = Type.body, bodyMedium = Type.body, bodySmall = Type.sm,
            labelLarge = Type.ui, labelMedium = Type.sm, labelSmall = Type.sm,
        )
    }
    androidx.compose.runtime.CompositionLocalProvider(LocalTutti provides c) {
        MaterialTheme(
            colorScheme = scheme,
            typography = type,
            shapes = Shapes(small = Radius.md, medium = Radius.md, large = Radius.lg, extraLarge = Radius.lg),
            content = content,
        )
    }
}
