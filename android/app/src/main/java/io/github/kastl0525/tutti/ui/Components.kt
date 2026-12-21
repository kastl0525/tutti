package io.github.kastl0525.tutti.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.kastl0525.tutti.R

private val ButtonPadding = PaddingValues(horizontal = Space.s5, vertical = Space.s2)

/** Hauptaktion: Moos gefüllt. */
@Composable
fun PrimaryButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true) {
    Button(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.heightIn(min = ControlH),
        shape = Radius.md,
        contentPadding = ButtonPadding,
        colors = ButtonDefaults.buttonColors(containerColor = T.colors.accent, contentColor = T.colors.accentText),
    ) { Text(text, style = Type.ui, fontWeight = FontWeight.SemiBold) }
}

/** Nebenaktion: Rahmen, Fläche wie die Karte. */
@Composable
fun SecondaryButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true) {
    OutlinedButton(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.heightIn(min = ControlH),
        shape = Radius.md,
        contentPadding = ButtonPadding,
        border = BorderStroke(1.dp, T.colors.borderStrong),
        colors = ButtonDefaults.outlinedButtonColors(containerColor = T.colors.surface, contentColor = T.colors.text),
    ) { Text(text, style = Type.ui) }
}

/** Leise Aktion in Leisten (Zurück, Einstellungen). */
@Composable
fun QuietButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, color: Color = T.colors.accentInk) {
    TextButton(
        onClick = onClick,
        modifier = modifier.heightIn(min = ControlH),
        shape = Radius.md,
        contentPadding = PaddingValues(horizontal = Space.s3),
        colors = ButtonDefaults.textButtonColors(contentColor = color),
    ) { Text(text, style = Type.ui, fontWeight = FontWeight.SemiBold) }
}

/** Kleines Tutti-Zeichen (wie das App-Symbol) links in der Kopfzeile. */
@Composable
fun LogoBadge(size: Dp = 40.dp) {
    Box(Modifier.size(size).background(Color(0xFF34502A), Radius.md), contentAlignment = Alignment.Center) {
        Image(painterResource(R.drawable.ic_launcher_foreground), contentDescription = null, Modifier.size(size * 1.5f))
    }
}

/**
 * Kopfzeile aller Seiten außer der Notenansicht: Zurück (oder Logo), Titel, rechts Aktionen.
 * [subtitle] steht klein über dem Titel (z. B. „Konzertmappe“).
 */
@Composable
fun TopBar(
    title: String,
    onBack: (() -> Unit)? = null,
    subtitle: String = "",
    actions: @Composable RowScope.() -> Unit = {},
) {
    Column(Modifier.fillMaxWidth().background(T.colors.bg)) {
        Row(
            Modifier.fillMaxWidth().heightIn(min = 72.dp).padding(horizontal = Space.s4, vertical = Space.s2),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(Space.s3),
        ) {
            if (onBack != null) {
                BackButton(onBack)
            } else {
                LogoBadge()
            }
            Column(Modifier.weight(1f)) {
                if (subtitle.isNotEmpty()) Text(subtitle, style = Type.sm, color = T.colors.muted, maxLines = 1)
                Text(
                    title,
                    Modifier.semantics { heading() },
                    style = Type.h1,
                    color = T.colors.text,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(Space.s2), content = actions)
        }
    }
}

/** Zurück: Pfeil und Wort, überall gleich (auch in der Notenansicht, dort mit festen hellen Farben). */
@Composable
fun BackButton(onClick: () -> Unit, color: Color = T.colors.accentInk) {
    TextButton(
        onClick = onClick,
        modifier = Modifier.heightIn(min = ControlH),
        shape = Radius.md,
        contentPadding = PaddingValues(start = Space.s2, end = Space.s3),
        colors = ButtonDefaults.textButtonColors(contentColor = color),
    ) {
        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = null, Modifier.size(22.dp))
        Spacer(Modifier.size(Space.s1))
        Text("Zurück", style = Type.ui, fontWeight = FontWeight.SemiBold)
    }
}

/** Gewählte Stimme in der Kopfzeile, so hoch wie die Sync-Anzeige; Tippen wechselt die Stimme. */
@Composable
fun PartPill(label: String, onClick: () -> Unit) {
    Row(
        Modifier
            .heightIn(min = ControlH)
            .background(T.colors.accent, Radius.pill)
            .clickable(role = Role.Button, onClick = onClick)
            .semantics { contentDescription = "Stimme $label, ändern" }
            .padding(horizontal = Space.s4),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, style = Type.ui, fontWeight = FontWeight.SemiBold, color = T.colors.accentText, maxLines = 1)
    }
}

/** Karte: Fläche mit Rahmen, keine Schatten. */
@Composable
fun Card(modifier: Modifier = Modifier, onClick: (() -> Unit)? = null, padding: Dp = Space.s5, content: @Composable ColumnScope.() -> Unit) {
    val base = modifier
        .background(T.colors.surface, Radius.lg)
        .border(1.dp, T.colors.border, Radius.lg)
    Column(
        (if (onClick != null) base.clickable(role = Role.Button, onClick = onClick) else base).padding(padding),
        verticalArrangement = Arrangement.spacedBy(Space.s2),
        content = content,
    )
}

