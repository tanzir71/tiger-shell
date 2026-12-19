/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.BuildConfig
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.ArrivalEntry
import com.tanziro.tigershell.desk.ArrivalKind
import com.tanziro.tigershell.desk.DeskCommand
import com.tanziro.tigershell.desk.DeskFeatureFlags
import com.tanziro.tigershell.desk.DeskNotice
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.DeskTab
import com.tanziro.tigershell.desk.FileTransferItem
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.TigerThemeId
import com.tanziro.tigershell.desk.TrackpadSettings
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskInputSender
import com.tanziro.tigershell.ui.kit.DeskKeySink
import com.tanziro.tigershell.ui.kit.DeskKeyStrip
import com.tanziro.tigershell.ui.kit.PinchTextScaleBox
import com.tanziro.tigershell.ui.kit.TigerBottomBar
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerField
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerKey
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerSheet
import com.tanziro.tigershell.ui.kit.TigerSwitch
import com.tanziro.tigershell.ui.kit.TigerTile
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale

@Composable
fun TigerShellRoot(
    deskStatus: DeskStatus,
    themeSelection: ThemeSelection,
    textScale: Float = 1f,
    onTextScaleChange: (Float) -> Unit = {},
    requestedTab: DeskTab? = null,
    onClearRequestedTab: () -> Unit = {},
    transfers: List<FileTransferItem> = emptyList(),
    onPickFiles: () -> Unit = {},
    onCancelTransfer: (String) -> Unit = {},
    onSendOverBluetoothAnyway: (String) -> Unit = {},
    onOpenReceivedFile: (FileTransferItem) -> Unit = {},
    arrivals: List<ArrivalEntry> = emptyList(),
    autoKeepKinds: Set<ArrivalKind> = emptySet(),
    onKeepArrivalOnDesk: (String) -> Unit = {},
    onFetchArrivalFromDesk: (String) -> Unit = {},
    onAlwaysKeepKind: (ArrivalKind, String) -> Unit = { _, _ -> },
    onToggleAutoKeepKind: (ArrivalKind) -> Unit = {},
    deskNotices: List<DeskNotice> = emptyList(),
    onDeskNoticeAction: (String, String) -> Unit = { _, _ -> },
    onDeskNoticeDismiss: (String) -> Unit = {},
    deskCommands: List<DeskCommand> = emptyList(),
    onRunDeskCommand: (String) -> Unit = {},
    onRefreshDeskCommands: () -> Unit = {},
    isRinging: Boolean = false,
    onStopRinging: () -> Unit = {},
    trackpadSettings: TrackpadSettings = TrackpadSettings(),
    inputSender: DeskInputSender? = null,
    onUpdateTrackpadSettings: (TrackpadSettings) -> Unit = {},
    terminalMode: Boolean = false,
    onSetTerminalMode: (Boolean) -> Unit = {},
    pinnedSnippets: List<String> = emptyList(),
    onTogglePinSnippet: (String) -> Unit = {},
    recentSent: List<String> = emptyList(),
    onRecordRecentSent: (String) -> Unit = {},
    onRegisterVolumeClick: (Boolean) -> Unit = {},
    needsLocalNetworkPermission: Boolean = false,
    onRequestLocalNetworkPermission: () -> Unit = {},
    needsBluetoothPermission: Boolean = false,
    onRequestBluetoothPermission: () -> Unit = {},
    deskIsWifiOnly: Boolean = false,
    isBackgroundRestricted: Boolean = false,
    onOpenBatterySettings: () -> Unit = {},
    startOnBoot: Boolean = false,
    onSetStartOnBoot: (Boolean) -> Unit = {},
    onOpenFindDesk: () -> Unit = {},
    onOpenSpeak: () -> Unit = {},
    onOpenSettings: () -> Unit = {},
    activeFeatures: DeskFeatureFlags = DeskFeatureFlags(),
    onSelectTheme: (ThemeSelection) -> Unit,
) {
    var currentTab by rememberSaveable { mutableStateOf(DeskTab.TRACKPAD) }
    val colours = TigerTheme.colours

    LaunchedEffect(requestedTab) {
        if (requestedTab != null) {
            currentTab = requestedTab
            onClearRequestedTab()
        }
    }

    LaunchedEffect(currentTab, trackpadSettings.volumeKeysClick, deskStatus.isConnected) {
        onRegisterVolumeClick(currentTab == DeskTab.TRACKPAD)
    }

    val trackpadSink = remember(inputSender) {
        object : TrackpadSink {
            override fun onMove(dx: Float, dy: Float) {
                inputSender?.move(dx, dy)
            }

            override fun onScroll(dx: Float, dy: Float) {
                inputSender?.scroll(dx, dy)
            }

            override fun onClick() {
                inputSender?.singleClick()
            }

            override fun onRightClick() {
                inputSender?.rightClick()
            }

            override fun onMiddleClick() {
                inputSender?.middleClick()
            }

            override fun onDragStart() {
                inputSender?.singleHold()
            }

            override fun onDragEnd() {
                inputSender?.singleRelease()
            }

            override fun onQuickKey(specialKey: Int?, ctrl: Boolean, alt: Boolean, superKey: Boolean) {
                inputSender?.sendKey(specialKey = specialKey, ctrl = ctrl, alt = alt, superKey = superKey)
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow)
            .windowInsetsPadding(WindowInsets.statusBars),
    ) {
        PinchTextScaleBox(
            enabled = currentTab != DeskTab.TRACKPAD,
            textScale = textScale,
            onScaleChange = onTextScaleChange,
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth(),
        ) {
            val lockCommand = deskCommands.firstOrNull { it.name.contains("lock", ignoreCase = true) }
            when (currentTab) {
                DeskTab.TRACKPAD -> TrackpadScreen(
                    deskStatus = deskStatus,
                    settings = trackpadSettings,
                    sink = trackpadSink,
                    onUpdateSettings = onUpdateTrackpadSettings,
                    headerActionLabel = lockCommand?.name,
                    onHeaderAction = lockCommand?.let { cmd -> { onRunDeskCommand(cmd.key) } },
                    enabledOverride = deskStatus.isConnected && activeFeatures.trackpadAndTyping,
                )
                DeskTab.TYPE -> TypeScreen(
                    deskStatus = if (activeFeatures.trackpadAndTyping) deskStatus else deskStatus.copy(transport = TransportKind.NONE),
                    inputSender = inputSender,
                    terminalMode = terminalMode,
                    onSetTerminalMode = onSetTerminalMode,
                    pinnedSnippets = pinnedSnippets,
                    onTogglePin = onTogglePinSnippet,
                    recentInMemory = recentSent,
                    onRecordRecent = onRecordRecentSent,
                    onOpenVoice = onOpenSpeak,
                    keyStripContent = {
                        DeskKeyStrip(
                            enabled = deskStatus.isConnected && activeFeatures.trackpadAndTyping,
                            terminalMode = terminalMode,
                            sink = remember(inputSender) {
                                object : DeskKeySink {
                                    override fun sendKey(
                                        key: String?,
                                        specialKey: Int?,
                                        ctrl: Boolean,
                                        alt: Boolean,
                                        shift: Boolean,
                                        superKey: Boolean,
                                    ) {
                                        inputSender?.sendKey(
                                            key = key,
                                            specialKey = specialKey,
                                            ctrl = ctrl,
                                            alt = alt,
                                            shift = shift,
                                            superKey = superKey,
                                        )
                                    }
                                }
                            },
                        )
                    },
                )
                DeskTab.FILES -> FilesScreen(
                    deskStatus = if (activeFeatures.files) deskStatus else deskStatus.copy(transport = TransportKind.NONE),
                    transfers = transfers,
                    onPickFiles = onPickFiles,
                    onCancelTransfer = onCancelTransfer,
                    onSendOverBluetoothAnyway = onSendOverBluetoothAnyway,
                    onOpenReceivedFile = onOpenReceivedFile,
                    arrivalsContent = {
                        ArrivalsSection(
                            deskConnected = deskStatus.isConnected && activeFeatures.files,
                            arrivals = arrivals,
                            autoKeepKinds = autoKeepKinds,
                            onKeepOnDesk = onKeepArrivalOnDesk,
                            onFetchFromDesk = onFetchArrivalFromDesk,
                            onAlwaysForKind = onAlwaysKeepKind,
                            onToggleAutoKeepKind = onToggleAutoKeepKind,
                        )
                    },
                )
                DeskTab.DESK -> DeskShell(
                    deskStatus = deskStatus,
                    themeSelection = themeSelection,
                    deskNotices = if (activeFeatures.notices) deskNotices else emptyList(),
                    onDeskNoticeAction = onDeskNoticeAction,
                    onDeskNoticeDismiss = onDeskNoticeDismiss,
                    deskCommands = deskCommands,
                    onRunDeskCommand = onRunDeskCommand,
                    onRefreshDeskCommands = onRefreshDeskCommands,
                    needsLocalNetworkPermission = needsLocalNetworkPermission,
                    onRequestLocalNetworkPermission = onRequestLocalNetworkPermission,
                    needsBluetoothPermission = needsBluetoothPermission,
                    onRequestBluetoothPermission = onRequestBluetoothPermission,
                    deskIsWifiOnly = deskIsWifiOnly,
                    isBackgroundRestricted = isBackgroundRestricted,
                    onOpenBatterySettings = onOpenBatterySettings,
                    startOnBoot = startOnBoot,
                    onSetStartOnBoot = onSetStartOnBoot,
                    onOpenFindDesk = onOpenFindDesk,
                    onOpenSettings = onOpenSettings,
                    onSelectTheme = onSelectTheme,
                )
            }
        }
        TigerBottomBar(
            current = currentTab,
            onSelect = { currentTab = it },
        )
    }

    if (isRinging) {
        TigerSheet(
            visible = true,
            title = stringResource(R.string.ring_phone_title),
            onDismiss = onStopRinging,
        ) {
            BasicText(
                text = stringResource(R.string.ring_phone_body),
                style = TigerTheme.type.body.copy(color = colours.textSecondary),
            )
            Spacer(Modifier.height(12.dp))
            TigerButton(
                text = stringResource(R.string.ring_phone_stop),
                onClick = onStopRinging,
                style = TigerButtonStyle.Primary,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

@Composable
fun ScreenHeader(
    title: String,
    deskStatus: DeskStatus,
    trailing: (@Composable () -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val statusText = when (deskStatus.transport) {
        TransportKind.WIFI -> stringResource(R.string.status_connected_wifi)
        TransportKind.BLUETOOTH -> stringResource(R.string.status_connected_bluetooth)
        TransportKind.BOTH -> stringResource(R.string.status_connected_both)
        TransportKind.NONE -> stringResource(R.string.status_no_desk)
    }
    val dotColour = if (deskStatus.isConnected) colours.stateOk else colours.textTertiary

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(2.dp),
        ) {
            BasicText(
                text = title,
                style = TigerTheme.type.title.copy(color = colours.textPrimary),
            )
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(7.dp)
                        .clip(CircleShape)
                        .background(dotColour),
                )
                BasicText(
                    text = statusText,
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                )
            }
        }
        if (trailing != null) {
            trailing()
        }
    }
}

@Composable
private fun TrackpadShell(deskStatus: DeskStatus) {
    val colours = TigerTheme.colours
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(bottom = 12.dp),
    ) {
        ScreenHeader(
            title = deskStatus.deskName ?: stringResource(R.string.trackpad_title),
            deskStatus = deskStatus,
        )
        Box(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp)
                .clip(TigerTheme.shapes.card)
                .background(colours.surfaceRaised),
        ) {
            val dotColour = colours.lineHairline
            Canvas(modifier = Modifier.fillMaxSize()) {
                val step = 22.dp.toPx()
                var x = step
                while (x < size.width - step / 2f) {
                    var y = step
                    while (y < size.height - step / 2f) {
                        drawCircle(color = dotColour, radius = 1.5.dp.toPx(), center = Offset(x, y))
                        y += step
                    }
                    x += step
                }
            }
            BasicText(
                text = if (deskStatus.isConnected) {
                    stringResource(R.string.trackpad_hint)
                } else {
                    stringResource(R.string.trackpad_not_connected)
                },
                style = TigerTheme.type.body.copy(color = colours.textSecondary),
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(16.dp),
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            TigerButton(
                text = stringResource(R.string.trackpad_click),
                onClick = {},
                style = TigerButtonStyle.Quiet,
                enabled = deskStatus.isConnected,
                modifier = Modifier.weight(1f),
            )
            TigerButton(
                text = stringResource(R.string.trackpad_right_click),
                onClick = {},
                style = TigerButtonStyle.Quiet,
                enabled = deskStatus.isConnected,
                modifier = Modifier.weight(1f),
            )
        }
        Spacer(Modifier.height(8.dp))
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            val quickKeys = listOf(
                R.string.key_esc,
                R.string.key_tab,
                R.string.key_ctrl,
                R.string.key_alt,
                R.string.key_super,
            )
            for (labelRes in quickKeys) {
                TigerKey(
                    label = stringResource(labelRes),
                    onClick = {},
                    enabled = deskStatus.isConnected,
                    modifier = Modifier.weight(1f),
                )
            }
        }
    }
}

