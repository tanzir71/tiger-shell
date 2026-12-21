/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.refine

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskNotice
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.DeskTab
import com.tanziro.tigershell.desk.FileTransferItem
import com.tanziro.tigershell.desk.SharedFolderItem
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.TigerThemeId
import com.tanziro.tigershell.desk.TigerTokenSet
import com.tanziro.tigershell.desk.TransferDirection
import com.tanziro.tigershell.desk.TransferStatus
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.files.SharedFolderDownload
import com.tanziro.tigershell.files.SharedFolderUiState
import com.tanziro.tigershell.link.DeskConnectionState
import com.tanziro.tigershell.link.kde.PairingHandler
import com.tanziro.tigershell.ui.screens.DeskViewScreen
import com.tanziro.tigershell.ui.screens.FindDeskScreen
import com.tanziro.tigershell.ui.screens.PermissionPromptScreen
import com.tanziro.tigershell.ui.screens.SharedEmptyCard
import com.tanziro.tigershell.ui.screens.SpeakScreen
import com.tanziro.tigershell.ui.screens.TigerShellRoot
import com.tanziro.tigershell.ui.screens.openAppPermissionsSettings
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.view.DeskViewPhase
import com.tanziro.tigershell.view.DeskViewUiState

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

            // ---- X10 Shared Folder preview states ----

            "X10.1" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                ),
                themeSelection = ThemeSelection.MONSOON,
                sharedState = SharedFolderUiState(
                    hasSharedFeature = true,
                    items = listOf(
                        SharedFolderItem("x1", "Router report.pdf", false, (1.2 * 1024 * 1024).toLong(), 0, "today"),
                        SharedFolderItem("x2", "rack.jpg", false, (3.1 * 1024 * 1024).toLong(), 0, "today"),
                        SharedFolderItem("x3", "Home lab", true, 12_000_000L, 6),
                    ),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.FILES,
            )

            "X10.2" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.WIFI,
                    isPaired = true,
                ),
                themeSelection = ThemeSelection.MONSOON,
                sharedState = SharedFolderUiState(
                    hasSharedFeature = true,
                    items = listOf(
                        SharedFolderItem("x1", "Router report.pdf", false, (1.2 * 1024 * 1024).toLong(), 0, "today"),
                        SharedFolderItem("x2", "rack.jpg", false, (3.1 * 1024 * 1024).toLong(), 0, "today"),
                        SharedFolderItem("x3", "Home lab", true, 12_000_000L, 6),
                    ),
                    activeDownload = SharedFolderDownload(
                        itemId = "x1",
                        displayName = "Router report.pdf",
                        totalBytes = (1.2 * 1024 * 1024).toLong(),
                        downloadedBytes = (0.8 * 1024 * 1024).toLong(),
                    ),
                    verifiedIds = setOf("x2"),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.FILES,
            )

            "X10.3" -> TigerShellRoot(
                deskStatus = DeskStatus(
                    deskId = "preview-desk-1",
                    deskName = "Tanzir\u2019s stick",
                    transport = TransportKind.NONE,
                    isPaired = true,
                    lastSeenTime = "16:10",
                ),
                themeSelection = ThemeSelection.MONSOON,
                sharedState = SharedFolderUiState(
                    hasSharedFeature = true,
                    isOfflineCache = true,
                    lastListedTime = "16:10",
                    items = listOf(
                        SharedFolderItem("x1", "Router report.pdf", false, (1.2 * 1024 * 1024).toLong(), 0),
                        SharedFolderItem("x2", "rack.jpg", false, (3.1 * 1024 * 1024).toLong(), 0),
                    ),
                    queuedOfflineIds = setOf("x1"),
                ),
                onSelectTheme = {},
                initialTab = DeskTab.FILES,
            )

            "X10.5" -> Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(colours.surfaceWindow),
            ) {
                // Card rendered at top-left matching X10.5 swatch (388x107)
                SharedEmptyCard(
                    modifier = Modifier.width(388.dp),
                )
            }

            // ---- X11 Slow Look preview states ----

            "X11.1" -> DeskViewScreen(
                state = DeskViewUiState(
                    phase = DeskViewPhase.ACTIVE,
                    sessionId = "preview-session",
                    frameId = "preview-frame-1",
                    frameWidth = 1280,
                    frameHeight = 800,
                    intervalSeconds = 1,
                    frameAgeSeconds = 0,
                    transport = TransportKind.WIFI,
                ),
                onPress = { _, _, _ -> },
                onOpenType = {},
                onReconnect = {},
                onDone = onClose,
                onBackgrounded = {},
                secureWindow = false,
                previewCanvasContent = { _, _, _ -> SyntheticDeskCanvas() },
            )

            "X11.2" -> DeskViewScreen(
                state = DeskViewUiState(
                    phase = DeskViewPhase.ACTIVE,
                    sessionId = "preview-session",
                    frameId = "preview-frame-2",
                    frameWidth = 1280,
                    frameHeight = 800,
                    intervalSeconds = 1,
                    frameAgeSeconds = 0,
                    transport = TransportKind.WIFI,
                ),
                onPress = { _, _, _ -> },
                onOpenType = {},
                onReconnect = {},
                onDone = onClose,
                onBackgrounded = {},
                secureWindow = false,
                initialZoom = 2f,
                initialPanXFraction = 0.25f,
                initialPanYFraction = 0.1f,
                previewCanvasContent = { _, _, _ -> SyntheticDeskCanvas(zoomed = true) },
                previewOverviewContent = { SyntheticDeskCanvas() },
            )

            "X11.3" -> DeskViewScreen(
                state = DeskViewUiState(
                    phase = DeskViewPhase.ACTIVE,
                    sessionId = "preview-session",
                    frameId = "preview-frame-3",
                    frameWidth = 1280,
                    frameHeight = 800,
                    intervalSeconds = 4,
                    frameAgeSeconds = 4,
                    transport = TransportKind.BLUETOOTH,
                ),
                onPress = { _, _, _ -> },
                onOpenType = {},
                onReconnect = {},
                onDone = onClose,
                onBackgrounded = {},
                secureWindow = false,
                previewCanvasContent = { _, _, _ -> SyntheticDeskCanvas() },
            )

            else -> onClose()
        }
    }
}

