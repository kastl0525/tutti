package io.github.kastl0525.tutti.ui

import android.content.res.Configuration
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.calculateCentroid
import androidx.compose.foundation.gestures.calculatePan
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import io.github.kastl0525.tutti.core.MarkSize
import androidx.compose.ui.unit.sp
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke as DrawStroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import io.github.kastl0525.tutti.core.Annotations
import io.github.kastl0525.tutti.core.BookKind
import io.github.kastl0525.tutti.core.Mark
import io.github.kastl0525.tutti.core.Note
import io.github.kastl0525.tutti.core.Piece
import io.github.kastl0525.tutti.core.Spread
import io.github.kastl0525.tutti.core.Stamp
import io.github.kastl0525.tutti.core.Stroke
import io.github.kastl0525.tutti.core.Symbol
import io.github.kastl0525.tutti.core.TapAction
import io.github.kastl0525.tutti.core.Width
import io.github.kastl0525.tutti.core.Zoom
import kotlinx.coroutines.launch

/** Eine Seite im Buch, mit dem Stück, zu dem sie gehört. */
private data class Sheet(val piece: Piece, val pageId: Int, val number: Int)

/** Werkzeuge beim Markieren. */
private enum class Tool(val label: String) {
    PEN("Stift"),
    MARKER("Textmarker"),
    ERASER("Radierer"),
    SYMBOL("Zeichen"),
    TEXT("Text"),
}

/** Wo ein Text hin soll (wartet auf die Eingabe im Dialog). */
private data class TextAt(val pageId: Int, val x: Float, val y: Float, val edit: Int = -1, val text: String = "")

// Notenpapier und Kopfzeile der Notenansicht: immer hell, auch im Dunkelmodus (Noten sind schwarz auf weiß).
private val Paper = Color.White
private val Ink = Color(0xFF1C2618)
private val InkMuted = Color(0xFF535E4C)
private val Line = Color(0xFFDDE2D6)

/**
 * Notenansicht: Blättern durch das ganze Buch (Wischen, Tippen am Rand, Pedal/Tastatur),
 * Vergrößern mit zwei Fingern, Markieren mit Stift, Textmarker, Zeichen und Text.
 */
