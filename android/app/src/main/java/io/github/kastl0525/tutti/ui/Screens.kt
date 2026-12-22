package io.github.kastl0525.tutti.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import io.github.kastl0525.tutti.BuildConfig
import io.github.kastl0525.tutti.core.Book
import io.github.kastl0525.tutti.core.BookKind
import io.github.kastl0525.tutti.core.Piece
import io.github.kastl0525.tutti.data.SyncResult

@Composable
fun TuttiApp(vm: AppViewModel) {
    Surface(Modifier.fillMaxSize(), color = T.colors.bg) {
        when (val s = vm.screen) {
            Screen.Library -> LibraryScreen(vm)
            is Screen.BookView -> BookScreen(vm, s.bookId)
            is Screen.Score -> ScoreScreen(vm, s.bookId, s.pieceId)
            Screen.Settings -> SettingsScreen(vm)
            Screen.PickInstrument -> PickInstrumentScreen(vm)
            Screen.SyncView -> SyncScreen(vm)
            Screen.Licenses -> LicensesScreen(vm)
        }
    }
}

private fun count(kind: BookKind, n: Int) = when (kind) {
    BookKind.KONZERT -> if (n == 1) "1 Stück" else "$n Stücke"
    BookKind.MARSCH -> if (n == 1) "1 Marsch" else "$n Märsche"
}

private fun kindName(kind: BookKind) = if (kind == BookKind.KONZERT) "Konzertmappe" else "Marschbuch"

// ---- Bibliothek ----

@Composable
private fun LibraryScreen(vm: AppViewModel) {
    val m = vm.manifest
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        TopBar("Tutti", subtitle = vm.store.musician.ifEmpty { "Noten" }) {
            if (vm.instrument != null) PartPill(vm.store.label(vm.instrument)) { vm.open(Screen.PickInstrument) }
            SyncPill(vm.quiet, vm::startSync)
            IconButton(onClick = { vm.open(Screen.Settings) }, Modifier.size(ControlH)) {
                Icon(Icons.Filled.Settings, contentDescription = "Einstellungen", tint = T.colors.text)
            }
        }
        vm.updateOffer?.let { v ->
            when (val u = vm.updateUi) {
                is UpdateUi.Loading -> Notice("Update $v wird geladen … ${u.percent} %")
                is UpdateUi.Failed -> Notice(u.message, danger = true, action = "Erneut versuchen", onAction = vm::installUpdate)
                UpdateUi.Idle -> Notice("Neue App-Version $v auf dem Server.", action = "Installieren", onAction = vm::installUpdate)
            }
        }
        if (vm.quiet == QuietSync.Offline) {
            Notice("Server nicht erreichbar. Die Noten auf dem Tablet bleiben lesbar.", action = "Erneut versuchen", onAction = vm::startSync)
        }
        if (m == null || m.books.isEmpty()) {
            EmptyState(
                if (vm.instrument == null) "Noch keine Stimme gewählt" else "Noch keine Noten auf dem Tablet",
                "Synchronisieren lädt die Noten vom Server im WLAN.",
                "Jetzt synchronisieren",
                vm::startSync,
            )
            return@Column
        }
        val kinds = m.books.map { it.kind }.distinct().sortedBy { it.ordinal }
        if (kinds.size > 1) {
            Segmented(
                listOf(BookKind.MARSCH to "Marschbücher", BookKind.KONZERT to "Konzertmappen"),
                vm.tab,
                { vm.tab = it },
                Modifier.padding(horizontal = Space.s6, vertical = Space.s2),
            )
        }
        val books = m.books.filter { it.kind == vm.tab || kinds.size == 1 }
        LazyVerticalGrid(
            columns = GridCells.Adaptive(300.dp),
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = Space.s6, end = Space.s6, top = Space.s3, bottom = Space.s8),
            horizontalArrangement = Arrangement.spacedBy(Space.s4),
            verticalArrangement = Arrangement.spacedBy(Space.s4),
        ) {
            items(books, key = { it.id }) { b ->
                BookCard(b, newCount = b.pieces.count { it.id in vm.newPieces }) { vm.open(Screen.BookView(b.id)) }
            }
        }
    }
}

