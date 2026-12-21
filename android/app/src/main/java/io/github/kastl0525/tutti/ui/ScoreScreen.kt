package io.github.kastl0525.tutti.ui

import android.content.res.Configuration
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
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
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke as DrawStroke
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.kastl0525.tutti.core.Annotations
import io.github.kastl0525.tutti.core.BookKind
import io.github.kastl0525.tutti.core.Piece
import io.github.kastl0525.tutti.core.Spread
import io.github.kastl0525.tutti.core.Stroke
import io.github.kastl0525.tutti.core.TapAction
import kotlinx.coroutines.launch

/** Eine Seite im Buch, mit dem Stück, zu dem sie gehört. */
private data class Sheet(val piece: Piece, val pageId: Int, val number: Int)

/** Notenansicht: Blättern durch das ganze Buch (Wischen, Tippen am Rand, Pedal/Tastatur), Markieren mit dem Stift. */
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
    LaunchedEffect(pager) {
        snapshotFlow { pager.currentPage }.collect { sheet = Spread.sheetAfter(sheet, it, perSpread) }
    }
    val scope = rememberCoroutineScope()
    var pen by remember { mutableStateOf<Long?>(null) }
    var chrome by remember { mutableStateOf(true) }
    val focus = remember { FocusRequester() }
    val undo = remember { mutableStateListOf<Int>() } // Seiten-IDs in Zeichenreihenfolge
    // Markierungen je Seite: Cache ohne Snapshot-Schreiben beim Zeichnen; version löst Neuzeichnen aus.
    val cache = remember { HashMap<Int, List<Stroke>>() }
    var version by remember { mutableStateOf(0) }

    fun strokesOf(id: Int): List<Stroke> {
        version // lesen = abonnieren
        return cache.getOrPut(id) { vm.annotations(id) }
    }
    fun setStrokes(id: Int, list: List<Stroke>) {
        cache[id] = list
        version++
        vm.saveAnnotations(id, list)
    }
    fun go(delta: Int) = scope.launch {
        val target = (pager.currentPage + delta).coerceIn(0, spreads.lastIndex)
        pager.animateScrollToPage(target)
    }

    LaunchedEffect(Unit) { focus.requestFocus() }

    val current = spreads.getOrNull(pager.currentPage)?.first() ?: sheets[0]
    Column(
        Modifier.fillMaxSize()
            .background(Color.White)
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
        if (chrome) {
            Row(
                Modifier.fillMaxWidth().safeDrawingPadding().heightIn(min = 56.dp).padding(horizontal = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                TextButton(onClick = vm::back) { Text("‹ Zurück", fontSize = 17.sp) }
                Plaque(current.piece.label)
                Text(
                    current.piece.name,
                    Modifier.weight(1f),
                    fontSize = 20.sp,
                    fontWeight = FontWeight.SemiBold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    color = Color(0xFF1C2618),
                )
                Text("Seite ${current.number} / ${current.piece.pages.size}", color = Color(0xFF535E4C))
                PenBar(
                    pen = pen,
                    onPen = { pen = it },
                    onUndo = {
                        val id = undo.removeLastOrNull() ?: return@PenBar
                        setStrokes(id, strokesOf(id).dropLast(1))
                    },
                    canUndo = undo.isNotEmpty(),
                )
            }
            HorizontalDivider(color = Color(0xFFDDE2D6))
        }
        HorizontalPager(
            state = pager,
            modifier = Modifier.fillMaxSize(),
            userScrollEnabled = pen == null,
            beyondViewportPageCount = 1,
            key = { spreads[it].first().pageId },
        ) { index ->
            Row(Modifier.fillMaxSize()) {
                spreads[index].forEachIndexed { side, sheet ->
                    PageView(
                        vm = vm,
                        pageId = sheet.pageId,
                        strokes = strokesOf(sheet.pageId),
                        pen = pen,
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                        onStroke = { s ->
                            setStrokes(sheet.pageId, strokesOf(sheet.pageId) + s)
                            undo.add(sheet.pageId)
                        },
                        onTap = { x ->
                            when (Spread.tap(side, spreads[index].size, x)) {
                                TapAction.BACK -> go(-1)
                                TapAction.FORWARD -> go(1)
                                TapAction.TOGGLE_HEADER -> chrome = !chrome
                            }
                        },
                        description = "${sheet.piece.name}, Seite ${sheet.number}",
                    )
                }
            }
        }
    }
}

