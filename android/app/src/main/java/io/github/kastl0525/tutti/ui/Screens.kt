package io.github.kastl0525.tutti.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.kastl0525.tutti.BuildConfig
import io.github.kastl0525.tutti.core.Book
import io.github.kastl0525.tutti.core.BookKind
import io.github.kastl0525.tutti.data.SyncResult

@Composable
fun TuttiApp(vm: AppViewModel) {
    Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        when (val s = vm.screen) {
            Screen.Library -> LibraryScreen(vm)
            is Screen.BookView -> BookScreen(vm, s.bookId)
            is Screen.Score -> ScoreScreen(vm, s.bookId, s.pieceId)
            Screen.Settings -> SettingsScreen(vm)
            Screen.PickInstrument -> PickInstrumentScreen(vm)
            Screen.SyncView -> SyncScreen(vm)
        }
    }
}

@Composable
private fun Header(title: String, onBack: (() -> Unit)?, actions: @Composable () -> Unit = {}) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 64.dp).padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (onBack != null) TextButton(onClick = onBack) { Text("‹ Zurück", fontSize = 17.sp) }
        Text(
            title,
            Modifier.weight(1f).padding(horizontal = 8.dp),
            fontSize = 24.sp,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        actions()
    }
    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
}

/** Messing-Plakette mit der Nummer, wie im Web und auf der Marschkarte. */
@Composable
fun Plaque(label: String, big: Boolean = false) {
    val empty = label.isEmpty()
    Box(
        Modifier
            .widthIn(min = if (big) 64.dp else 52.dp)
            .height(if (big) 44.dp else 38.dp)
            .background(if (empty) MaterialTheme.colorScheme.surfaceVariant else MaterialTheme.colorScheme.secondary, RoundedCornerShape(6.dp))
            .padding(horizontal = 8.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            if (empty) "–" else label,
            color = if (empty) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSecondary,
            fontWeight = FontWeight.Bold,
            fontSize = if (big) 22.sp else 18.sp,
        )
    }
}

@Composable
private fun LibraryScreen(vm: AppViewModel) {
    val m = vm.manifest
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Header("Tutti", onBack = null) {
            Text(
                vm.store.label(vm.instrument),
                Modifier.padding(end = 8.dp)
                    .background(MaterialTheme.colorScheme.primaryContainer, RoundedCornerShape(999.dp))
                    .padding(horizontal = 14.dp, vertical = 6.dp),
                color = MaterialTheme.colorScheme.onPrimaryContainer,
                fontWeight = FontWeight.SemiBold,
            )
            OutlinedButton(onClick = vm::startSync) { Text("Synchronisieren") }
            TextButton(onClick = { vm.open(Screen.Settings) }) { Text("Einstellungen") }
        }
        val kinds = m?.books?.map { it.kind }?.distinct() ?: emptyList()
        if (m == null || m.books.isEmpty()) {
            Empty(
                if (vm.instrument == null) "Noch keine Stimme gewählt." else "Noch keine Noten auf dem Tablet.",
                "Jetzt synchronisieren lädt die Noten vom Tutti-Server im WLAN.",
                "Jetzt synchronisieren",
                vm::startSync,
            )
            return@Column
        }
        if (kinds.size > 1) {
            TabRow(selectedTabIndex = if (vm.tab == BookKind.MARSCH) 0 else 1) {
                Tab(selected = vm.tab == BookKind.MARSCH, onClick = { vm.tab = BookKind.MARSCH }, text = { Text("Marschbücher", fontSize = 17.sp) })
                Tab(selected = vm.tab == BookKind.KONZERT, onClick = { vm.tab = BookKind.KONZERT }, text = { Text("Konzertmappen", fontSize = 17.sp) })
            }
        }
        val books = m.books.filter { it.kind == vm.tab || kinds.size == 1 }
        LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(vertical = 8.dp)) {
            items(books, key = { it.id }) { b -> BookRow(b) { vm.open(Screen.BookView(b.id)) } }
        }
    }
}

@Composable
private fun BookRow(b: Book, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(role = Role.Button, onClick = onClick).padding(horizontal = 24.dp, vertical = 18.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(b.name, Modifier.weight(1f), fontSize = 22.sp, fontWeight = FontWeight.SemiBold)
        val n = b.pieces.size
        val word = if (b.kind == BookKind.KONZERT) (if (n == 1) "Stück" else "Stücke") else (if (n == 1) "Marsch" else "Märsche")
        Text("$n $word", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 17.sp)
    }
    HorizontalDivider(Modifier.padding(horizontal = 24.dp), color = MaterialTheme.colorScheme.outlineVariant)
}