@Composable
private fun BookCard(b: Book, newCount: Int, onClick: () -> Unit) {
    Card(Modifier.fillMaxWidth().heightIn(min = 148.dp), onClick = onClick) {
        // feste Höhe, damit Karten mit und ohne „neu“ gleich aussehen
        Row(Modifier.heightIn(min = 28.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(Space.s2)) {
            Text(kindName(b.kind), Modifier.weight(1f), style = Type.sm, color = T.colors.muted)
            if (newCount > 0) Chip("$newCount neu", brass = true)
        }
        Text(b.name, style = Type.h2, color = T.colors.text, maxLines = 2, overflow = TextOverflow.Ellipsis)
        Spacer(Modifier.weight(1f, fill = false))
        // Die ersten Nummern als kleine Plaketten: so erkennt man das Buch wie am Pult
        Row(horizontalArrangement = Arrangement.spacedBy(Space.s1), verticalAlignment = Alignment.CenterVertically) {
            b.pieces.take(5).forEach { p -> MiniPlaque(p.label) }
            Spacer(Modifier.weight(1f))
            Text(count(b.kind, b.pieces.size), style = Type.ui, color = T.colors.muted)
        }
    }
}

@Composable
private fun MiniPlaque(label: String) {
    Box(
        Modifier.heightIn(min = 24.dp).widthIn(min = 30.dp)
            .background(if (label.isEmpty()) T.colors.surface2 else T.colors.brass, Radius.sm)
            .padding(horizontal = 6.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(label.ifEmpty { "–" }, style = Type.sm, fontWeight = FontWeight.Bold, color = if (label.isEmpty()) T.colors.muted else T.colors.brassInk)
    }
}

// ---- Marschbuch / Konzertmappe ----

@Composable
private fun BookScreen(vm: AppViewModel, bookId: Int) {
    val b = vm.book(bookId)
    var query by rememberSaveable(bookId) { mutableStateOf("") }
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        TopBar(b?.name ?: "Nicht gefunden", onBack = vm::back, subtitle = b?.let { "${kindName(it.kind)} · ${count(it.kind, it.pieces.size)}" } ?: "") {
            if (b != null && b.pieces.size > 8) {
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    modifier = Modifier.widthIn(min = 220.dp, max = 320.dp),
                    singleLine = true,
                    placeholder = { Text("Nummer oder Name", style = Type.ui) },
                    leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) },
                    textStyle = Type.body,
                    shape = Radius.md,
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    colors = OutlinedTextFieldDefaults.colors(
                        unfocusedContainerColor = T.colors.surface,
                        focusedContainerColor = T.colors.surface,
                        unfocusedBorderColor = T.colors.borderStrong,
                    ),
                )
            }
        }
        if (b == null) return@Column
        val q = query.trim()
        val pieces = if (q.isEmpty()) b.pieces else b.pieces.filter { it.label.equals(q, true) || it.label.startsWith(q, true) || it.name.contains(q, true) }
        if (pieces.isEmpty()) {
            EmptyState("Nichts gefunden", "Keine Nummer und kein Name passt zu „$q“.", "Suche leeren") { query = "" }
            return@Column
        }
        LazyVerticalGrid(
            columns = GridCells.Adaptive(440.dp),
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = Space.s6, end = Space.s6, top = Space.s2, bottom = Space.s8),
            horizontalArrangement = Arrangement.spacedBy(Space.s3),
            verticalArrangement = Arrangement.spacedBy(Space.s2),
        ) {
            items(pieces, key = { it.id }) { p ->
                PieceRow(
                    p,
                    isNew = p.id in vm.newPieces,
                    marked = p.pages.any { it.id in vm.markedPages },
                ) { vm.open(Screen.Score(b.id, p.id)) }
            }
        }
    }
}

@Composable
private fun PieceRow(p: Piece, isNew: Boolean, marked: Boolean, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 68.dp)
            .background(T.colors.surface, Radius.md)
            .border(1.dp, T.colors.border, Radius.md)
            .clickable(role = Role.Button, onClick = onClick)
            .padding(horizontal = Space.s3, vertical = Space.s2),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(Space.s3),
    ) {
        Plaque(p.label)
        Column(Modifier.weight(1f)) {
            Text(p.name, style = Type.h3, color = T.colors.text, maxLines = 1, overflow = TextOverflow.Ellipsis)
            val pages = if (p.pages.size == 1) "1 Seite" else "${p.pages.size} Seiten"
            Text(if (marked) "$pages · markiert" else pages, style = Type.sm, color = T.colors.muted)
        }
        if (isNew) Chip("neu", brass = true)
    }
}

// ---- Synchronisieren ----

