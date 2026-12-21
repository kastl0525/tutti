package io.github.kastl0525.tutti

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.viewModels
import io.github.kastl0525.tutti.ui.AppViewModel
import io.github.kastl0525.tutti.ui.TuttiApp
import io.github.kastl0525.tutti.ui.TuttiTheme

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            TuttiTheme {
                BackHandler(enabled = vm.canGoBack) { vm.back() }
                TuttiApp(vm)
            }
        }
    }

    override fun onStart() {
        super.onStart()
        vm.onForeground()
    }
}