/** Messing-Plakette mit der Nummer, wie im Web und auf der Marschkarte. */
@Composable
fun Plaque(label: String, big: Boolean = false) {
    val empty = label.isEmpty()
    Box(
        Modifier
            .widthIn(min = if (big) 60.dp else 52.dp)
            .height(if (big) 44.dp else 38.dp)
            .background(if (empty) T.colors.surface2 else T.colors.brass, Radius.sm)
            .then(if (empty) Modifier.border(1.dp, T.colors.border, Radius.sm) else Modifier)
            .padding(horizontal = Space.s2),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            if (empty) "–" else label,
            color = if (empty) T.colors.muted else T.colors.brassInk,
            fontFamily = Sans,
            fontWeight = FontWeight.Bold,
            fontSize = if (big) 22.sp else 19.sp,
        )
    }
}

/** Kleines Etikett (Pille): „neu“, „markiert“, Stimme. */
@Composable
fun Chip(text: String, modifier: Modifier = Modifier, strong: Boolean = false, brass: Boolean = false) {
    val bg = when {
        brass -> T.colors.brass
        strong -> T.colors.accent
        else -> T.colors.accentSoft
    }
    val fg = when {
        brass -> T.colors.brassInk
        strong -> T.colors.accentText
        else -> T.colors.accentInk
    }
    Text(
        text,
        modifier.background(bg, Radius.pill).padding(horizontal = Space.s3, vertical = Space.s1),
        style = Type.sm,
        fontWeight = FontWeight.SemiBold,
        color = fg,
        maxLines = 1,
    )
}

/** Hinweis unter der Kopfzeile (offline, wartet auf Stimmen …), optional mit Aktion. */
@Composable
fun Notice(text: String, danger: Boolean = false, action: String? = null, onAction: () -> Unit = {}) {
    Row(
        Modifier.fillMaxWidth().padding(horizontal = Space.s6, vertical = Space.s1)
            .background(if (danger) T.colors.dangerBg else T.colors.accentSoft, Radius.md)
            .padding(start = Space.s4, end = Space.s2, top = Space.s1, bottom = Space.s1)
            .heightIn(min = ControlH),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(text, Modifier.weight(1f), style = Type.ui, color = if (danger) T.colors.danger else T.colors.accentInk)
        if (action != null) QuietButton(action, onAction, color = if (danger) T.colors.danger else T.colors.accentInk)
    }
}

/** Leerer Zustand: was ist, was hilft. */
@Composable
fun EmptyState(title: String, text: String, action: String?, onAction: () -> Unit = {}) {
    Column(
        Modifier.fillMaxSize().padding(Space.s10),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(title, style = Type.h2, color = T.colors.text, textAlign = TextAlign.Center)
        Spacer(Modifier.height(Space.s2))
        Text(text, Modifier.widthIn(max = 520.dp), style = Type.body, color = T.colors.muted, textAlign = TextAlign.Center)
        if (action != null) {
            Spacer(Modifier.height(Space.s6))
            PrimaryButton(action, onAction)
        }
    }
}

/** Abschnitt in den Einstellungen: Überschrift + Karte. */
@Composable
fun Section(title: String, content: @Composable ColumnScope.() -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(Space.s2)) {
        Text(title, Modifier.semantics { heading() }, style = Type.h3, color = T.colors.text)
        Card(Modifier.fillMaxWidth(), content = content)
    }
}

/** Umschalter mit 2–3 Möglichkeiten (Marschbücher | Konzertmappen). */
@Composable
fun <K> Segmented(options: List<Pair<K, String>>, selected: K, onSelect: (K) -> Unit, modifier: Modifier = Modifier) {
    Row(
        modifier.background(T.colors.surface2, Radius.md).border(1.dp, T.colors.border, Radius.md).padding(Space.s1),
        horizontalArrangement = Arrangement.spacedBy(Space.s1),
    ) {
        for ((key, label) in options) {
            val on = key == selected
            Box(
                Modifier
                    .heightIn(min = 40.dp)
                    .background(if (on) T.colors.surface else Color.Transparent, Radius.sm)
                    .then(if (on) Modifier.border(1.dp, T.colors.borderStrong, Radius.sm) else Modifier)
                    .selectable(selected = on, role = Role.Tab) { onSelect(key) }
                    .padding(horizontal = Space.s5),
                contentAlignment = Alignment.Center,
            ) {
                Text(label, style = Type.ui, fontWeight = if (on) FontWeight.SemiBold else FontWeight.Medium, color = if (on) T.colors.text else T.colors.muted)
            }
        }
    }
}

/** Zustand des Synchronisierens in der Kopfzeile; Tippen synchronisiert jetzt. */
@Composable
fun SyncPill(state: QuietSync, onClick: () -> Unit) {
    val (text, warn) = when (state) {
        QuietSync.Running -> "Synchronisiert …" to false
        is QuietSync.Ok -> state.label to false
        QuietSync.Offline -> "Offline" to true
        QuietSync.Idle -> "Jetzt synchronisieren" to false
    }
    Row(
        Modifier
            .heightIn(min = ControlH)
            .background(if (warn) T.colors.dangerBg else T.colors.surface, Radius.pill)
            .border(1.dp, if (warn) T.colors.danger else T.colors.border, Radius.pill)
            .clickable(role = Role.Button, onClick = onClick)
            .semantics { contentDescription = "$text. Jetzt synchronisieren" }
            .padding(horizontal = Space.s4),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(Space.s2),
    ) {
        if (state == QuietSync.Running) {
            CircularProgressIndicator(Modifier.size(16.dp), color = T.colors.accent, strokeWidth = 2.dp)
        } else {
            Box(Modifier.size(8.dp).background(if (warn) T.colors.danger else T.colors.accent, CircleShape))
        }
        Text(text, style = Type.sm, fontWeight = FontWeight.SemiBold, color = if (warn) T.colors.danger else T.colors.text)
    }
}