@Composable
fun ScoreScreen(vm: AppViewModel, bookId: Int, pieceId: Int) {
    val book = vm.book(bookId) ?: return
    val sheets = remember(book) {
        book.pieces.flatMap { p -> p.pages.mapIndexed { i, pg -> Sheet(p, pg.id, i + 1) } }
    }
    if (sheets.isEmpty()) return
    val landscape = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE
    // Konzertseiten sind A4 hoch: quer gehalten zwei nebeneinander, wie ein aufgeschlagenes Heft.
    val perSpread = if (landscape && book.kind == BookKind.KONZERT) 2 else 1
    val spreads = remember(sheets, perSpread) { sheets.chunked(perSpread) }
    val startSheet = sheets.indexOfFirst { it.piece.id == pieceId }.coerceAtLeast(0)
    // Aufgeschlagenes Blatt; beim Drehen ändert sich perSpread, die Noten bleiben dieselben.
    var sheet by rememberSaveable(bookId, pieceId) { mutableStateOf(startSheet) }
    val pager = key(perSpread) {
        rememberPagerState(initialPage = Spread.pageOf(sheet, perSpread)) { spreads.size }
    }
    val scope = rememberCoroutineScope()
    var editing by remember { mutableStateOf(false) }
    var tool by remember { mutableStateOf(Tool.PEN) }
    var color by remember { mutableStateOf(Annotations.COLORS[0]) }
    var width by remember { mutableStateOf(Width.MITTEL) }
    var symbol by remember { mutableStateOf(Symbol.ATEM) }
    var markSize by remember { mutableStateOf(MarkSize.MITTEL) }
    // Gewähltes Zeichen/Text (Seite, Index): die Größe-Knöpfe ändern dann dieses
    var selected by remember { mutableStateOf<Pair<Int, Int>?>(null) }
    var chrome by remember { mutableStateOf(true) }
    var zoom by remember { mutableStateOf(Zoom()) }
    var textAt by remember { mutableStateOf<TextAt?>(null) }
    val focus = remember { FocusRequester() }
    // Rückgängig: je Schritt die Seite und ihre Markierungen davor
    val undo = remember { mutableStateListOf<Pair<Int, List<Mark>>>() }
    // Markierungen je Seite: Cache ohne Snapshot-Schreiben beim Zeichnen; version löst Neuzeichnen aus.
    val cache = remember { HashMap<Int, List<Mark>>() }
    var version by remember { mutableStateOf(0) }

    LaunchedEffect(pager) {
        snapshotFlow { pager.currentPage }.collect {
            sheet = Spread.sheetAfter(sheet, it, perSpread)
            zoom = Zoom()
            selected = null
        }
    }
    // Bildschirm bleibt an, solange Noten offen sind.
    val view = LocalView.current
    DisposableEffect(Unit) {
        view.keepScreenOn = true
        onDispose { view.keepScreenOn = false }
    }

    fun marksOf(id: Int): List<Mark> {
        version // lesen = abonnieren
        return cache.getOrPut(id) { vm.marks(id) }
    }
    fun setMarks(id: Int, list: List<Mark>, record: Boolean = true) {
        if (record) {
            undo.add(id to marksOf(id))
            if (undo.size > 200) undo.removeAt(0)
        }
        cache[id] = list
        version++
        vm.saveMarks(id, list)
    }
    fun go(delta: Int) = scope.launch {
        val target = (pager.currentPage + delta).coerceIn(0, spreads.lastIndex)
        pager.animateScrollToPage(target)
    }

    LaunchedEffect(Unit) { focus.requestFocus() }

    // Kopfzeile: das gemerkte Blatt, sonst hieße ein Stück, das rechts beginnt, wie das vorige daneben
    val current = sheets.getOrNull(Spread.sheetAfter(sheet, pager.currentPage, perSpread)) ?: sheets[0]
    Column(
        Modifier.fillMaxSize()
            .background(Paper)
            .focusRequester(focus)
            .focusable()
            .onPreviewKeyEvent { e ->
                if (e.type != KeyEventType.KeyDown) return@onPreviewKeyEvent false
                when (e.key) {
                    Key.PageDown, Key.DirectionRight, Key.DirectionDown, Key.Spacebar, Key.Enter -> { go(1); true }
                    Key.PageUp, Key.DirectionLeft, Key.DirectionUp -> { go(-1); true }
                    else -> false
                }
            },
    ) {
        if (chrome || editing) {
            Row(
                Modifier.fillMaxWidth().background(Paper).safeDrawingPadding().heightIn(min = 64.dp).padding(horizontal = Space.s3),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(Space.s3),
            ) {
                BackButton(vm::back, color = Color(0xFF243A1C))
                Plaque(current.piece.label)
                Text(
                    current.piece.name,
                    Modifier.weight(1f),
                    style = Type.h2,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    color = Ink,
                )
                Text("Seite ${current.number} von ${current.piece.pages.size}", style = Type.ui, color = InkMuted)
                if (zoom.zoomed) QuietButton("100 %", { zoom = Zoom() }, color = Color(0xFF243A1C))
                if (!editing) {
                    Row(
                        Modifier.heightIn(min = ControlH)
                            .border(1.dp, Color(0xFF808A77), Radius.md)
                            .clickable(role = Role.Button) { editing = true; chrome = true }
                            .padding(horizontal = Space.s4),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(Space.s2),
                    ) {
                        Icon(Icons.Filled.Edit, contentDescription = null, tint = Ink, modifier = Modifier.size(20.dp))
                        Text("Markieren", style = Type.ui, color = Ink)
                    }
                }
            }
            HorizontalDivider(color = Line)
        }
        if (vm.marksUnsaved) {
            Notice("Markierungen nicht gespeichert. Speicher auf dem Tablet freigeben.", danger = true, action = "Erneut versuchen", onAction = vm::retryMarks)
        }
        // Noten dieser Seite wurden im Web ersetzt: die Markierungen stammen von der alten Fassung
        val toCheck = spreads.getOrNull(pager.currentPage).orEmpty().filter { it.pageId in vm.marksToCheck && marksOf(it.pageId).isNotEmpty() }
        if (toCheck.isNotEmpty()) {
            Row(
                Modifier.fillMaxWidth().background(Color(0xFFFFF4D6)).padding(start = Space.s4, end = Space.s2).heightIn(min = ControlH),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    "Noten dieser Seite wurden ersetzt. Markierungen prüfen: sie stammen von der alten Fassung.",
                    Modifier.weight(1f),
                    style = Type.ui,
                    color = Color(0xFF2B2100),
                )
                QuietButton("Erledigt", { toCheck.forEach { vm.marksChecked(it.pageId) } }, color = Color(0xFF2B2100))
            }
        }
        Box(Modifier.weight(1f).fillMaxWidth().clipToBounds()) {
            HorizontalPager(
                state = pager,
                modifier = Modifier.fillMaxSize(),
                userScrollEnabled = !editing && !zoom.zoomed,
                beyondViewportPageCount = 1,
                key = { spreads[it].first().pageId },
            ) { index ->
                val active = index == pager.currentPage
                BoxWithConstraints(
                    Modifier.fillMaxSize()
                        .clipToBounds() // vergrößerte Seite nicht über die Kopfzeile zeichnen
                        .then(
                            if (active) {
                                Modifier.pointerInput(editing) {
                                    zoomGestures(
                                        canPanWithOneFinger = { !editing && zoom.zoomed },
                                        onTransform = { f, c, pan -> zoom = zoom.transform(f, c.x, c.y, pan.x, pan.y, size.width.toFloat(), size.height.toFloat()) },
                                        onPan = { d -> zoom = zoom.pan(d.x, d.y, size.width.toFloat(), size.height.toFloat()) },
                                    )
                                }
                            } else {
                                Modifier
                            },
                        ),
                ) {
                    // Die Leiste macht die Seite niedriger: Verschiebung an die neue Größe anpassen
                    val z = if (active) zoom.clamped(constraints.maxWidth.toFloat(), constraints.maxHeight.toFloat()) else Zoom()
                    Row(
                        Modifier.fillMaxSize().graphicsLayer {
                            transformOrigin = TransformOrigin(0f, 0f)
                            scaleX = z.scale
                            scaleY = z.scale
                            translationX = z.x
                            translationY = z.y
                        },
                    ) {
                        spreads[index].forEachIndexed { side, sh ->
                            PageView(
                                vm = vm,
                                pageId = sh.pageId,
                                marks = marksOf(sh.pageId),
                                editing = editing,
                                tool = tool,
                                color = color,
                                width = width,
                                symbol = symbol,
                                markSize = markSize,
                                selectedIndex = selected?.takeIf { it.first == sh.pageId }?.second ?: -1,
                                onSelect = { i ->
                                    selected = if (i >= 0) sh.pageId to i else null
                                    marksOf(sh.pageId).getOrNull(i)?.let { markSize = MarkSize.of(it) }
                                },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                                onChange = { list -> setMarks(sh.pageId, list) },
                                onText = { x, y -> textAt = TextAt(sh.pageId, x, y) },
                                onEditText = { i ->
                                    selected = sh.pageId to i
                                    (marksOf(sh.pageId).getOrNull(i) as? Note)?.let { n -> textAt = TextAt(sh.pageId, n.x, n.y, i, n.text) }
                                },
                                onTap = { x ->
                                    if (zoom.zoomed) {
                                        chrome = !chrome
                                    } else {
                                        when (Spread.tap(side, spreads[index].size, x)) {
                                            TapAction.BACK -> go(-1)
                                            TapAction.FORWARD -> go(1)
                                            TapAction.TOGGLE_HEADER -> chrome = !chrome
                                        }
                                    }
                                },
                                description = "${sh.piece.name}, Seite ${sh.number}",
                            )
                        }
                    }
                }
            }
        }
        // Unter der Seite, nicht darüber: sonst wäre die letzte Notenzeile verdeckt
        if (editing) {
            ToolPalette(
                tool = tool,
                onTool = { tool = it; selected = null },
                color = color,
                onColor = { color = it },
                width = width,
                onWidth = { width = it },
                symbol = symbol,
                onSymbol = { symbol = it; selected = null },
                markSize = markSize,
                onMarkSize = { z ->
                    markSize = z
                    selected?.let { (pid, i) ->
                        val list = marksOf(pid)
                        list.getOrNull(i)?.let { m -> setMarks(pid, list.toMutableList().also { it[i] = Annotations.resized(m, z) }) }
                    }
                },
                hasSelection = selected != null,
                canUndo = undo.isNotEmpty(),
                onUndo = {
                    val (id, before) = undo.removeLastOrNull() ?: return@ToolPalette
                    selected = null
                    setMarks(id, before, record = false)
                },
                onDone = { editing = false; selected = null },
                modifier = Modifier.align(Alignment.CenterHorizontally).padding(bottom = Space.s3, start = Space.s4, end = Space.s4),
            )
        }
    }

    textAt?.let { at ->
        TextDialog(
            initial = at.text,
            editing = at.edit >= 0,
            onDismiss = { textAt = null },
            onAdd = { text ->
                val list = marksOf(at.pageId)
                val old = list.getOrNull(at.edit) as? Note
                setMarks(
                    at.pageId,
                    if (old != null) list.toMutableList().also { it[at.edit] = old.copy(text = text) }
                    else list + Note(text, at.x, at.y, markSize.note, color),
                )
                textAt = null
            },
            onDelete = {
                val list = marksOf(at.pageId)
                if (at.edit in list.indices) setMarks(at.pageId, list.filterIndexed { k, _ -> k != at.edit })
                selected = null
                textAt = null
            },
        )
    }
}

