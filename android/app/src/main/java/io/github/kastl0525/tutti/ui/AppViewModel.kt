package io.github.kastl0525.tutti.ui

import android.app.Application
import android.content.Intent
import androidx.core.content.FileProvider
import io.github.kastl0525.tutti.BuildConfig
import io.github.kastl0525.tutti.core.Versions
import java.io.File
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import io.github.kastl0525.tutti.core.BookKind
import io.github.kastl0525.tutti.core.Manifest
import io.github.kastl0525.tutti.core.Mark
import io.github.kastl0525.tutti.core.MarksQueue
import io.github.kastl0525.tutti.core.ServerAddress
import io.github.kastl0525.tutti.data.Api
import io.github.kastl0525.tutti.data.ApiException
import io.github.kastl0525.tutti.data.Discovery
import io.github.kastl0525.tutti.data.Store
import io.github.kastl0525.tutti.data.Sync
import io.github.kastl0525.tutti.data.SyncResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale

sealed interface Screen {
    data object Library : Screen
    data class BookView(val bookId: Int) : Screen
    data class Score(val bookId: Int, val pieceId: Int) : Screen
    data object Settings : Screen
    data object PickInstrument : Screen
    data object Licenses : Screen
    data object SyncView : Screen
}

data class SyncUi(
    val running: Boolean = false,
    val title: String = "",
    val detail: String = "",
    val done: Int = 0,
    val total: Int = 0,
    val result: SyncResult? = null,
)

/** Synchronisieren im Hintergrund (beim Öffnen der App), angezeigt in der Kopfzeile. */
/** Update der App vom Server. */
sealed interface UpdateUi {
    data object Idle : UpdateUi
    data class Loading(val percent: Int) : UpdateUi
    data class Failed(val message: String) : UpdateUi
}

sealed interface QuietSync {
    data object Idle : QuietSync
    data object Running : QuietSync
    data class Ok(val label: String) : QuietSync
    data object Offline : QuietSync
}

class AppViewModel(app: Application) : AndroidViewModel(app) {
    val store = Store(app)
    private val sync = Sync(store, { Discovery(app).search(it) })
    private val syncLock = Mutex()

    /** Neuer Stand wartet, bis die Noten geschlossen sind (sonst springt die aufgeschlagene Seite). */
    private var syncHeld = false

    /** Markierungen konnten nicht gespeichert werden (Speicher voll); sie sind nur noch im Arbeitsspeicher. */
    var marksUnsaved by mutableStateOf(false)
        private set
    private val marksQueue = MarksQueue(store::loadMarks, store::saveMarks) { marksUnsaved = it }

    private val stack = mutableStateListOf<Screen>(Screen.Library)
    val screen: Screen get() = stack.last()
    val canGoBack: Boolean get() = stack.size > 1

    var manifest by mutableStateOf<Manifest?>(null)
        private set
    var instrument by mutableStateOf(store.instrument)
        private set
    var syncUi by mutableStateOf(SyncUi())
        private set
    var quiet by mutableStateOf<QuietSync>(QuietSync.Idle)
        private set
    var tab by mutableStateOf(BookKind.MARSCH)

    /** Stücke/Märsche mit neuen Noten (bis sie geöffnet werden). */
    var newPieces by mutableStateOf<Set<Int>>(emptySet())
        private set

    /** Seiten mit Markierungen auf dem Tablet. */
    var markedPages by mutableStateOf<Set<Int>>(emptySet())
        private set

    /** Neuere App-Version, die der Server mitbringt (null: keine). */
    var updateOffer by mutableStateOf<String?>(null)
        private set
    var updateUi by mutableStateOf<UpdateUi>(UpdateUi.Idle)
        private set

    /** Seiten, deren Noten ersetzt wurden, während Markierungen darauf lagen. */
    var marksToCheck by mutableStateOf<Set<Int>>(emptySet())
        private set

    private val images = object : LruCache<String, ImageBitmap>(64 * 1024 * 1024) {
        override fun sizeOf(key: String, value: ImageBitmap) = value.width * value.height * 4
    }

    init {
        reload()
        quiet = lastSyncLabel()?.let { QuietSync.Ok(it) } ?: QuietSync.Idle
        if (manifest == null) launchSync(background = store.token != null) else autoSync()
    }

    private fun reload() {
        instrument = store.instrument
        manifest = instrument?.let(store::loadManifest)
        newPieces = instrument?.let(store::newPieces) ?: emptySet()
        markedPages = store.markedPages()
        marksToCheck = store.marksToCheck
        updateOffer = store.updateVersion.takeIf { store.updateDownloadable && Versions.updateAvailable(BuildConfig.VERSION_NAME, it) }
        val m = manifest
        if (m != null && m.books.none { it.kind == tab }) {
            m.books.firstOrNull()?.let { tab = it.kind }
        }
    }

