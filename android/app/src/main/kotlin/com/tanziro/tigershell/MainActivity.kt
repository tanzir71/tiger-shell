/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.content.Intent
import android.graphics.Color as AndroidColor
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.view.KeyEvent
import androidx.activity.SystemBarStyle
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.tanziro.tigershell.desk.ArrivalKind
import com.tanziro.tigershell.desk.DeskFeatureFlags
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.DeskTab
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.TrackpadSettings
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.desk.TypingHistory
import com.tanziro.tigershell.files.ReceivedFileStorage
import com.tanziro.tigershell.files.SharedPeerInfo
import com.tanziro.tigershell.link.BluetoothHidController
import com.tanziro.tigershell.link.BluetoothPermissions
import com.tanziro.tigershell.link.DeskInputSender
import com.tanziro.tigershell.link.LocalNetworkPermission
import com.tanziro.tigershell.link.kde.PairingHandler
import com.tanziro.tigershell.service.BackgroundHelper
import com.tanziro.tigershell.service.DeskLinkService
import com.tanziro.tigershell.ui.kit.PinchTextScaleBox
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.refine.RefinePreviewHost
import com.tanziro.tigershell.ui.refine.previewThemeIsLight
import com.tanziro.tigershell.ui.screens.DeskViewScreen
import com.tanziro.tigershell.ui.screens.FindDeskScreen
import com.tanziro.tigershell.ui.screens.PlainBluetoothScreen
import com.tanziro.tigershell.ui.screens.SettingsScreen
import com.tanziro.tigershell.ui.screens.SpeakScreen
import com.tanziro.tigershell.ui.screens.TigerShellRoot
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.view.ViewPeerInfo
import kotlinx.coroutines.launch

class MainActivity : AppCompatActivity() {
    @Volatile
    private var volumeClickHandler: ((Boolean) -> Boolean)? = null