@Composable
private fun SyncScreen(vm: AppViewModel) {
    val s = vm.syncUi
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        TopBar("Synchronisieren", onBack = if (s.running) null else vm::closeSync)
        Box(Modifier.fillMaxSize().padding(Space.s6), contentAlignment = Alignment.TopCenter) {
            Card(Modifier.widthIn(max = 640.dp).fillMaxWidth(), padding = Space.s8) {
                when (val r = s.result) {
                    null -> {
                        Text(s.title, style = Type.h2, color = T.colors.text)
                        if (s.detail.isNotEmpty()) Text(s.detail, style = Type.body, color = T.colors.muted)
                        Spacer(Modifier.height(Space.s2))
                        if (s.total > 0) {
                            LinearProgressIndicator(
                                progress = { s.done.toFloat() / s.total },
                                Modifier.fillMaxWidth().height(8.dp),
                                color = T.colors.accent,
                                trackColor = T.colors.accentSoft,
                            )
                            Text("${s.done} von ${s.total} Seiten", style = Type.ui, color = T.colors.muted)
                        } else {
                            LinearProgressIndicator(Modifier.fillMaxWidth().height(8.dp), color = T.colors.accent, trackColor = T.colors.accentSoft)
                        }
                    }
                    is SyncResult.Done -> {
                        Text("Synchronisiert", style = Type.h2, color = T.colors.text)
                        Text(doneText(r), style = Type.body, color = T.colors.muted)
                        if (r.marksToCheck > 0) {
                            Text(
                                if (r.marksToCheck == 1) "1 Seite mit Markierungen hat neue Noten. Die Markierungen bleiben, beim Öffnen erscheint ein Hinweis."
                                else "${r.marksToCheck} Seiten mit Markierungen haben neue Noten. Die Markierungen bleiben, beim Öffnen erscheint ein Hinweis.",
                                style = Type.ui,
                                color = T.colors.text,
                            )
                        }
                        Spacer(Modifier.height(Space.s3))
                        PrimaryButton("Fertig", vm::closeSync)
                    }
                    is SyncResult.Waiting -> {
                        Text("Wartet auf Stimmen", style = Type.h2, color = T.colors.text)
                        Text(r.detail, style = Type.body, color = T.colors.muted)
                        Spacer(Modifier.height(Space.s3))
                        PrimaryButton("Erneut synchronisieren", vm::startSync)
                    }
                    is SyncResult.Failed -> {
                        Text(r.message, style = Type.h2, color = T.colors.danger)
                        if (r.detail.isNotEmpty()) Text(r.detail, style = Type.body, color = T.colors.muted)
                        Spacer(Modifier.height(Space.s3))
                        Row(horizontalArrangement = Arrangement.spacedBy(Space.s3)) {
                            PrimaryButton("Erneut versuchen", vm::startSync)
                            SecondaryButton("Adresse eingeben", { vm.closeSync(); vm.open(Screen.Settings) })
                        }
                    }
                    SyncResult.PickInstrument -> Text("Stimme wählen …", style = Type.h2)
                    SyncResult.Held -> Unit // nur im Hintergrund, ohne eigene Ansicht
                }
            }
        }
    }
}

private fun doneText(r: SyncResult.Done): String {
    val parts = mutableListOf<String>()
    parts += when (r.downloaded) {
        0 -> "Alle Noten aktuell"
        1 -> "1 Seite geladen"
        else -> "${r.downloaded} Seiten geladen"
    }
    if (r.newPieces > 0) parts += if (r.newPieces == 1) "1 Stück mit neuen Noten" else "${r.newPieces} Stücke mit neuen Noten"
    if (r.removed > 0) parts += if (r.removed == 1) "1 Seite entfernt" else "${r.removed} Seiten entfernt"
    return parts.joinToString(" · ")
}

// ---- Stimme ----

@Composable
private fun PickInstrumentScreen(vm: AppViewModel) {
    val online = vm.store.server != null
    val ids = vm.store.assigned.keys.toList()
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        TopBar("Stimme wählen", onBack = vm::back, subtitle = vm.store.musician)
        if (ids.isEmpty()) {
            EmptyState("Keine Stimmen zugewiesen", "Im Web unter „Musiker“ diesem Tablet einen Musiker zuordnen und ihm Stimmen zuweisen.", "Jetzt synchronisieren", vm::startSync)
            return@Column
        }
        LazyVerticalGrid(
            columns = GridCells.Adaptive(220.dp),
            contentPadding = PaddingValues(Space.s6),
            horizontalArrangement = Arrangement.spacedBy(Space.s3),
            verticalArrangement = Arrangement.spacedBy(Space.s3),
        ) {
            items(ids) { id ->
                val on = id == vm.instrument
                Row(
                    Modifier.fillMaxWidth().heightIn(min = 72.dp)
                        .background(if (on) T.colors.accent else T.colors.surface, Radius.lg)
                        .border(1.dp, if (on) T.colors.accent else T.colors.border, Radius.lg)
                        .clickable(role = Role.RadioButton) { vm.pickInstrument(id) }
                        .semantics { contentDescription = vm.store.label(id) + if (on) ", gewählt" else "" }
                        .padding(horizontal = Space.s5),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(vm.store.label(id), Modifier.weight(1f), style = Type.h3, color = if (on) T.colors.accentText else T.colors.text)
                    if (on) Box(Modifier.size(10.dp).background(T.colors.brass, CircleShape))
                }
            }
            if (!online) {
                item(span = { GridItemSpan(maxLineSpan) }) {
                    Text("Offline: Stand vom letzten Synchronisieren", style = Type.ui, color = T.colors.muted)
                }
            }
        }
    }
}