/**
 * Zwei Finger vergrößern und verschieben (vor den Seiten, damit kein Strich entsteht);
 * vergrößert und ohne Markieren verschiebt auch ein Finger.
 */
private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.zoomGestures(
    canPanWithOneFinger: () -> Boolean,
    onTransform: (Float, Offset, Offset) -> Unit,
    onPan: (Offset) -> Unit,
) {
    awaitEachGesture {
        awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
        var moved = 0f
        var panning = false
        do {
            val event = awaitPointerEvent(PointerEventPass.Initial)
            val pressed = event.changes.count { it.pressed }
            if (pressed >= 2) {
                onTransform(event.calculateZoom(), event.calculateCentroid(useCurrent = true), event.calculatePan())
                event.changes.forEach { it.consume() }
            } else if (pressed == 1 && canPanWithOneFinger()) {
                val ch = event.changes.first { it.pressed }
                val d = ch.position - ch.previousPosition
                moved += d.getDistance()
                if (moved > viewConfiguration.touchSlop) panning = true
                if (panning) {
                    onPan(d)
                    ch.consume()
                }
            }
        } while (event.changes.any { it.pressed })
    }
}

@Composable
private fun ToolPalette(
    tool: Tool,
    onTool: (Tool) -> Unit,
    color: Long,
    onColor: (Long) -> Unit,
    width: Width,
    onWidth: (Width) -> Unit,
    symbol: Symbol,
    onSymbol: (Symbol) -> Unit,
    markSize: MarkSize,
    onMarkSize: (MarkSize) -> Unit,
    hasSelection: Boolean,
    canUndo: Boolean,
    onUndo: () -> Unit,
    onDone: () -> Unit,
    modifier: Modifier,
) {
    val measurer = rememberTextMeasurer()
    val compact = LocalConfiguration.current.screenWidthDp < 640 // 8-Zoll-Tablet hochkant
    // Feste Breite und feste Zeilenhöhen: die Leiste springt nicht, wenn das Werkzeug wechselt.
    Column(
        modifier
            .widthIn(max = 1040.dp) // vor fillMaxWidth, sonst wirkungslos; alle Musikzeichen passen hinein
            .fillMaxWidth()
            .background(Paper, Radius.lg)
            .border(1.dp, Line, Radius.lg)
            .padding(Space.s2),
        verticalArrangement = Arrangement.spacedBy(Space.s1),
    ) {
        Row(
            Modifier.fillMaxWidth().height(ControlH),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(Space.s1),
        ) {
            // Auf schmalen Tablets scrollen die Werkzeuge; Rückgängig und Fertig bleiben immer sichtbar
            Row(
                Modifier.weight(1f).horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(Space.s1),
            ) {
                Tool.entries.forEach { t -> ToolButton(t.label, t == tool, compact = compact) { onTool(t) } }
            }
            ToolButton(if (compact) "↺" else "Rückgängig", selected = false, enabled = canUndo, description = "Rückgängig", onClick = onUndo)
            Box(
                Modifier.heightIn(min = ControlH)
                    .background(Color(0xFF34502A), Radius.md)
                    .clickable(role = Role.Button, onClick = onDone)
                    .padding(horizontal = Space.s5),
                contentAlignment = Alignment.Center,
            ) { Text("Fertig", style = Type.ui, fontWeight = FontWeight.SemiBold, color = Color.White) }
        }
        HorizontalDivider(color = Line)
        Row(
            Modifier.fillMaxWidth().height(ControlH).horizontalScroll(rememberScrollState()),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(Space.s1),
        ) {
            when (tool) {
                Tool.MARKER -> OptionHint("Gelb, breit. Mit einem Finger markieren, mit zwei vergrößern.")
                Tool.ERASER -> OptionHint("Über eine Markierung wischen oder tippen.")
                else -> {
                    ColorChoice(color, onColor)
                    Divider()
                    if (tool == Tool.PEN) {
                        Width.entries.forEach { w ->
                            val on = w == width
                            Box(
                                Modifier.size(ControlH)
                                    .background(if (on) Color(0xFFE5EDDE) else Color.Transparent, Radius.md)
                                    .selectable(selected = on, role = Role.RadioButton) { onWidth(w) }
                                    .semantics { contentDescription = "Strich ${w.label}" },
                                contentAlignment = Alignment.Center,
                            ) {
                                Box(Modifier.width(24.dp).height((w.value * 900).dp.coerceAtLeast(2.dp)).background(Ink, Radius.pill))
                            }
                        }
                    } else {
                        MarkSize.entries.forEach { z ->
                            val on = z == markSize
                            Box(
                                Modifier.size(ControlH)
                                    .background(if (on) Color(0xFFE5EDDE) else Color.Transparent, Radius.md)
                                    .border(if (on) 2.dp else 0.dp, if (on) Color(0xFF34502A) else Color.Transparent, Radius.md)
                                    .selectable(selected = on, role = Role.RadioButton) { onMarkSize(z) }
                                    .semantics { contentDescription = "Größe ${z.label}" + if (hasSelection) ", für das gewählte" else "" },
                                contentAlignment = Alignment.Center,
                            ) {
                                Text(
                                    "A",
                                    fontFamily = Sans,
                                    fontWeight = FontWeight.SemiBold,
                                    color = Ink,
                                    fontSize = when (z) {
                                        MarkSize.KLEIN -> 13.sp
                                        MarkSize.MITTEL -> 18.sp
                                        MarkSize.GROSS -> 25.sp
                                    },
                                )
                            }
                        }
                        if (tool == Tool.SYMBOL) {
                            Divider()
                            Symbol.entries.forEach { sym ->
                                val on = sym == symbol
                                Box(
                                    Modifier.size(52.dp, ControlH)
                                        .background(if (on) Color(0xFFE5EDDE) else Color.Transparent, Radius.md)
                                        .border(if (on) 2.dp else 0.dp, if (on) Color(0xFF34502A) else Color.Transparent, Radius.md)
                                        .selectable(selected = on, role = Role.RadioButton) { onSymbol(sym) }
                                        .semantics { contentDescription = sym.label },
                                ) {
                                    Canvas(Modifier.fillMaxSize()) {
                                        drawSymbol(sym, center, size.height * 0.6f, Ink, measurer, this)
                                    }
                                }
                            }
                        } else {
                            OptionHint(if (hasSelection) "Größe gilt für den gewählten Text." else "Tippen setzt Text, Tippen auf Text ändert ihn.")
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ColorChoice(color: Long, onColor: (Long) -> Unit) {
    Annotations.COLORS.forEachIndexed { i, c ->
        val on = c == color
        Box(
            Modifier.size(ControlH)
                .selectable(selected = on, role = Role.RadioButton) { onColor(c) }
                .semantics { contentDescription = "Farbe ${Annotations.COLOR_NAMES[i]}" }
                .padding(6.dp)
                .border(if (on) 3.dp else 1.dp, if (on) Color(0xFF34502A) else Color(0xFF808A77), CircleShape)
                .padding(5.dp)
                .background(Color(c.toInt()), CircleShape),
        )
    }
}

@Composable
private fun OptionHint(text: String) {
    Text(text, Modifier.padding(horizontal = Space.s2), style = Type.sm, color = InkMuted, maxLines = 1)
}

@Composable
private fun Divider() {
    Box(Modifier.padding(horizontal = Space.s1).width(1.dp).height(32.dp).background(Line))
}

@Composable
private fun ToolButton(
    label: String,
    selected: Boolean,
    enabled: Boolean = true,
    compact: Boolean = false,
    description: String = label,
    onClick: () -> Unit,
) {
    Box(
        Modifier.heightIn(min = ControlH).widthIn(min = ControlH)
            .background(if (selected) Color(0xFF34502A) else Color.Transparent, Radius.md)
            .selectable(selected = selected, enabled = enabled, role = Role.Tab, onClick = onClick)
            .semantics { if (description != label) contentDescription = description }
            .padding(horizontal = if (compact) Space.s2 else Space.s3),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            label,
            style = Type.ui,
            fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
            color = when {
                selected -> Color.White
                enabled -> Ink
                else -> Color(0xFF9AA391)
            },
        )
    }
}

@Composable
private fun TextDialog(initial: String, editing: Boolean, onDismiss: () -> Unit, onAdd: (String) -> Unit, onDelete: () -> Unit) {
    var text by remember { mutableStateOf(initial) }
    val focus = remember { FocusRequester() }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Text", style = Type.h2) },
        text = {
            OutlinedTextField(
                value = text,
                onValueChange = { text = it.take(Annotations.MAX_TEXT) },
                modifier = Modifier.fillMaxWidth().focusRequester(focus),
                textStyle = Type.body,
                placeholder = { Text("z. B. „Wiederholung nur 1×“") },
                shape = Radius.md,
            )
            LaunchedEffect(Unit) { focus.requestFocus() }
        },
        confirmButton = {
            PrimaryButton(if (editing) "Übernehmen" else "Hinzufügen", { if (text.isNotBlank()) onAdd(text.trim()) }, enabled = text.isNotBlank())
        },
        dismissButton = {
            Row {
                if (editing) TextButton(onClick = onDelete) { Text("Löschen", style = Type.ui, color = Color(0xFFB42318)) }
                TextButton(onClick = onDismiss) { Text("Abbrechen", style = Type.ui) }
            }
        },
        shape = Radius.lg,
    )
}

/** Rechteck, in dem ein Bild mit ContentScale.Fit in einem Kasten liegt. */
private fun fitRect(boxW: Float, boxH: Float, imgW: Int, imgH: Int): Rect {
    val scale = minOf(boxW / imgW, boxH / imgH)
    val w = imgW * scale
    val h = imgH * scale
    return Rect(Offset((boxW - w) / 2, (boxH - h) / 2), Size(w, h))
}

@Composable
private fun PageView(
    vm: AppViewModel,
    pageId: Int,
    marks: List<Mark>,
    editing: Boolean,
    tool: Tool,
    color: Long,
    width: Width,
    symbol: Symbol,
    markSize: MarkSize,
    selectedIndex: Int,
    onSelect: (Int) -> Unit,
    modifier: Modifier,
    onChange: (List<Mark>) -> Unit,
    onText: (Float, Float) -> Unit,
    onEditText: (Int) -> Unit,
    onTap: (Float) -> Unit,
    description: String,
) {
    BoxWithConstraints(modifier.background(Paper)) {
        val density = LocalDensity.current
        val wPx = with(density) { maxWidth.toPx() }
        val hPx = with(density) { maxHeight.toPx() }
        var bmp by remember(pageId) { mutableStateOf<ImageBitmap?>(null) }
        var missing by remember(pageId) { mutableStateOf(false) }
        // Größer laden, damit vergrößerte Noten scharf bleiben
        LaunchedEffect(pageId, wPx.toInt(), hPx.toInt()) {
            vm.image(pageId, (wPx * 2).toInt().coerceAtLeast(1), (hPx * 2).toInt().coerceAtLeast(1)) {
                bmp = it
                missing = it == null
            }
        }
        val image = bmp
        if (image == null) {
            if (missing) {
                Text("Seite fehlt. Jetzt synchronisieren.", Modifier.align(Alignment.Center), style = Type.body, color = InkMuted)
            }
            return@BoxWithConstraints
        }
        val rect = fitRect(wPx, hPx, image.width, image.height)
        val aspect = rect.height / rect.width
        Image(image, contentDescription = description, modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Fit)
        val measurer = rememberTextMeasurer()
        val live = remember(pageId) { mutableStateListOf<Offset>() }
        // Zeichen/Text wird gerade verschoben: Vorschau statt der gespeicherten Markierungen
        var dragging by remember(pageId) { mutableStateOf<List<Mark>?>(null) }
        fun toPage(o: Offset) = ((o.x - rect.left) / rect.width).coerceIn(0f, 1f) to ((o.y - rect.top) / rect.height).coerceIn(0f, 1f)
        val pen = if (tool == Tool.MARKER) Annotations.MARKER else color
        val penWidth = if (tool == Tool.MARKER) Annotations.MARKER_WIDTH else width.value
        Canvas(
            Modifier.fillMaxSize().pointerInput(editing, tool, pen, penWidth, symbol, markSize, rect, marks) {
                when {
                    !editing -> detectTapGestures { onTap(it.x / size.width) }
                    tool == Tool.PEN || tool == Tool.MARKER -> detectDragGestures(
                        onDragStart = { live.clear(); live.add(it) },
                        onDrag = { change, _ -> live.add(change.position) },
                        onDragEnd = {
                            val pts = live.map(::toPage)
                            if (pts.size > 1) onChange(marks + Stroke(pen, penWidth, pts))
                            live.clear()
                        },
                        onDragCancel = { live.clear() },
                    )
                    tool == Tool.ERASER -> awaitEachGesture {
                        var list = marks
                        val tol = 0.012f
                        fun eraseAt(o: Offset) {
                            val (x, y) = toPage(o)
                            val i = io.github.kastl0525.tutti.core.Annotations.hit(list, x, y, aspect, tol)
                            if (i >= 0) list = list.filterIndexed { k, _ -> k != i }
                        }
                        val down = awaitFirstDown()
                        eraseAt(down.position)
                        do {
                            val e = awaitPointerEvent()
                            e.changes.filter { it.pressed && !it.isConsumed }.forEach { eraseAt(it.position); it.consume() }
                        } while (e.changes.any { it.pressed })
                        if (list.size != marks.size) onChange(list)
                    }
                    // Zeichen und Text: auf ein vorhandenes tippen und ziehen verschiebt es, Tippen auf einen Text ändert ihn,
                    // Tippen auf eine freie Stelle setzt ein neues.
                    else -> awaitEachGesture {
                        val down = awaitFirstDown()
                        val (x0, y0) = toPage(down.position)
                        val grabbed = Annotations.hitMovable(marks, x0, y0, aspect, 0.008f)
                        var last = down.position
                        var moved = false
                        var cancelled = false
                        var current = marks
                        while (true) {
                            val e = awaitPointerEvent()
                            val ch = e.changes.firstOrNull { it.id == down.id }
                            if (ch == null || e.changes.any { it.isConsumed } || e.changes.count { it.pressed } > 1) {
                                cancelled = true // zweiter Finger: vergrößern, nichts setzen
                                break
                            }
                            if (grabbed >= 0 && (moved || (ch.position - down.position).getDistance() > viewConfiguration.touchSlop)) {
                                moved = true
                                val dx = (ch.position.x - last.x) / rect.width
                                val dy = (ch.position.y - last.y) / rect.height
                                current = current.toMutableList().also { it[grabbed] = Annotations.moved(it[grabbed], dx, dy) }
                                dragging = current
                                last = ch.position
                                ch.consume()
                            }
                            if (!ch.pressed) break
                        }
                        dragging = null
                        when {
                            cancelled -> Unit
                            moved -> {
                                onChange(current)
                                onSelect(grabbed)
                            }
                            grabbed >= 0 -> if (marks[grabbed] is Note && tool == Tool.TEXT) onEditText(grabbed) else onSelect(grabbed)
                            tool == Tool.SYMBOL -> {
                                onSelect(-1)
                                onChange(marks + Stamp(symbol, x0, y0, markSize.stamp, color))
                            }
                            else -> {
                                onSelect(-1)
                                onText(x0, y0)
                            }
                        }
                    }
                }
            },
        ) {
            val shown = dragging ?: marks
            for (m in shown) drawMark(m, rect, measurer, density)
            if (editing && (tool == Tool.SYMBOL || tool == Tool.TEXT)) {
                shown.getOrNull(selectedIndex)?.let { drawSelection(it, rect, measurer, density) }
            }
            if (editing && live.size > 1) {
                val path = Path()
                live.forEachIndexed { i, o -> if (i == 0) path.moveTo(o.x, o.y) else path.lineTo(o.x, o.y) }
                drawPath(path, Color(pen.toInt()), style = DrawStroke(width = penWidth * rect.width, cap = StrokeCap.Round, join = StrokeJoin.Round))
            }
        }
    }
}

private fun DrawScope.drawMark(m: Mark, rect: Rect, measurer: TextMeasurer, density: Density) {
    val c = Color(m.color.toInt())
    when (m) {
        is Stroke -> {
            val path = Path()
            m.points.forEachIndexed { i, (x, y) ->
                val px = rect.left + x * rect.width
                val py = rect.top + y * rect.height
                if (i == 0) path.moveTo(px, py) else path.lineTo(px, py)
            }
            if (m.points.size == 1) path.lineTo(rect.left + m.points[0].first * rect.width + 0.1f, rect.top + m.points[0].second * rect.height)
            drawPath(path, c, style = DrawStroke(width = m.width * rect.width, cap = StrokeCap.Round, join = StrokeJoin.Round))
        }
        is Stamp -> drawSymbol(m.symbol, Offset(rect.left + m.x * rect.width, rect.top + m.y * rect.height), m.size * rect.width, c, measurer, this)
        is Note -> {
            val px = m.size * rect.width
            val style = TextStyle(fontFamily = Sans, fontWeight = FontWeight.SemiBold, color = c, fontSize = with(density) { px.toSp() })
            drawText(measurer, m.text, topLeft = Offset(rect.left + m.x * rect.width, rect.top + m.y * rect.height), style = style)
        }
    }
}

/** Gestrichelter Rahmen um das gewählte Zeichen bzw. den gewählten Text. */
private fun DrawScope.drawSelection(m: Mark, rect: Rect, measurer: TextMeasurer, density: Density) {
    val dash = DrawStroke(width = 2.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(10f, 7f)))
    val pad = 6.dp.toPx()
    val box = when (m) {
        is Stamp -> {
            val r = m.size * rect.width * 0.85f
            val c = Offset(rect.left + m.x * rect.width, rect.top + m.y * rect.height)
            Rect(c.x - r, c.y - r, c.x + r, c.y + r)
        }
        is Note -> {
            val px = m.size * rect.width
            val style = TextStyle(fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = with(density) { px.toSp() })
            val size = measurer.measure(m.text, style).size
            val tl = Offset(rect.left + m.x * rect.width, rect.top + m.y * rect.height)
            Rect(tl.x, tl.y, tl.x + size.width, tl.y + size.height)
        }
        is Stroke -> return
    }
    drawRoundRect(
        Color(0xFF34502A),
        topLeft = Offset(box.left - pad, box.top - pad),
        size = Size(box.width + 2 * pad, box.height + 2 * pad),
        cornerRadius = androidx.compose.ui.geometry.CornerRadius(6.dp.toPx()),
        style = dash,
    )
}

/** Ein Musikzeichen mittig auf [center], [s] = Größe in Pixeln. */
private fun drawSymbol(symbol: Symbol, center: Offset, s: Float, c: Color, measurer: TextMeasurer, scope: DrawScope) = with(scope) {
    val line = DrawStroke(width = (s * 0.09f).coerceAtLeast(2f), cap = StrokeCap.Round, join = StrokeJoin.Round)
    when (symbol) {
        Symbol.FERMATE -> {
            drawArc(c, 180f, 180f, false, topLeft = Offset(center.x - s * 0.55f, center.y - s * 0.45f), size = Size(s * 1.1f, s * 0.9f), style = line)
            drawCircle(c, radius = s * 0.09f, center = Offset(center.x, center.y - s * 0.05f))
        }
        Symbol.BRILLE -> {
            val r = s * 0.26f
            drawCircle(c, r, Offset(center.x - s * 0.33f, center.y), style = line)
            drawCircle(c, r, Offset(center.x + s * 0.33f, center.y), style = line)
            drawArc(c, 200f, 140f, false, topLeft = Offset(center.x - s * 0.1f, center.y - s * 0.12f), size = Size(s * 0.2f, s * 0.2f), style = line)
            drawLine(c, Offset(center.x - s * 0.59f, center.y - s * 0.05f), Offset(center.x - s * 0.72f, center.y - s * 0.2f), line.width, StrokeCap.Round)
            drawLine(c, Offset(center.x + s * 0.59f, center.y - s * 0.05f), Offset(center.x + s * 0.72f, center.y - s * 0.2f), line.width, StrokeCap.Round)
        }
        Symbol.CRESC, Symbol.DECRESC -> {
            val left = center.x - s * 0.8f
            val right = center.x + s * 0.8f
            val (narrow, wide) = if (symbol == Symbol.CRESC) left to right else right to left
            drawLine(c, Offset(narrow, center.y), Offset(wide, center.y - s * 0.28f), line.width, StrokeCap.Round)
            drawLine(c, Offset(narrow, center.y), Offset(wide, center.y + s * 0.28f), line.width, StrokeCap.Round)
        }
        Symbol.ATEM -> {
            // Atemzeichen wie ein großes Komma
            drawCircle(c, s * 0.14f, Offset(center.x, center.y - s * 0.2f))
            val p = Path().apply {
                moveTo(center.x + s * 0.13f, center.y - s * 0.2f)
                quadraticTo(center.x + s * 0.16f, center.y + s * 0.15f, center.x - s * 0.12f, center.y + s * 0.35f)
            }
            drawPath(p, c, style = line)
        }
        else -> {
            // Dynamik: fett-kursiv mit Serifen, wie in gedruckten Noten
            val style = TextStyle(
                fontFamily = FontFamily.Serif,
                fontStyle = FontStyle.Italic,
                fontWeight = FontWeight.Bold,
                color = c,
                fontSize = with(this) { (s * 0.9f).toSp() },
            )
            val layout = measurer.measure(symbol.id, style)
            drawText(layout, topLeft = Offset(center.x - layout.size.width / 2f, center.y - layout.size.height / 2f))
        }
    }
}