@Composable
private fun BookScreen(vm: AppViewModel, bookId: Int) {
    val b = vm.book(bookId)
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Header(b?.name ?: "Nicht gefunden", onBack = vm::back)
        if (b == null) return@Column
        LazyColumn(Modifier.fillMaxSize()) {
            items(b.pieces, key = { it.id }) { p ->
                Row(
                    Modifier.fillMaxWidth()
                        .clickable(role = Role.Button) { vm.open(Screen.Score(b.id, p.id)) }
                        .padding(horizontal = 24.dp, vertical = 14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(16.dp),
                ) {
                    Plaque(p.label)
                    Text(p.name, Modifier.weight(1f), fontSize = 21.sp)
                    Text("${p.pages.size} S.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                HorizontalDivider(Modifier.padding(horizontal = 24.dp), color = MaterialTheme.colorScheme.outlineVariant)
            }
        }
    }
}

@Composable
private fun Empty(title: String, text: String, action: String, onAction: () -> Unit) {
    Column(
        Modifier.fillMaxSize().padding(32.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(title, fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(8.dp))
        Text(text, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 17.sp)
        Spacer(Modifier.height(20.dp))
        Button(onClick = onAction) { Text(action, fontSize = 17.sp) }
    }
}

@Composable
private fun SyncScreen(vm: AppViewModel) {
    val s = vm.syncUi
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Header("Synchronisieren", onBack = if (s.running) null else vm::closeSync)
        Column(Modifier.fillMaxWidth().padding(32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            when (val r = s.result) {
                null -> {
                    Text(s.title, fontSize = 22.sp, fontWeight = FontWeight.SemiBold)
                    if (s.detail.isNotEmpty()) Text(s.detail, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    if (s.total > 0) {
                        LinearProgressIndicator(progress = { s.done.toFloat() / s.total }, Modifier.fillMaxWidth().height(8.dp))
                        Text("${s.done} / ${s.total} Seiten")
                    } else {
                        LinearProgressIndicator(Modifier.fillMaxWidth().height(8.dp))
                    }
                }
                is SyncResult.Done -> {
                    Text("Synchronisiert", fontSize = 22.sp, fontWeight = FontWeight.SemiBold)
                    Text("${r.downloaded} neu, ${r.unchanged} unverändert, ${r.removed} entfernt")
                    Button(onClick = vm::closeSync) { Text("Fertig") }
                }
                is SyncResult.Waiting -> {
                    Text("Wartet auf Stimmen", fontSize = 22.sp, fontWeight = FontWeight.SemiBold)
                    Text(r.detail, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Button(onClick = vm::startSync) { Text("Erneut synchronisieren") }
                }
                is SyncResult.Failed -> {
                    Text(r.message, fontSize = 22.sp, fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.error)
                    if (r.detail.isNotEmpty()) Text(r.detail, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Button(onClick = vm::startSync) { Text("Erneut versuchen") }
                        OutlinedButton(onClick = { vm.closeSync(); vm.open(Screen.Settings) }) { Text("Adresse eingeben") }
                    }
                }
                SyncResult.PickInstrument -> Text("Stimme wählen …")
            }
        }
    }
}

@Composable
private fun PickInstrumentScreen(vm: AppViewModel) {
    val online = vm.store.server != null
    val ids = vm.store.assigned.keys.toList()
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Header("Stimme wählen", onBack = vm::back)
        if (vm.store.musician.isNotEmpty()) {
            Text("Stimmen von ${vm.store.musician}", Modifier.padding(24.dp, 16.dp, 24.dp, 0.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        if (ids.isEmpty()) {
            Empty("Keine Stimmen zugewiesen.", "Im Web unter „Musiker“ eine Stimme zuweisen.", "Jetzt synchronisieren", vm::startSync)
            return@Column
        }
        LazyColumn {
            items(ids) { id ->
                Row(
                    Modifier.fillMaxWidth().clickable(role = Role.Button) { vm.pickInstrument(id) }.padding(24.dp, 18.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(vm.store.label(id), Modifier.weight(1f), fontSize = 21.sp, fontWeight = if (id == vm.instrument) FontWeight.Bold else FontWeight.Normal)
                    if (id == vm.instrument) Text("gewählt", color = MaterialTheme.colorScheme.primary)
                }
                HorizontalDivider(Modifier.padding(horizontal = 24.dp), color = MaterialTheme.colorScheme.outlineVariant)
            }
        }
        if (!online) Text("Offline: Stand vom letzten Synchronisieren", Modifier.padding(24.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun SettingsScreen(vm: AppViewModel) {
    var address by remember { mutableStateOf(vm.store.server?.toString() ?: "") }
    var error by remember { mutableStateOf("") }
    var saved by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Header("Einstellungen", onBack = vm::back)
        Column(Modifier.padding(24.dp).widthIn(max = 640.dp), verticalArrangement = Arrangement.spacedBy(20.dp)) {
            Section("Stimme") {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(vm.store.label(vm.instrument), Modifier.weight(1f), fontSize = 19.sp)
                    OutlinedButton(onClick = { vm.open(Screen.PickInstrument) }) { Text("Ändern") }
                }
            }
            Section("Server") {
                OutlinedTextField(
                    value = address,
                    onValueChange = { address = it; error = ""; saved = false },
                    label = { Text("Server-Adresse (z. B. 192.168.1.20:5000)") },
                    singleLine = true,
                    isError = error.isNotEmpty(),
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
                Button(onClick = {
                    if (address.isBlank()) {
                        vm.store.server = null; saved = true
                    } else if (vm.setServer(address)) {
                        saved = true
                    } else {
                        error = "Ungültige Adresse. Beispiel: 192.168.1.20 oder 192.168.1.20:5000"
                    }
                }) { Text("Speichern") }
            }
            Section("Gerät") {
                Text("Seriennummer ${vm.store.serial}", color = MaterialTheme.colorScheme.onSurfaceVariant)
                if (vm.store.musician.isNotEmpty()) Text("Musiker: ${vm.store.musician}", color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text("${vm.store.model}, Tutti ${BuildConfig.VERSION_NAME}", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Button(onClick = vm::startSync, Modifier.fillMaxWidth().height(52.dp)) { Text("Jetzt synchronisieren", fontSize = 18.sp) }
        }
    }
}

@Composable
private fun Section(title: String, content: @Composable () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(title, fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.onSurfaceVariant)
        content()
    }
}