@Composable
private fun TypeShell(deskStatus: DeskStatus) {
    var draft by remember { mutableStateOf("") }
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(bottom = 12.dp),
    ) {
        ScreenHeader(
            title = stringResource(R.string.type_title),
            deskStatus = deskStatus,
        )
        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            TigerField(
                value = draft,
                onValueChange = { draft = it },
                placeholder = stringResource(R.string.type_placeholder),
                minLines = 6,
                modifier = Modifier.weight(1f),
            )
            if (!deskStatus.isConnected) {
                TigerNotice(
                    title = stringResource(R.string.type_not_connected),
                    tone = TigerNoticeTone.Neutral,
                )
            }
            TigerButton(
                text = stringResource(R.string.type_send),
                onClick = {},
                enabled = deskStatus.isConnected && draft.isNotEmpty(),
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

@Composable
private fun FilesShell(deskStatus: DeskStatus) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(bottom = 12.dp),
    ) {
        ScreenHeader(
            title = stringResource(R.string.files_title),
            deskStatus = deskStatus,
        )
        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.SpaceBetween,
        ) {
            TigerNotice(
                title = stringResource(R.string.files_empty_title),
                body = stringResource(R.string.files_empty_body),
                tone = TigerNoticeTone.Neutral,
            )
            TigerButton(
                text = stringResource(R.string.files_send_button),
                onClick = {},
                leadingIcon = R.drawable.ic_plus,
                enabled = deskStatus.isConnected,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

@Composable
private fun DeskShell(
    deskStatus: DeskStatus,
    themeSelection: ThemeSelection,
    deskNotices: List<DeskNotice>,
    onDeskNoticeAction: (String, String) -> Unit,
    onDeskNoticeDismiss: (String) -> Unit,
    deskCommands: List<DeskCommand>,
    onRunDeskCommand: (String) -> Unit,
    onRefreshDeskCommands: () -> Unit,
    needsLocalNetworkPermission: Boolean,
    onRequestLocalNetworkPermission: () -> Unit,
    needsBluetoothPermission: Boolean,
    onRequestBluetoothPermission: () -> Unit,
    deskIsWifiOnly: Boolean,
    isBackgroundRestricted: Boolean,
    onOpenBatterySettings: () -> Unit,
    startOnBoot: Boolean,
    onSetStartOnBoot: (Boolean) -> Unit,
    onOpenFindDesk: () -> Unit,
    onOpenSettings: () -> Unit,
    onSelectTheme: (ThemeSelection) -> Unit,
) {
    val colours = TigerTheme.colours
    val activeThemeId = TigerTheme.themeId
    val activeThemeLabel = when (activeThemeId) {
        TigerThemeId.MONSOON -> stringResource(R.string.theme_monsoon)
        TigerThemeId.PADMA -> stringResource(R.string.theme_padma)
        TigerThemeId.JONAKI -> stringResource(R.string.theme_jonaki)
        TigerThemeId.NEEL -> stringResource(R.string.theme_neel)
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(bottom = 16.dp),
    ) {
        ScreenHeader(
            title = deskStatus.deskName ?: stringResource(R.string.desk_title),
            deskStatus = deskStatus,
            trailing = {
                TigerButton(
                    text = stringResource(R.string.settings_title),
                    onClick = onOpenSettings,
                    style = TigerButtonStyle.Quiet,
                    leadingIcon = R.drawable.ic_gear_six,
                )
            },
        )
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (needsLocalNetworkPermission) {
                TigerNotice(
                    title = stringResource(R.string.perm_local_network_title),
                    body = stringResource(R.string.perm_local_network_reason),
                    tone = TigerNoticeTone.Warn,
                    actions = {
                        TigerButton(
                            text = stringResource(R.string.perm_allow),
                            onClick = onRequestLocalNetworkPermission,
                            style = TigerButtonStyle.Primary,
                        )
                    },
                )
            }

            if (needsBluetoothPermission) {
                TigerNotice(
                    title = stringResource(R.string.perm_bluetooth_title),
                    body = stringResource(R.string.perm_bluetooth_reason),
                    tone = TigerNoticeTone.Warn,
                    actions = {
                        TigerButton(
                            text = stringResource(R.string.perm_allow),
                            onClick = onRequestBluetoothPermission,
                            style = TigerButtonStyle.Primary,
                        )
                    },
                )
            }

            if (deskIsWifiOnly && deskStatus.transport == TransportKind.WIFI) {
                TigerNotice(
                    title = stringResource(R.string.desk_wifi_only_notice),
                    tone = TigerNoticeTone.Neutral,
                )
            }

            if (isBackgroundRestricted && deskStatus.isConnected) {
                TigerNotice(
                    title = stringResource(R.string.bg_restricted_title),
                    body = stringResource(R.string.bg_restricted_body),
                    tone = TigerNoticeTone.Warn,
                    actions = {
                        TigerButton(
                            text = stringResource(R.string.bg_open_settings),
                            onClick = onOpenBatterySettings,
                            style = TigerButtonStyle.Quiet,
                        )
                    },
                )
            }

            if (!deskStatus.isConnected) {
                TigerNotice(
                    title = stringResource(R.string.desk_pair_notice_title),
                    body = stringResource(R.string.desk_pair_notice_body),
                    tone = TigerNoticeTone.Neutral,
                    actions = {
                        TigerButton(
                            text = stringResource(R.string.desk_find_action),
                            onClick = onOpenFindDesk,
                            style = TigerButtonStyle.Primary,
                        )
                    },
                )
            } else {
                TigerRow(
                    title = stringResource(R.string.desk_find_action),
                    leadingIcon = R.drawable.ic_magnifying_glass,
                    onClick = onOpenFindDesk,
                    trailing = {
                        TigerIcon(
                            resId = R.drawable.ic_caret_right,
                            size = 18.dp,
                            tint = colours.textTertiary,
                        )
                    },
                )
            }

            if (deskNotices.isNotEmpty()) {
                BasicText(
                    text = stringResource(R.string.notices_section_title),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 4.dp),
                )
                for (notice in deskNotices) {
                    TigerTile(modifier = Modifier.fillMaxWidth()) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            BasicText(
                                text = notice.title.ifBlank { notice.appName },
                                style = TigerTheme.type.section.copy(color = colours.textPrimary),
                                modifier = Modifier.weight(1f),
                            )
                            TigerButton(
                                text = stringResource(R.string.notices_dismiss),
                                onClick = { onDeskNoticeDismiss(notice.id) },
                                style = TigerButtonStyle.Quiet,
                            )
                        }
                        if (notice.text.isNotBlank()) {
                            Spacer(Modifier.height(6.dp))
                            BasicText(
                                text = notice.text,
                                style = TigerTheme.type.body.copy(color = colours.textSecondary),
                            )
                        }
                        if (notice.actions.isNotEmpty()) {
                            Spacer(Modifier.height(10.dp))
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                notice.actions.forEachIndexed { idx, actionName ->
                                    TigerButton(
                                        text = actionName,
                                        onClick = { onDeskNoticeAction(notice.id, actionName) },
                                        style = if (idx == 0) TigerButtonStyle.Primary else TigerButtonStyle.Quiet,
                                        modifier = Modifier.fillMaxWidth(),
                                    )
                                }
                            }
                        }
                    }
                }
            }

            BasicText(
                text = stringResource(R.string.desk_status_section),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 4.dp),
            )
            TigerTile(modifier = Modifier.fillMaxWidth()) {
                val bn = isBanglaLocale()
                val batteryValue = when {
                    deskStatus.batteryPercent == null -> stringResource(R.string.desk_battery_unknown)
                    deskStatus.batteryCharging -> LocaleDigits.localize(
                        stringResource(R.string.desk_battery_charging, deskStatus.batteryPercent!!),
                        bn,
                    )
                    else -> LocaleDigits.localize(
                        stringResource(R.string.desk_battery_percent, deskStatus.batteryPercent!!),
                        bn,
                    )
                }
                StatusLine(
                    label = stringResource(R.string.desk_battery_label),
                    value = batteryValue,
                )
                Spacer(Modifier.height(10.dp))
                val connectionValue = when (deskStatus.transport) {
                    TransportKind.WIFI -> stringResource(R.string.desk_connection_wifi)
                    TransportKind.BLUETOOTH -> stringResource(R.string.desk_connection_bluetooth)
                    TransportKind.BOTH -> stringResource(R.string.desk_connection_both)
                    TransportKind.NONE -> stringResource(R.string.desk_connection_waiting)
                }
                StatusLine(
                    label = stringResource(R.string.desk_connection_label),
                    value = connectionValue,
                )
                Spacer(Modifier.height(10.dp))
                StatusLine(
                    label = stringResource(R.string.desk_theme_label),
                    value = activeThemeLabel,
                )
                Spacer(Modifier.height(10.dp))
                StatusLine(
                    label = stringResource(R.string.desk_version_label),
                    value = LocaleDigits.localize(BuildConfig.VERSION_NAME, bn),
                )
            }

            // Quick commands offered by the desk, by name only (never shows or sends shell command lines)
            if (deskStatus.isConnected) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(top = 4.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    BasicText(
                        text = stringResource(R.string.desk_commands_section),
                        style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    )
                    TigerButton(
                        text = stringResource(R.string.desk_commands_refresh),
                        onClick = onRefreshDeskCommands,
                        style = TigerButtonStyle.Quiet,
                    )
                }
                if (deskCommands.isEmpty()) {
                    TigerNotice(
                        title = stringResource(R.string.desk_commands_empty),
                        tone = TigerNoticeTone.Neutral,
                    )
                } else {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        for (cmd in deskCommands) {
                            TigerRow(
                                title = cmd.name,
                                leadingIcon = iconForCommandName(cmd.name),
                                leadingTint = colours.accentBase,
                                onClick = { onRunDeskCommand(cmd.key) },
                                trailing = {
                                    TigerIcon(
                                        resId = R.drawable.ic_play,
                                        size = 16.dp,
                                        tint = colours.textTertiary,
                                    )
                                },
                            )
                        }
                    }
                }
            }

            TigerRow(
                title = stringResource(R.string.setting_start_on_boot),
                subtitle = stringResource(R.string.setting_start_on_boot_sub),
                leadingIcon = R.drawable.ic_power,
                onClick = { onSetStartOnBoot(!startOnBoot) },
                trailing = {
                    TigerSwitch(
                        checked = startOnBoot,
                        onCheckedChange = onSetStartOnBoot,
                    )
                },
            )

            BasicText(
                text = stringResource(R.string.theme_section_title),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 4.dp),
            )

            val themeOptions = listOf(
                Triple(
                    ThemeSelection.FOLLOW_DESK,
                    R.string.theme_follow_desk,
                    R.string.theme_follow_desk_sub,
                ),
                Triple(ThemeSelection.MONSOON, R.string.theme_monsoon, R.string.theme_monsoon_line),
                Triple(ThemeSelection.PADMA, R.string.theme_padma, R.string.theme_padma_line),
                Triple(ThemeSelection.JONAKI, R.string.theme_jonaki, R.string.theme_jonaki_line),
                Triple(ThemeSelection.NEEL, R.string.theme_neel, R.string.theme_neel_line),
            )
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for ((selection, titleRes, subRes) in themeOptions) {
                    val isSelected = themeSelection == selection
                    TigerRow(
                        title = stringResource(titleRes),
                        subtitle = stringResource(subRes),
                        leadingIcon = R.drawable.ic_palette,
                        selected = isSelected,
                        onClick = { onSelectTheme(selection) },
                        trailing = {
                            if (isSelected) {
                                TigerIcon(
                                    resId = R.drawable.ic_check,
                                    size = 18.dp,
                                    tint = colours.accentBase,
                                )
                            }
                        },
                    )
                }
            }
        }
    }
}

@Composable
private fun StatusLine(label: String, value: String) {
    val colours = TigerTheme.colours
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BasicText(
            text = label,
            style = TigerTheme.type.body.copy(color = colours.textSecondary),
            modifier = Modifier.weight(1f),
        )
        BasicText(
            text = value,
            style = TigerTheme.type.bodyMedium.copy(color = colours.textPrimary),
        )
    }
}

private fun iconForCommandName(name: String): Int {
    val lower = name.lowercase()
    return when {
        "lock" in lower -> R.drawable.ic_lock_simple
        "theme" in lower -> R.drawable.ic_palette
        "arrange" in lower || "window" in lower -> R.drawable.ic_layout
        "capture" in lower || "screen" in lower || "shot" in lower -> R.drawable.ic_camera
        "ring" in lower || "bell" in lower || "ping" in lower -> R.drawable.ic_bell
        else -> R.drawable.ic_lightning
    }
}