    override fun onCleared() {
        marksQueue.close() // Ausstehendes wird noch gespeichert
    }

    fun open(s: Screen) {
        if (stack.last() != s) stack.add(s)
        if (s is Screen.Score) seen(s.pieceId)
    }

    fun back() {
        // Während des Synchronisierens bleibt die Ansicht stehen: danach ändern sich die Noten
        if (screen is Screen.SyncView && syncUi.running) return
        if (stack.size > 1) stack.removeAt(stack.lastIndex)
        if (syncHeld && screen !is Screen.Score) autoSync()
    }

    private fun home() {
        stack.clear()
        stack.add(Screen.Library)
    }

    /** Stück geöffnet: nicht mehr „neu“. */
    private fun seen(pieceId: Int) {
        val inst = instrument ?: return
        if (pieceId !in newPieces) return
        newPieces = newPieces - pieceId
        store.setNewPieces(inst, newPieces)
    }

    // ---- Synchronisieren ----

    private fun lastSyncLabel(): String? {
        val t = store.lastSync
        if (t == 0L) return null
        val then = Calendar.getInstance().apply { timeInMillis = t }
        val now = Calendar.getInstance()
        val sameDay = then.get(Calendar.YEAR) == now.get(Calendar.YEAR) && then.get(Calendar.DAY_OF_YEAR) == now.get(Calendar.DAY_OF_YEAR)
        val fmt = if (sameDay) "HH:mm" else "d. M., HH:mm"
        return "Stand " + SimpleDateFormat(fmt, Locale.GERMAN).format(Date(t))
    }

    /** App wieder im Vordergrund: im Hintergrund synchronisieren, wenn der letzte Stand älter als 15 Minuten ist. */
    fun onForeground() {
        if (System.currentTimeMillis() - store.lastSync > 15 * 60_000L) autoSync()
    }

    /**
     * Leise im Hintergrund synchronisieren: keine eigene Seite, nur die Anzeige in der Kopfzeile.
     * Nicht während der Notenansicht, damit sich die Seiten nicht unter den Fingern ändern.
     */
    private fun autoSync() {
        if (store.token == null || manifest == null || screen is Screen.Score || syncLock.isLocked) return
        viewModelScope.launch {
            if (!syncLock.tryLock()) return@launch
            try {
                syncHeld = false
                quiet = QuietSync.Running
                val result = withContext(Dispatchers.IO) {
                    runCatching { sync.run(status = { _, _ -> }, progress = { _, _ -> }, background = true, hold = { screen is Screen.Score }) }
                        .getOrElse { SyncResult.Failed("Synchronisieren fehlgeschlagen") }
                }
                // Noten wurden genau jetzt geöffnet: wie „Held“, nach dem Schließen geht es weiter
                val late = result is SyncResult.PickInstrument && screen is Screen.Score
                if (result is SyncResult.Done || (result is SyncResult.PickInstrument && !late)) {
                    images.evictAll()
                    reload()
                }
                quiet = when (result) {
                    is SyncResult.Done -> QuietSync.Ok(lastSyncLabel() ?: "Synchronisiert")
                    is SyncResult.Failed -> QuietSync.Offline
                    is SyncResult.Held -> lastSyncLabel()?.let { QuietSync.Ok(it) } ?: QuietSync.Idle
                    else -> QuietSync.Idle
                }
                syncHeld = result is SyncResult.Held || late
                if (result is SyncResult.PickInstrument && (screen == Screen.Library || screen is Screen.BookView)) {
                    home() // die Noten der bisherigen Stimme sind weg
                    open(Screen.PickInstrument)
                }
            } finally {
                syncLock.unlock()
            }
            if (syncHeld && screen !is Screen.Score) autoSync() // Noten wurden inzwischen schon geschlossen
        }
    }

    fun startSync() = launchSync(background = false)

    /** [background]: beim Öffnen der App von selbst gestartet; meldet das Tablet dann nicht neu an. */
    private fun launchSync(background: Boolean) {
        if (syncUi.running) return
        open(Screen.SyncView)
        syncUi = SyncUi(running = true, title = "Synchronisieren …")
        runSync { sync.run(status = ::status, progress = ::progress, background = background) }
    }

    private fun status(t: String, d: String) {
        syncUi = syncUi.copy(title = t, detail = d)
    }

    private fun progress(done: Int, total: Int) {
        syncUi = syncUi.copy(done = done, total = total)
    }

    private fun runSync(block: () -> SyncResult) {
        viewModelScope.launch {
            val result = syncLock.withLock {
                quiet = QuietSync.Running
                withContext(Dispatchers.IO) {
                    runCatching(block).getOrElse { SyncResult.Failed("Synchronisieren fehlgeschlagen", it.message ?: "") }
                }
            }
            finish(result)
        }
    }