    private var openTabOverride by mutableStateOf<DeskTab?>(null)
    private var debugPreviewState by mutableStateOf<String?>(null)

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleShareIntent(intent)
    }

    @Suppress("DEPRECATION")
    private fun handleShareIntent(intent: Intent?) {
        if (BuildConfig.DEBUG) {
            val stateExtra = intent?.getStringExtra(EXTRA_DEBUG_STATE)?.trim()
            if (!stateExtra.isNullOrEmpty()) {
                debugPreviewState = stateExtra
            }
        }
        val tabExtra = intent?.getStringExtra(EXTRA_OPEN_TAB)
        if (tabExtra != null) {
            DeskTab.entries.firstOrNull { it.name == tabExtra }?.let { openTabOverride = it }
        }
        val app = application as? TigerShellApp ?: return
        if (intent?.getBooleanExtra(EXTRA_STOP_RINGING, false) == true) {
            app.deskControlManager.stopRinging()
        }
        val action = intent?.action ?: return
        when (action) {
            Intent.ACTION_SEND -> {
                val uri: Uri? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
                } else {
                    intent.getParcelableExtra(Intent.EXTRA_STREAM)
                }
                val text = intent.getStringExtra(Intent.EXTRA_TEXT)
                if (uri != null) {
                    app.fileTransferManager.sendUris(listOf(uri))
                    openTabOverride = DeskTab.FILES
                } else if (!text.isNullOrBlank()) {
                    app.fileTransferManager.sendSharedTextOrUrl(text)
                    openTabOverride = DeskTab.FILES
                }
            }
            Intent.ACTION_SEND_MULTIPLE -> {
                val uris: ArrayList<Uri>? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM, Uri::class.java)
                } else {
                    intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM)
                }
                if (!uris.isNullOrEmpty()) {
                    app.fileTransferManager.sendUris(uris)
                    openTabOverride = DeskTab.FILES
                }
            }
        }
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        val handler = volumeClickHandler
        if (handler != null) {
            if (keyCode == KeyEvent.KEYCODE_VOLUME_UP && handler(true)) return true
            if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN && handler(false)) return true
        }
        return super.onKeyDown(keyCode, event)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        val app = application as TigerShellApp
        val themeRepo = app.themeRepository
        val deskFinder = app.deskFinder
        val fileManager = app.fileTransferManager
        val arrivalsManager = app.arrivalsManager
        val noticeManager = app.deskNoticeManager
        val controlManager = app.deskControlManager
        val sharedFolderManager = app.sharedFolderManager
        val deskViewManager = app.deskViewManager
        handleShareIntent(intent)

        setContent {
            val tokens = remember { themeRepo.tokens }
            val themeSelection by themeRepo.themeSelection.collectAsStateWithLifecycle(
                initialValue = ThemeSelection.FOLLOW_DESK,
            )
            val textScale by themeRepo.textScale.collectAsStateWithLifecycle(initialValue = 1f)
            val startOnBoot by themeRepo.startOnBoot.collectAsStateWithLifecycle(initialValue = false)
            val trackpadSettings by themeRepo.trackpadSettings.collectAsStateWithLifecycle(
                initialValue = TrackpadSettings(),
            )
            val terminalMode by themeRepo.terminalMode.collectAsStateWithLifecycle(initialValue = false)
            val pinnedSnippets by themeRepo.pinnedSnippets.collectAsStateWithLifecycle(initialValue = emptyList())
            val autoKeepKinds by themeRepo.autoKeepKinds.collectAsStateWithLifecycle(initialValue = emptySet())
            val deskFeaturesMap by themeRepo.deskFeaturesMap.collectAsStateWithLifecycle(initialValue = emptyMap())
            val transfers by fileManager.transfers.collectAsStateWithLifecycle()
            val arrivals by arrivalsManager.arrivals.collectAsStateWithLifecycle()
            val deskNotices by noticeManager.notices.collectAsStateWithLifecycle()
            val deskCommands by controlManager.commands.collectAsStateWithLifecycle()
            val deskBattery by controlManager.deskBattery.collectAsStateWithLifecycle()
            val deskTheme by controlManager.deskTheme.collectAsStateWithLifecycle()
            val deskLocked by controlManager.deskLocked.collectAsStateWithLifecycle()
            val isRinging by controlManager.ringer.isRinging.collectAsStateWithLifecycle()
            val sharedState by sharedFolderManager.state.collectAsStateWithLifecycle()
            val deskViewState by deskViewManager.state.collectAsStateWithLifecycle()
            var recentSent by remember { mutableStateOf<List<String>>(emptyList()) }
            val desks by deskFinder.desks.collectAsStateWithLifecycle()

            val filePickerLauncher = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.OpenMultipleDocuments(),
            ) { uris ->
                if (uris.isNotEmpty()) {
                    fileManager.sendUris(uris)
                }
            }
            val inputSender = remember(deskFinder, themeRepo) {
                DeskInputSender(
                    connectionProvider = { deskFinder.activeConnection() },
                    trackpadAndTypingAllowed = { id -> themeRepo.currentDeskFeatures(id).trackpadAndTyping },
                    clipboardAllowed = { id -> themeRepo.currentDeskFeatures(id).clipboard },
                )
            }
            val hidController = remember { BluetoothHidController(this@MainActivity) }
            val deskIsWifiOnly by deskFinder.deskIsWifiOnly.collectAsStateWithLifecycle()
            val scope = rememberCoroutineScope()

            var hasLocalNet by remember {
                mutableStateOf(LocalNetworkPermission.isGranted(this@MainActivity))
            }
            val localNetLauncher = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.RequestPermission(),
            ) { granted ->
                hasLocalNet = granted || LocalNetworkPermission.isGranted(this@MainActivity)
                if (hasLocalNet) {
                    deskFinder.refresh()
                }
            }

            var hasBluetooth by remember {
                mutableStateOf(BluetoothPermissions.isGranted(this@MainActivity))
            }
            val bluetoothLauncher = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.RequestMultiplePermissions(),
            ) {
                hasBluetooth = BluetoothPermissions.isGranted(this@MainActivity)
                if (hasBluetooth) {
                    deskFinder.refresh()
                }
            }

            LaunchedEffect(Unit) {
                deskFinder.start()
                arrivalsManager.startObserving()
                BackgroundHelper.observeCompanionPresenceIfAssociated(this@MainActivity)
            }

            val activeDesk = desks.firstOrNull { it.isPaired && it.isReachable }
            val anyPairedDesk = activeDesk ?: desks.firstOrNull { it.isPaired }
            LaunchedEffect(activeDesk?.deviceId) {
                if (activeDesk != null) {
                    DeskLinkService.start(this@MainActivity)
                }
            }
            var showFindDesk by rememberSaveable { mutableStateOf(anyPairedDesk == null) }
            var showPlainBluetooth by rememberSaveable { mutableStateOf(false) }
            var showSpeak by rememberSaveable { mutableStateOf(false) }
            var showSettings by rememberSaveable { mutableStateOf(false) }
            var showDeskView by rememberSaveable { mutableStateOf(false) }
            var manuallyOpenedFindDesk by rememberSaveable { mutableStateOf(false) }
            var batteryBannerDismissed by rememberSaveable { mutableStateOf(false) }

            LaunchedEffect(activeDesk?.deviceId) {
                if (activeDesk != null) {
                    // Moves to the full link by itself when the desk appears
                    showPlainBluetooth = false
                    if (!manuallyOpenedFindDesk) {
                        showFindDesk = false
                    }
                }
            }

            val deskStatus = DeskStatus(
                deskId = anyPairedDesk?.deviceId,
                deskName = anyPairedDesk?.name,
                transport = activeDesk?.transport ?: TransportKind.NONE,
                deskTheme = deskTheme,
                batteryPercent = deskBattery?.percent,
                batteryCharging = deskBattery?.isCharging ?: false,
                isPaired = anyPairedDesk != null,
                isLocked = deskLocked,
            )
            val resolvedId = themeSelection.resolve(deskStatus.deskTheme)
            val themeSpec = tokens[resolvedId]

            val activePreview = if (BuildConfig.DEBUG) debugPreviewState else null
            val effectiveIsLight = if (activePreview != null) {
                previewThemeIsLight(activePreview)
            } else {
                themeSpec.isLight
            }

            LaunchedEffect(effectiveIsLight) {
                val style = if (effectiveIsLight) {
                    SystemBarStyle.light(AndroidColor.TRANSPARENT, AndroidColor.TRANSPARENT)
                } else {
                    SystemBarStyle.dark(AndroidColor.TRANSPARENT)
                }
                enableEdgeToEdge(statusBarStyle = style, navigationBarStyle = style)
            }

            if (activePreview != null) {
                RefinePreviewHost(
                    stateId = activePreview,
                    tokens = tokens,
                    onClose = { debugPreviewState = null },
                )
                return@setContent
            }

            val needsLocalNet = LocalNetworkPermission.isRequired() && !hasLocalNet
            val requestLocalNet: () -> Unit = {
                if (LocalNetworkPermission.isRequired()) {
                    localNetLauncher.launch(LocalNetworkPermission.permissionName())
                }
            }
            val needsBluetooth = BluetoothPermissions.isRequired() && !hasBluetooth
            val requestBluetooth: () -> Unit = {
                val perms = BluetoothPermissions.requiredPermissions()
                if (perms.isNotEmpty()) {
                    bluetoothLauncher.launch(perms)
                }
            }

            val updateTextScale: (Float) -> Unit = { newScale ->
                scope.launch { themeRepo.setTextScale(newScale) }
            }

            val activeFeatures = activeDesk?.deviceId?.let { deskFeaturesMap[it] } ?: DeskFeatureFlags()

            LaunchedEffect(desks, deskFeaturesMap, deskLocked) {
                val pairedIds = desks.filter { it.isPaired }.map { it.deviceId }.toSet()
                val conn = deskFinder.activeConnection()
                    ?: anyPairedDesk?.let { deskFinder.connectionFor(it.deviceId) }
                val features = conn?.deviceId?.let { deskFeaturesMap[it] } ?: DeskFeatureFlags()
                val sharedPeer = conn?.let {
                    val st = it.state.value
                    SharedPeerInfo(
                        deviceId = it.deviceId,
                        certFingerprint = it.certificateFingerprint,
                        transport = if (st.isReachable) st.transport else TransportKind.NONE,
                        isPaired = st.isPaired,
                        filesAllowed = features.files,
                    )
                }
                sharedFolderManager.onPeerStateChanged(sharedPeer, pairedIds)

                val viewPeer = conn?.let {
                    val st = it.state.value
                    ViewPeerInfo(
                        deviceId = it.deviceId,
                        certFingerprint = it.certificateFingerprint,
                        transport = if (st.isReachable) st.transport else TransportKind.NONE,
                        isPaired = st.isPaired,
                        isLocked = deskLocked,
                        filesAllowed = features.files,
                        trackpadAllowed = features.trackpadAndTyping,
                    )
                }
                deskViewManager.onPeerStateChanged(viewPeer)
            }

            TigerTheme(spec = themeSpec, textScale = textScale) {
                if (showDeskView) {
                    DeskViewScreen(
                        state = deskViewState,
                        onPress = { button, fx, fy -> deskViewManager.sendPress(button, fx, fy) },
                        onOpenType = {
                            deskViewManager.closeSession()
                            showDeskView = false
                            openTabOverride = DeskTab.TYPE
                        },
                        onReconnect = { deskViewManager.openSession() },
                        onDone = {
                            deskViewManager.closeSession()
                            showDeskView = false
                        },
                        onBackgrounded = {
                            deskViewManager.onBackgrounded()
                        },
                    )
                } else if (showSettings) {
                    PinchTextScaleBox(
                        enabled = true,
                        textScale = textScale,
                        onScaleChange = updateTextScale,
                    ) {
                        SettingsScreen(
                            pairedDesks = desks.filter { it.isPaired },
                            deskFeaturesMap = deskFeaturesMap,
                            onUpdateDeskFeatures = { id, flags ->
                                scope.launch { themeRepo.setDeskFeatures(id, flags) }
                            },
                            onForgetDesk = { id ->
                                deskFinder.forgetDesk(id)
                                scope.launch { themeRepo.clearDeskFeatures(id) }
                            },
                            themeSelection = themeSelection,
                            onSelectTheme = { selection ->
                                scope.launch { themeRepo.setThemeSelection(selection) }
                            },
                            startOnBoot = startOnBoot,
                            onSetStartOnBoot = { enabled ->
                                scope.launch { themeRepo.setStartOnBoot(enabled) }
                            },
                            trackpadSettings = trackpadSettings,
                            onUpdateTrackpadSettings = { updated ->
                                scope.launch { themeRepo.setTrackpadSettings(updated) }
                            },
                            onOpenFindDesk = {
                                manuallyOpenedFindDesk = true
                                showFindDesk = true
                                deskFinder.refresh()
                            },
                            onClose = { showSettings = false },
                        )
                    }
                } else if (showSpeak) {
                    PinchTextScaleBox(
                        enabled = true,
                        textScale = textScale,
                        onScaleChange = updateTextScale,
                    ) {
                        SpeakScreen(
                            deskStatus = deskStatus,
                            connectionProvider = { deskFinder.activeConnection() },
                            micAllowedForDesk = activeFeatures.microphone,
                            onClose = { showSpeak = false },
                        )
                    }
                } else if (showPlainBluetooth) {
                    PlainBluetoothScreen(
                        controller = hidController,
                        trackpadSettings = trackpadSettings,
                        onUpdateTrackpadSettings = { updated ->
                            scope.launch { themeRepo.setTrackpadSettings(updated) }
                        },
                        onRequestBluetoothPermission = requestBluetooth,
                        onBack = { showPlainBluetooth = false },
                    )
                } else if (showFindDesk) {
                    PinchTextScaleBox(
                        enabled = true,
                        textScale = textScale,
                        onScaleChange = updateTextScale,
                    ) {
                        FindDeskScreen(
                            desks = desks,
                            needsLocalNetworkPermission = needsLocalNet,
                            onRequestLocalNetworkPermission = requestLocalNet,
                            onRefresh = { deskFinder.refresh() },
                            onSelectDesk = { desk ->
                                val conn = deskFinder.connectionFor(desk.deviceId) ?: return@FindDeskScreen
                                if (desk.isPaired) {
                                    deskFinder.selectDesk(desk.deviceId)
                                    manuallyOpenedFindDesk = false
                                    showFindDesk = false
                                } else if (desk.pairState == PairingHandler.PairState.NotPaired) {
                                    conn.requestPairing()
                                }
                            },
                            onConfirmMatch = { desk ->
                                val conn = deskFinder.connectionFor(desk.deviceId) ?: return@FindDeskScreen
                                if (desk.pairState == PairingHandler.PairState.RequestedByPeer) {
                                    conn.acceptPairing()
                                }
                            },
                            onRejectMatch = { desk ->
                                deskFinder.connectionFor(desk.deviceId)?.cancelPairing()
                            },
                            onConnectAddress = { host ->
                                deskFinder.connectByAddress(host)
                            },
                            onDismiss = {
                                manuallyOpenedFindDesk = false
                                showFindDesk = false
                            },
                            lookingOverBluetoothToo = hasBluetooth,
                            extraBottomAction = {
                                TigerButton(
                                    text = stringResource(R.string.find_desk_not_answering),
                                    onClick = { showPlainBluetooth = true },
                                    style = TigerButtonStyle.Quiet,
                                    leadingIcon = R.drawable.ic_bluetooth,
                                    modifier = Modifier.fillMaxWidth(),
                                )
                            },
                        )
                    }
                } else {
                    TigerShellRoot(
                        deskStatus = deskStatus,
                        themeSelection = themeSelection,
                        textScale = textScale,
                        onTextScaleChange = updateTextScale,
                        requestedTab = openTabOverride,
                        onClearRequestedTab = { openTabOverride = null },
                        transfers = transfers,
                        onPickFiles = { filePickerLauncher.launch(arrayOf("*/*")) },
                        onCancelTransfer = { id -> fileManager.cancelTransfer(id) },
                        onSendOverBluetoothAnyway = { id -> fileManager.sendWaitingOverBluetooth(id) },
                        onRetryTransfer = { id -> fileManager.retryTransfer(id) },
                        onOpenReceivedFile = { item ->
                            val u = item.uriString ?: return@TigerShellRoot
                            ReceivedFileStorage.openFile(
                                this@MainActivity,
                                Uri.parse(u),
                                ReceivedFileStorage.mimeTypeFor(item.name),
                            )
                        },
                        arrivals = arrivals,
                        autoKeepKinds = autoKeepKinds,
                        onKeepArrivalOnDesk = { id -> arrivalsManager.keepOnDesk(id) },
                        onFetchArrivalFromDesk = { id -> arrivalsManager.fetchFromDesk(id) },
                        onAlwaysKeepKind = { kind, id -> arrivalsManager.enableAutoKeepForKind(kind, id) },
                        onToggleAutoKeepKind = { kind -> arrivalsManager.toggleAutoKeepKind(kind) },
                        deskNotices = deskNotices,
                        onDeskNoticeAction = { id, action -> noticeManager.triggerAction(id, action) },
                        onDeskNoticeDismiss = { id -> noticeManager.dismissNotice(id) },
                        deskCommands = deskCommands,
                        onRunDeskCommand = { key -> controlManager.runCommand(key) },
                        onRefreshDeskCommands = { controlManager.requestCommandList() },
                        isRinging = isRinging,
                        onStopRinging = { controlManager.stopRinging() },
                        trackpadSettings = trackpadSettings,
                        inputSender = inputSender,
                        onUpdateTrackpadSettings = { updated ->
                            scope.launch { themeRepo.setTrackpadSettings(updated) }
                        },
                        terminalMode = terminalMode,
                        onSetTerminalMode = { enabled ->
                            scope.launch { themeRepo.setTerminalMode(enabled) }
                        },
                        pinnedSnippets = pinnedSnippets,
                        onTogglePinSnippet = { text ->
                            scope.launch {
                                themeRepo.setPinnedSnippets(TypingHistory.togglePinned(pinnedSnippets, text))
                            }
                        },
                        recentSent = recentSent,
                        onRecordRecentSent = { text ->
                            recentSent = TypingHistory.recordRecent(recentSent, text)
                        },
                        onRegisterVolumeClick = { active ->
                            volumeClickHandler = if (active && trackpadSettings.volumeKeysClick) {
                                { isUp ->
                                    if (deskStatus.isConnected) {
                                        if (isUp) inputSender.singleClick() else inputSender.rightClick()
                                        true
                                    } else {
                                        false
                                    }
                                }
                            } else {
                                null
                            }
                        },
                        needsLocalNetworkPermission = needsLocalNet,
                        onRequestLocalNetworkPermission = requestLocalNet,
                        needsBluetoothPermission = needsBluetooth,
                        onRequestBluetoothPermission = requestBluetooth,
                        deskIsWifiOnly = deskIsWifiOnly,
                        showBatteryStopBanner = !batteryBannerDismissed &&
                            BackgroundHelper.shouldShowBatteryStopBanner(this@MainActivity),
                        onOpenBatterySettings = { BackgroundHelper.openBatterySettings(this@MainActivity) },
                        onDismissBatteryBanner = {
                            batteryBannerDismissed = true
                            BackgroundHelper.dismissBatteryStopBanner(this@MainActivity)
                        },
                        startOnBoot = startOnBoot,
                        onSetStartOnBoot = { enabled ->
                            scope.launch { themeRepo.setStartOnBoot(enabled) }
                        },
                        onOpenFindDesk = {
                            manuallyOpenedFindDesk = true
                            showFindDesk = true
                            deskFinder.refresh()
                        },
                        onLookAgain = { deskFinder.refresh() },
                        onOpenSpeak = { showSpeak = true },
                        onOpenSettings = { showSettings = true },
                        onOpenDeskView = {
                            showDeskView = true
                            deskViewManager.openSession()
                        },
                        sharedState = sharedState,
                        onSharedSelectItem = { item -> sharedFolderManager.selectItem(item) },
                        onSharedDownloadFolder = { folder -> sharedFolderManager.downloadFolder(folder) },
                        onSharedStopDownload = { sharedFolderManager.stopDownload() },
                        onSharedNavigateBreadcrumb = { idx -> sharedFolderManager.navigateToBreadcrumb(idx) },
                        onSharedConfirmChanged = { item -> sharedFolderManager.confirmChangedItem(item) },
                        onSharedDismissChanged = { sharedFolderManager.dismissChangedItemPrompt() },
                        activeFeatures = activeFeatures,
                        onSelectTheme = { selection ->
                            scope.launch { themeRepo.setThemeSelection(selection) }
                        },
                    )
                }
            }
        }
    }

    companion object {
        const val EXTRA_OPEN_TAB = "open_tab"
        const val EXTRA_STOP_RINGING = "stop_ringing"
        const val EXTRA_DEBUG_STATE = "state"
    }
}