@Composable
private fun SyntheticDeskCanvas(zoomed: Boolean = false) {
    Canvas(modifier = Modifier.fillMaxSize()) {
        drawRect(
            brush = Brush.linearGradient(
                colors = listOf(Color(0xFF0E151D), Color(0xFF283746), Color(0xFF10171F)),
                start = Offset.Zero,
                end = Offset(size.width, size.height),
            ),
        )
        if (zoomed) {
            // Zoomed-in dark terminal window matching X11.2 framing
            drawRoundRect(
                color = Color(0xFF0B1016),
                topLeft = Offset(0f, size.height * 0.08f),
                size = Size(size.width, size.height * 0.56f),
                cornerRadius = CornerRadius(4.dp.toPx()),
            )
            drawRect(
                color = Color(0xFF151E28),
                topLeft = Offset(0f, size.height * 0.08f),
                size = Size(size.width, size.height * 0.05f),
            )
        } else {
            // Top bar
            drawRect(
                color = Color(0xCC0D141C),
                topLeft = Offset.Zero,
                size = Size(size.width, size.height * 0.05f),
            )
            // Left Terminal window
            drawRoundRect(
                color = Color(0xFF0B1016),
                topLeft = Offset(size.width * 0.06f, size.height * 0.14f),
                size = Size(size.width * 0.44f, size.height * 0.42f),
                cornerRadius = CornerRadius(4.dp.toPx()),
            )
            // Right Slate window
            drawRoundRect(
                color = Color(0xFF10171F),
                topLeft = Offset(size.width * 0.53f, size.height * 0.13f),
                size = Size(size.width * 0.38f, size.height * 0.65f),
                cornerRadius = CornerRadius(4.dp.toPx()),
            )
            // Bottom dock pill
            drawRoundRect(
                color = Color(0xDD141C26),
                topLeft = Offset(size.width * 0.28f, size.height * 0.89f),
                size = Size(size.width * 0.44f, size.height * 0.08f),
                cornerRadius = CornerRadius(6.dp.toPx()),
            )
        }
    }
}
