/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.refine

import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskNotice
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.DeskTab
import com.tanziro.tigershell.desk.FileTransferItem
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.TigerThemeId
import com.tanziro.tigershell.desk.TigerTokenSet
import com.tanziro.tigershell.desk.TransferDirection
import com.tanziro.tigershell.desk.TransferStatus
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskConnectionState
import com.tanziro.tigershell.link.kde.PairingHandler
import com.tanziro.tigershell.ui.screens.FindDeskScreen
import com.tanziro.tigershell.ui.screens.PermissionPromptScreen
import com.tanziro.tigershell.ui.screens.SpeakScreen
import com.tanziro.tigershell.ui.screens.TigerShellRoot
import com.tanziro.tigershell.ui.screens.openAppPermissionsSettings
import com.tanziro.tigershell.ui.theme.TigerTheme

/**
 * Debug-only preview host triggered via:
 * `adb shell am start -n com.tanziro.tigershell/.MainActivity --es state R21.1` ... `R21.12`
 *
 * Lives strictly in `src/debug/` so release builds never compile or ship this entry point.
 */
fun previewThemeIsLight(stateId: String?): Boolean =
    stateId.equals("R21.12", ignoreCase = true)

@Composable
fun RefinePreviewHost(
    stateId: String,
    tokens: TigerTokenSet,
    onClose: () -> Unit,
) {
    val normalized = stateId.trim().uppercase()
    val themeId = if (normalized == "R21.12") TigerThemeId.PADMA else TigerThemeId.MONSOON
    val context = LocalContext.current

    TigerTheme(spec = tokens[themeId], textScale = 1f) {
        val colours = TigerTheme.colours
        when (normalized) {
            "R21.1" -> FindDeskScreen(
                desks = emptyList(),
                needsLocalNetworkPermission = false,
                onRequestLocalNetworkPermission = {},
                onRefresh = {},
                onSelectDesk = {},
                onConfirmMatch = {},
                onRejectMatch = {},
                onConnectAddress = {},
                onDismiss = onClose,
                lookingOverBluetoothToo = true,
                initialFallbackVisible = true,
            )

            "R21.2" -> FindDeskScreen(
                desks = listOf(
                    DeskConnectionState(
                        deviceId = "preview-desk-1",
                        name = "Tanzir\u2019s stick",
                        deviceType = "laptop",
                        protocolVersion = 8,
                        transport = TransportKind.WIFI,
                        pairState = PairingHandler.PairState.RequestedByPeer,
                        isReachable = true,
                        verificationCode = "4F2A91C7",
                    ),
                ),
                needsLocalNetworkPermission = false,
                onRequestLocalNetworkPermission = {},
                onRefresh = {},
                onSelectDesk = {},
                onConfirmMatch = {},
                onRejectMatch = {},
                onConnectAddress = {},
                onDismiss = onClose,
                networkNameHint = "Home 5G",
            )

            "R21.3" -> FindDeskScreen(
                desks = emptyList(),
                needsLocalNetworkPermission = false,
                onRequestLocalNetworkPermission = {},
                onRefresh = {},
                onSelectDesk = {},
                onConfirmMatch = {},
                onRejectMatch = {},
                onConnectAddress = {},
                onDismiss = onClose,
                initialCodeMismatch = true,
            )

            "R21.4" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.NONE,
                    isPaired = true,
                    lastSeenTime = "16:10",
                ),
                themeSelection = ThemeSelection.MONSOON,
                transfers = listOf(
                    FileTransferItem(
                        id = "w1",
                        name = "capture.pcap",
                        sizeBytes = 12L * 1024L * 1024L,
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.WAITING_WIFI,
                    ),
                    FileTransferItem(
                        id = "w2",
                        name = "notes.md",
                        sizeBytes = 42L * 1024L,
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.WAITING_WIFI,
                    ),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.TRACKPAD,
            )

            "R21.5" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.BLUETOOTH,
                    isPaired = true,
                ),
                themeSelection = ThemeSelection.MONSOON,
                transfers = listOf(
                    FileTransferItem(
                        id = "bt1",
                        name = "rack.jpg",
                        sizeBytes = (3.1 * 1024.0 * 1024.0).toLong(),
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.WAITING_WIFI,
                        awaitingBluetoothConfirm = true,
                    ),
                    FileTransferItem(
                        id = "bt2",
                        name = "disk.img",
                        sizeBytes = (4.1 * 1024.0 * 1024.0 * 1024.0).toLong(),
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.WAITING_WIFI,
                        awaitingBluetoothConfirm = true,
                    ),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.FILES,
            )

            "R21.6" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                    isLocked = true,
                ),
                themeSelection = ThemeSelection.MONSOON,
                deskNotices = listOf(
                    DeskNotice(id = "n1", deskId = "preview-desk-1", appName = "Slate", title = "Saved", text = "Router report"),
                    DeskNotice(id = "n2", deskId = "preview-desk-1", appName = "Terminal", title = "Scan done", text = "12 hosts"),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.TRACKPAD,
            )

            "R21.7" -> PermissionPromptScreen(
                headerTitle = stringResource(R.string.perm_photos_header),
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                    latencyMs = 8,
                ),
                iconRes = R.drawable.ic_image,
                iconTint = colours.accentBase,
                headline = stringResource(R.string.perm_photos_ask_title),
                body = stringResource(R.string.perm_photos_ask_body),
                primaryLabel = stringResource(R.string.perm_continue),
                secondaryLabel = stringResource(R.string.perm_not_now),
                onPrimary = {},
                onSecondary = onClose,
            )

            "R21.8" -> PermissionPromptScreen(
                headerTitle = stringResource(R.string.perm_photos_header),
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                    latencyMs = 8,
                ),
                iconRes = R.drawable.ic_lock_simple,
                iconTint = colours.textTertiary,
                headline = stringResource(R.string.perm_photos_off_title),
                body = stringResource(R.string.perm_photos_off_body),
                primaryLabel = stringResource(R.string.perm_open_settings),
                secondaryLabel = stringResource(R.string.perm_leave_it_off),
                onPrimary = { openAppPermissionsSettings(context) },
                onSecondary = onClose,
            )

            "R21.9" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                ),
                themeSelection = ThemeSelection.MONSOON,
                transfers = List(3) { idx ->
                    FileTransferItem(
                        id = "t$idx",
                        name = "file-$idx.pdf",
                        sizeBytes = 1024L,
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.DONE,
                        onPhone = true,
                        onDesk = true,
                    )
                },
                showBatteryStopBanner = true,
                onSelectTheme = {},
                initialTab = DeskTab.DESK,
                homeTypeTarget = "Slate, Router report",
                homeCompact = true,
            )

            "R21.10" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                    speedLabel = "42 MB/s",
                ),
                themeSelection = ThemeSelection.MONSOON,
                transfers = listOf(
                    FileTransferItem(
                        id = "f1",
                        name = "router-manual.pdf",
                        sizeBytes = 18L * 1024L * 1024L,
                        transferredBytes = 11L * 1024L * 1024L,
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.IN_PROGRESS,
                        progress = 61,
                    ),
                    FileTransferItem(
                        id = "f2",
                        name = "rack.jpg",
                        sizeBytes = (3.1 * 1024.0 * 1024.0).toLong(),
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.DONE,
                        progress = 100,
                        onPhone = true,
                        onDesk = true,
                    ),
                    FileTransferItem(
                        id = "f3",
                        name = "disk.img",
                        sizeBytes = (4.1 * 1024.0 * 1024.0 * 1024.0).toLong(),
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.FAILED,
                        failureReason = stringResource(R.string.files_not_enough_room),
                    ),
                    FileTransferItem(
                        id = "f4",
                        name = "notes.md",
                        sizeBytes = 24L * 1024L,
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.IN_PROGRESS,
                        linkDroppedResuming = true,
                    ),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.FILES,
            )

            "R21.11" -> SpeakScreen(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                ),
                connectionProvider = { null },
                micAllowedForDesk = true,
                onClose = onClose,
                targetSubtitle = "Into Slate, Router report",
                initialTranscript = "তারপর আবার নেটওয়ার্কটা",
                initialNothingHeard = true,
                showCloseButton = false,
            )

            "R21.12" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                    speedLabel = "42 MB/s",
                ),
                themeSelection = ThemeSelection.PADMA,
                transfers = listOf(
                    FileTransferItem(
                        id = "p1",
                        name = "router-manual.pdf",
                        sizeBytes = 18L * 1024L * 1024L,
                        transferredBytes = 11L * 1024L * 1024L,
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.IN_PROGRESS,
                        progress = 61,
                    ),
                    FileTransferItem(
                        id = "p2",
                        name = "rack.jpg",
                        sizeBytes = (3.1 * 1024.0 * 1024.0).toLong(),
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.DONE,
                        progress = 100,
                        onPhone = true,
                        onDesk = true,
                    ),
                    FileTransferItem(
                        id = "p3",
                        name = "label.jpg",
                        sizeBytes = (1.8 * 1024.0 * 1024.0).toLong(),
                        direction = TransferDirection.TO_DESK,
                        status = TransferStatus.WAITING_WIFI,
                    ),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.FILES,
            )

            else -> onClose()
        }
    }
}
