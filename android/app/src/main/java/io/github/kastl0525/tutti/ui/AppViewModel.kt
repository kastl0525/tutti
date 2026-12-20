package io.github.kastl0525.tutti.ui

import android.app.Application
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
import io.github.kastl0525.tutti.core.ServerAddress
import io.github.kastl0525.tutti.core.Stroke
import io.github.kastl0525.tutti.data.Api
import io.github.kastl0525.tutti.data.Discovery
import io.github.kastl0525.tutti.data.Store
import io.github.kastl0525.tutti.data.Sync
import io.github.kastl0525.tutti.data.SyncResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface Screen {
    data object Library : Screen
    data class BookView(val bookId: Int) : Screen
    data class Score(val bookId: Int, val pieceId: Int) : Screen
    data object Settings : Screen
    data object PickInstrument : Screen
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

class AppViewModel(app: Application) : AndroidViewModel(app) {
    val store = Store(app)
    private val sync = Sync(store, Discovery(app))

    private val stack = mutableStateListOf<Screen>(Screen.Library)
    val screen: Screen get() = stack.last()
    val canGoBack: Boolean get() = stack.size > 1

    var manifest by mutableStateOf<Manifest?>(null)
        private set
    var instrument by mutableStateOf(store.instrument)
        private set
    var syncUi by mutableStateOf(SyncUi())
        private set
    var tab by mutableStateOf(BookKind.MARSCH)

    private val images = object : LruCache<String, ImageBitmap>(48 * 1024 * 1024) {
        override fun sizeOf(key: String, value: ImageBitmap) = value.width * value.height * 4
    }

    init {
        reload()
        if (manifest == null) startSync()
    }

    private fun reload() {
        instrument = store.instrument
        manifest = instrument?.let(store::loadManifest)
        val m = manifest
        if (m != null && m.books.none { it.kind == tab }) {
            m.books.firstOrNull()?.let { tab = it.kind }
        }
    }

    fun open(s: Screen) {
        if (stack.last() != s) stack.add(s)
    }

    fun back() {
        if (stack.size > 1) stack.removeAt(stack.lastIndex)
    }

    private fun home() {
        stack.clear()
        stack.add(Screen.Library)
    }

    fun startSync() {
        if (syncUi.running) return
        open(Screen.SyncView)
        syncUi = SyncUi(running = true, title = "Synchronisieren …")
        viewModelScope.launch {
            val result = withContext(Dispatchers.IO) {
                runCatching {
                    sync.run(
                        status = { t, d -> syncUi = syncUi.copy(title = t, detail = d) },
                        progress = { done, total -> syncUi = syncUi.copy(done = done, total = total) },
                    )
                }.getOrElse { SyncResult.Failed("Synchronisieren fehlgeschlagen", it.message ?: "") }
            }
            finish(result)
        }
    }

    private fun finish(result: SyncResult) {
        syncUi = syncUi.copy(running = false, result = result)
        images.evictAll()
        reload()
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
        if (server == null) {
            home()
            return
        }
        home()
        open(Screen.SyncView)
        syncUi = SyncUi(running = true, title = "Noten werden geladen …", detail = store.label(id))
        viewModelScope.launch {
            val result = withContext(Dispatchers.IO) {
                runCatching {
                    sync.syncInstrument(
                        Api(server, store.token),
                        id,
                        status = { t, d -> syncUi = syncUi.copy(title = t, detail = d) },
                        progress = { done, total -> syncUi = syncUi.copy(done = done, total = total) },
                    )
                }.getOrElse { SyncResult.Failed("Synchronisieren fehlgeschlagen", it.message ?: "") }
            }
            finish(result)
        }
    }

    /** Offline-Wechsel: nur Stimmen mit Noten auf dem Gerät. */
    fun offlineInstruments(): List<String> = store.assigned.keys.filter { store.loadManifest(it) != null }

    fun closeSync() {
        if (!syncUi.running) home()
    }

    fun setServer(text: String): Boolean {
        val a = ServerAddress.parse(text) ?: return false
        store.server = a
        return true
    }

    fun book(id: Int) = manifest?.books?.firstOrNull { it.id == id }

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

    fun annotations(pageId: Int): List<Stroke> = store.loadAnnotations(pageId)

    fun saveAnnotations(pageId: Int, strokes: List<Stroke>) {
        viewModelScope.launch(Dispatchers.IO) { store.saveAnnotations(pageId, strokes) }
    }
}