// ---- Einstellungen ----

@Composable
private fun SettingsScreen(vm: AppViewModel) {
    var address by remember { mutableStateOf(vm.store.server?.toString() ?: "") }
    var error by remember { mutableStateOf("") }
    var saved by remember { mutableStateOf(false) }
    val usage = remember { vm.usageText() }
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        TopBar("Einstellungen", onBack = vm::back)
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = Space.s6, vertical = Space.s3),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Column(Modifier.widthIn(max = 720.dp).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(Space.s6)) {
                Section("Stimme") {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text(vm.store.label(vm.instrument), style = Type.h3, color = T.colors.text)
                            if (vm.store.musician.isNotEmpty()) Text("Musiker: ${vm.store.musician}", style = Type.ui, color = T.colors.muted)
                        }
                        SecondaryButton("Ändern", { vm.open(Screen.PickInstrument) })
                    }
                }
                Section("Server") {
                    OutlinedTextField(
                        value = address,
                        onValueChange = { address = it; error = ""; saved = false },
                        label = { Text("Server-Adresse (z. B. 192.168.1.20:5000)") },
                        singleLine = true,
                        isError = error.isNotEmpty(),
                        textStyle = Type.body,
                        shape = Radius.md,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = ImeAction.Done),
                        supportingText = {
                            Text(
                                when {
                                    error.isNotEmpty() -> error
                                    saved -> "Gespeichert"
                                    else -> "Leer lassen: wird beim Synchronisieren gesucht"
                                },
                            )
                        },
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(Space.s3)) {
                        SecondaryButton(if (saved) "Gespeichert" else "Speichern", {
                            if (address.isBlank()) {
                                vm.store.server = null; saved = true
                            } else if (vm.setServer(address)) {
                                saved = true
                            } else {
                                error = "Ungültige Adresse. Beispiel: 192.168.1.20 oder 192.168.1.20:5000"
                            }
                        })
                    }
                }
                Section("Speicher") {
                    Text(usage, style = Type.body, color = T.colors.text)
                    Text("Noten nicht mehr zugewiesener Stimmen werden beim Synchronisieren gelöscht. Markierungen bleiben nur auf diesem Tablet; beim Deinstallieren gehen sie verloren.", style = Type.ui, color = T.colors.muted)
                }
                Section("Gerät") {
                    Text("Seriennummer ${vm.store.serial}", style = Type.ui, color = T.colors.muted)
                    Text("${vm.store.model} · Tutti ${BuildConfig.VERSION_NAME}", style = Type.ui, color = T.colors.muted)
                    SecondaryButton("Lizenzen", { vm.open(Screen.Licenses) })
                    vm.updateOffer?.let { v ->
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(Space.s3)) {
                            Text("Version $v ist auf dem Server.", Modifier.weight(1f), style = Type.ui, color = T.colors.text)
                            PrimaryButton(if (vm.updateUi is UpdateUi.Loading) "Wird geladen …" else "Update installieren", vm::installUpdate, enabled = vm.updateUi !is UpdateUi.Loading)
                        }
                    }
                }
                PrimaryButton("Jetzt synchronisieren", vm::startSync, Modifier.fillMaxWidth())
                Spacer(Modifier.height(Space.s6))
            }
        }
    }
}

// ---- Lizenzen ----

/** Lizenzen von Tutti und den mitgelieferten Bibliotheken (assets/licenses.txt aus tools/gen_licenses.py). */
@Composable
private fun LicensesScreen(vm: AppViewModel) {
    val context = LocalContext.current
    val paragraphs = remember {
        context.assets.open("licenses.txt").bufferedReader().use { it.readText() }.split("\n\n")
    }
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        TopBar("Lizenzen", onBack = vm::back)
        LazyColumn(
            Modifier.fillMaxSize(),
            contentPadding = PaddingValues(horizontal = Space.s6, vertical = Space.s3),
            verticalArrangement = Arrangement.spacedBy(Space.s3),
        ) {
            items(paragraphs.size) { Text(paragraphs[it], style = Type.ui, color = T.colors.text) }
        }
    }
}