    private fun finish(result: SyncResult) {
        syncUi = syncUi.copy(running = false, result = result)
        images.evictAll()
        reload()
        quiet = when (result) {
            is SyncResult.Done -> QuietSync.Ok(lastSyncLabel() ?: "Synchronisiert")
            is SyncResult.Failed -> QuietSync.Offline
            else -> lastSyncLabel()?.let { QuietSync.Ok(it) } ?: QuietSync.Idle
        }
        if (result is SyncResult.PickInstrument) {
            home()
            open(Screen.PickInstrument)
        }
    }

    /** Stimme wählen; mit Verbindung wird sofort synchronisiert, offline nur umgeschaltet. */
    fun pickInstrument(id: String) {
        store.instrument = id
        reload()
        val server = store.server
        home()
        if (server == null) return
        open(Screen.SyncView)
        syncUi = SyncUi(running = true, title = "Noten werden geladen …", detail = store.label(id))
        runSync { sync.syncInstrument(Api(server, store.token), id, status = ::status, progress = ::progress) }
    }

    fun closeSync() {
        if (!syncUi.running) home()
    }

    fun setServer(text: String): Boolean {
        val a = ServerAddress.parse(text) ?: return false
        store.server = a
        return true
    }

    fun book(id: Int) = manifest?.books?.firstOrNull { it.id == id }

    /** Belegter Speicher als Text: „Noten 84 MB · Markierungen 120 kB“. */
    fun usageText(): String {
        val (pages, marks) = store.usage()
        return "Noten ${size(pages)} · Markierungen ${size(marks)}"
    }

    private fun size(bytes: Long): String = when {
        bytes >= 1_000_000_000 -> String.format(Locale.GERMAN, "%.1f GB", bytes / 1e9)
        bytes >= 1_000_000 -> "${bytes / 1_000_000} MB"
        bytes >= 1_000 -> "${bytes / 1_000} kB"
        else -> "$bytes B"
    }

    // ---- Seiten und Markierungen ----

    fun image(pageId: Int, maxW: Int, maxH: Int, onLoaded: (ImageBitmap?) -> Unit) {
        val inst = instrument ?: return onLoaded(null)
        val key = "$pageId@${maxW}x$maxH"
        images.get(key)?.let { return onLoaded(it) }
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.IO) {
                runCatching {
                    val file = store.pageFile(inst, pageId)
                    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                    BitmapFactory.decodeFile(file.path, bounds)
                    var sample = 1
                    while (bounds.outWidth / (sample * 2) >= maxW && bounds.outHeight / (sample * 2) >= maxH) sample *= 2
                    BitmapFactory.decodeFile(file.path, BitmapFactory.Options().apply { inSampleSize = sample })?.asImageBitmap()
                }.getOrNull()
            }
            bmp?.let { images.put(key, it) }
            onLoaded(bmp)
        }
    }

    fun marks(pageId: Int): List<Mark> = marksQueue.get(pageId)

    fun retryMarks() = marksQueue.retry()

    /** Markierungen speichern; sie bleiben nur auf diesem Tablet. */
    fun saveMarks(pageId: Int, marks: List<Mark>) {
        markedPages = if (marks.isEmpty()) markedPages - pageId else markedPages + pageId
        if (marks.isEmpty()) marksChecked(pageId)
        marksQueue.put(pageId, marks)
    }

    /** Hinweis „Markierungen prüfen“ für diese Seite erledigt. */
    fun marksChecked(pageId: Int) {
        if (pageId !in marksToCheck) return
        marksToCheck = marksToCheck - pageId
        store.marksToCheck = marksToCheck
    }

    /** Update-APK vom Server laden und den Paket-Installer öffnen (Android fragt nach). */
    fun installUpdate() {
        val server = store.server ?: return
        if (updateUi is UpdateUi.Loading) return
        val app = getApplication<Application>()
        val file = File(app.cacheDir, "update/tutti.apk")
        updateUi = UpdateUi.Loading(0)
        viewModelScope.launch {
            val ok = withContext(Dispatchers.IO) {
                runCatching {
                    Api(server, store.token).downloadUpdate(file) { done, total ->
                        if (total > 0) updateUi = UpdateUi.Loading((done * 100 / total).toInt())
                    }
                }
            }
            if (ok.isFailure) {
                updateUi = UpdateUi.Failed("Update nicht geladen: ${(ok.exceptionOrNull() as? ApiException)?.message ?: "unbekannter Fehler"}.")
                return@launch
            }
            updateUi = UpdateUi.Idle
            val uri = FileProvider.getUriForFile(app, "${app.packageName}.updates", file)
            val intent = Intent(Intent.ACTION_VIEW)
                .setDataAndType(uri, "application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            runCatching { app.startActivity(intent) }.onFailure {
                updateUi = UpdateUi.Failed("Installation nicht möglich: ${it.message ?: "unbekannter Fehler"}")
            }
        }
    }
}