@Composable
private fun PenBar(pen: Long?, onPen: (Long?) -> Unit, onUndo: () -> Unit, canUndo: Boolean) {
    val names = listOf("Rot", "Blau", "Grün", "Textmarker")
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
        Annotations.COLORS.forEachIndexed { i, c ->
            val selected = pen == c
            Box(
                Modifier.size(40.dp)
                    .border(if (selected) 3.dp else 1.dp, if (selected) Color(0xFF34502A) else Color(0xFF808A77), CircleShape)
                    .padding(6.dp)
                    .background(Color(c.toInt()).copy(alpha = 1f), CircleShape)
                    .clickable { onPen(if (selected) null else c) }
                    .semantics { contentDescription = "Stift ${names[i]}" + if (selected) ", aktiv" else "" },
            )
        }
        if (pen != null || canUndo) {
            TextButton(onClick = onUndo, enabled = canUndo) { Text("Rückgängig") }
        }
        if (pen != null) TextButton(onClick = { onPen(null) }) { Text("Fertig") }
    }
}

/** Rechteck, in dem ein Bild mit ContentScale.Fit in einem Kasten liegt. */
private fun fitRect(boxW: Float, boxH: Float, imgW: Int, imgH: Int): Rect {
    val scale = minOf(boxW / imgW, boxH / imgH)
    val w = imgW * scale
    val h = imgH * scale
    return Rect(Offset((boxW - w) / 2, (boxH - h) / 2), androidx.compose.ui.geometry.Size(w, h))
}

@Composable
private fun PageView(
    vm: AppViewModel,
    pageId: Int,
    strokes: List<Stroke>,
    pen: Long?,
    modifier: Modifier,
    onStroke: (Stroke) -> Unit,
    onTap: (Float) -> Unit,
    description: String,
) {
    BoxWithConstraints(modifier.background(Color.White)) {
        val density = LocalDensity.current
        val wPx = with(density) { maxWidth.toPx() }
        val hPx = with(density) { maxHeight.toPx() }
        var bmp by remember(pageId) { mutableStateOf<ImageBitmap?>(null) }
        var missing by remember(pageId) { mutableStateOf(false) }
        LaunchedEffect(pageId, wPx.toInt(), hPx.toInt()) {
            vm.image(pageId, wPx.toInt().coerceAtLeast(1), hPx.toInt().coerceAtLeast(1)) {
                bmp = it
                missing = it == null
            }
        }
        val image = bmp
        if (image == null) {
            if (missing) {
                Text("Seite fehlt – synchronisieren.", Modifier.align(Alignment.Center), color = Color(0xFF535E4C))
            }
            return@BoxWithConstraints
        }
        val rect = fitRect(wPx, hPx, image.width, image.height)
        Image(
            image,
            contentDescription = description,
            modifier = Modifier.fillMaxSize(),
            contentScale = ContentScale.Fit,
        )
        val live = remember(pageId) { mutableStateListOf<Offset>() }
        Canvas(
            Modifier.fillMaxSize()
                .pointerInput(pen, rect) {
                    if (pen == null) {
                        detectTapGestures { onTap(it.x / size.width) }
                    } else {
                        detectDragGestures(
                            onDragStart = { live.clear(); live.add(it) },
                            onDrag = { change, _ -> live.add(change.position) },
                            onDragEnd = {
                                val pts = live.map { ((it.x - rect.left) / rect.width).coerceIn(0f, 1f) to ((it.y - rect.top) / rect.height).coerceIn(0f, 1f) }
                                if (pts.size > 1) {
                                    val marker = (pen ushr 24) < 0xFF
                                    onStroke(Stroke(pen, if (marker) 0.018f else 0.0035f, pts))
                                }
                                live.clear()
                            },
                            onDragCancel = { live.clear() },
                        )
                    }
                },
        ) {
            for (s in strokes) {
                val path = Path()
                s.points.forEachIndexed { i, (x, y) ->
                    val px = rect.left + x * rect.width
                    val py = rect.top + y * rect.height
                    if (i == 0) path.moveTo(px, py) else path.lineTo(px, py)
                }
                drawPath(path, Color(s.color.toInt()), style = DrawStroke(width = s.width * rect.width, cap = StrokeCap.Round, join = StrokeJoin.Round))
            }
            val p = pen
            if (p != null && live.size > 1) {
                val path = Path()
                live.forEachIndexed { i, o -> if (i == 0) path.moveTo(o.x, o.y) else path.lineTo(o.x, o.y) }
                val marker = (p ushr 24) < 0xFF
                drawPath(
                    path,
                    Color(p.toInt()),
                    style = DrawStroke(width = (if (marker) 0.018f else 0.0035f) * rect.width, cap = StrokeCap.Round, join = StrokeJoin.Round),
                )
            }
        }
    }
}
