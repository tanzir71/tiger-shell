/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.FileTransferItem
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.SharedFolderItem
import com.tanziro.tigershell.desk.TigerSmallMessages
import com.tanziro.tigershell.desk.TransferDirection
import com.tanziro.tigershell.desk.TransferStatus
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.files.SharedFolderDownload
import com.tanziro.tigershell.files.SharedFolderUiState
import com.tanziro.tigershell.ui.kit.TigerActionRow
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerLargeCard
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerPageHeader
import com.tanziro.tigershell.ui.kit.TigerPillButton
import com.tanziro.tigershell.ui.kit.TigerWideButton
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale
import java.util.Locale

private const val BLUETOOTH_SOFT_LIMIT_BYTES = 20L * 1024L * 1024L

@Composable
fun FilesScreen(
    deskStatus: DeskStatus,
    transfers: List<FileTransferItem>,
    onPickFiles: () -> Unit,
    onCancelTransfer: (String) -> Unit,
    onSendOverBluetoothAnyway: (String) -> Unit,
    onRetryTransfer: (String) -> Unit = {},
    onOpenReceivedFile: ((FileTransferItem) -> Unit)? = null,
    arrivalsContent: (@Composable () -> Unit)? = null,
    sharedState: SharedFolderUiState = SharedFolderUiState(),
    onSharedSelectItem: (SharedFolderItem) -> Unit = {},
    onSharedDownloadFolder: (SharedFolderItem) -> Unit = {},
    onSharedStopDownload: () -> Unit = {},
    onSharedNavigateBreadcrumb: (Int) -> Unit = {},
    onSharedConfirmChanged: (SharedFolderItem) -> Unit = {},
    onSharedDismissChanged: () -> Unit = {},
    onLookAgain: (() -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()
    val isOfflinePaired = deskStatus.isPaired && !deskStatus.isConnected
    val statusText = when {
        isOfflinePaired -> {
            val away = LocaleDigits.localize(deskStatus.lastSeenTime ?: sharedState.lastListedTime ?: "—", bn)
            stringResource(R.string.status_away_since, away)
        }
        deskStatus.transport == TransportKind.BLUETOOTH -> stringResource(R.string.status_connected_bluetooth)
        deskStatus.transport == TransportKind.WIFI || deskStatus.transport == TransportKind.BOTH -> {
            val speed = deskStatus.speedLabel
            if (!speed.isNullOrBlank()) {
                LocaleDigits.localize(stringResource(R.string.status_wifi_speed, speed), bn)
            } else if (deskStatus.transport == TransportKind.BOTH) {
                stringResource(R.string.status_connected_both)
            } else {
                stringResource(R.string.status_connected_wifi)
            }
        }
        else -> stringResource(R.string.status_no_desk)
    }
    val dotColour = if (deskStatus.isConnected) colours.stateOk else colours.textTertiary
    val isBluetoothOnly = deskStatus.transport == TransportKind.BLUETOOTH

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow),
    ) {
        TigerPageHeader(
            title = stringResource(R.string.files_title),
            statusText = statusText,
            statusDotColour = dotColour,
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            // X10 Shared folder catalogue (X10.1, X10.2, X10.3, X10.5)
            if (sharedState.hasSharedFeature) {
                SharedFolderSection(
                    state = sharedState,
                    isOffline = isOfflinePaired || sharedState.isOfflineCache,
                    onSelectItem = onSharedSelectItem,
                    onDownloadFolder = onSharedDownloadFolder,
                    onStopDownload = onSharedStopDownload,
                    onNavigateBreadcrumb = onSharedNavigateBreadcrumb,
                    onConfirmChanged = onSharedConfirmChanged,
                    onDismissChanged = onSharedDismissChanged,
                )
            }

            if (transfers.isNotEmpty()) {
                for (item in transfers) {
                    TransferRowCard(
                        item = item,
                        isBluetoothOnly = isBluetoothOnly,
                        onCancel = { onCancelTransfer(item.id) },
                        onSendOverBluetooth = { onSendOverBluetoothAnyway(item.id) },
                        onRetry = { onRetryTransfer(item.id) },
                        onOpen = if (item.direction == TransferDirection.FROM_DESK &&
                            item.status == TransferStatus.DONE &&
                            onOpenReceivedFile != null
                        ) {
                            { onOpenReceivedFile(item) }
                        } else {
                            null
                        },
                    )
                }
            }

            if (arrivalsContent != null) {
                arrivalsContent()
            }

            if (transfers.isEmpty() && arrivalsContent == null && !sharedState.hasSharedFeature) {
                TigerNotice(
                    title = stringResource(R.string.files_empty_title),
                    body = stringResource(R.string.files_empty_body),
                    tone = TigerNoticeTone.Neutral,
                )
            }

            Spacer(Modifier.height(8.dp))
        }

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .padding(start = 16.dp, end = 16.dp, bottom = 16.dp),
        ) {
            if (isOfflinePaired) {
                TigerWideButton(
                    text = stringResource(R.string.find_desk_refresh),
                    onClick = { onLookAgain?.invoke() },
                    primary = false,
                )
            } else {
                TigerWideButton(
                    text = stringResource(R.string.files_send_something),
                    onClick = onPickFiles,
                    primary = true,
                    enabled = deskStatus.isConnected,
                )
            }
        }
    }
}

@Composable
private fun SharedFolderSection(
    state: SharedFolderUiState,
    isOffline: Boolean,
    onSelectItem: (SharedFolderItem) -> Unit,
    onDownloadFolder: (SharedFolderItem) -> Unit,
    onStopDownload: () -> Unit,
    onNavigateBreadcrumb: (Int) -> Unit,
    onConfirmChanged: (SharedFolderItem) -> Unit,
    onDismissChanged: () -> Unit,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()

    // Section heading / breadcrumb at x=20, y=121 (padding start=4dp inside 16dp container)
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(start = 4.dp, top = 2.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            val rootLabel = if (isOffline && !state.lastListedTime.isNullOrBlank()) {
                stringResource(R.string.shared_section_at, LocaleDigits.localize(state.lastListedTime, bn))
            } else {
                stringResource(R.string.shared_section_title)
            }
            BasicText(
                text = rootLabel,
                style = TigerTheme.type.rowSub.copy(
                    color = if (state.breadcrumb.isEmpty()) colours.textSecondary else colours.accentBase,
                ),
                modifier = if (state.breadcrumb.isNotEmpty()) {
                    Modifier.clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = { onNavigateBreadcrumb(-1) },
                    )
                } else {
                    Modifier
                },
            )
            state.breadcrumb.forEachIndexed { idx, crumb ->
                BasicText(
                    text = "›",
                    style = TigerTheme.type.rowSub.copy(color = colours.textTertiary),
                )
                val isLast = idx == state.breadcrumb.lastIndex
                BasicText(
                    text = crumb.name,
                    style = TigerTheme.type.rowSub.copy(
                        color = if (isLast) colours.textSecondary else colours.accentBase,
                    ),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = if (!isLast) {
                        Modifier.clickable(
                            interactionSource = remember { MutableInteractionSource() },
                            indication = null,
                            onClick = { onNavigateBreadcrumb(idx) },
                        )
                    } else {
                        Modifier
                    },
                )
            }
        }
        val curFolder = state.breadcrumb.lastOrNull()
        if (curFolder != null && !isOffline && state.activeDownload == null) {
            TigerPillButton(
                text = stringResource(R.string.shared_download_folder),
                onClick = { onDownloadFolder(curFolder) },
            )
        }
    }

    if (state.changedItemPrompt != null) {
        val changed = state.changedItemPrompt
        TigerNotice(
            title = stringResource(R.string.shared_changed_title),
            body = stringResource(R.string.shared_changed_body, changed.name),
            tone = TigerNoticeTone.Warn,
            actions = {
                TigerButton(
                    text = stringResource(R.string.shared_download_folder),
                    onClick = { onConfirmChanged(changed) },
                    style = TigerButtonStyle.Primary,
                )
                TigerButton(
                    text = stringResource(R.string.perm_not_now),
                    onClick = onDismissChanged,
                    style = TigerButtonStyle.Quiet,
                )
            },
        )
    }

    if (!state.errorMessage.isNullOrBlank()) {
        TigerNotice(
            title = state.errorMessage,
            tone = TigerNoticeTone.Stop,
        )
    }

    if (state.items.isEmpty() && !state.isLoading) {
        // X10.5: Nothing shared yet
        SharedEmptyCard()
        return
    }

    for (item in state.items) {
        val active = state.activeDownload?.takeIf { it.itemId == item.id || it.groupId == item.id }
        val verified = item.id in state.verifiedIds
        val queued = item.id in state.queuedOfflineIds

        when {
            active != null -> {
                SharedActiveDownloadRow(
                    item = item,
                    download = active,
                    onStop = onStopDownload,
                )
            }
            item.folder -> {
                val countText = if (item.count == 1) {
                    stringResource(R.string.shared_items_one)
                } else {
                    LocaleDigits.localize(stringResource(R.string.shared_items_many, item.count), bn)
                }
                TigerActionRow(
                    title = item.name,
                    subtitle = countText,
                    leadingIcon = R.drawable.ic_folder,
                    leadingTint = colours.accentBase,
                    onClick = { onSelectItem(item) },
                    trailing = {
                        if (queued) {
                            BasicText(
                                text = stringResource(R.string.shared_comes_later),
                                style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                            )
                        } else if (verified) {
                            BasicText(
                                text = stringResource(R.string.files_on_both),
                                style = TigerTheme.type.rowSub.copy(color = colours.stateOk),
                            )
                        } else {
                            TigerIcon(
                                resId = R.drawable.ic_caret_right,
                                size = 16.dp,
                                tint = colours.textTertiary,
                            )
                        }
                    },
                )
            }
            verified -> {
                TigerActionRow(
                    title = item.name,
                    subtitle = stringResource(R.string.files_same_fingerprint),
                    leadingIcon = iconForFilename(item.name),
                    leadingTint = colours.accentBase,
                    onClick = { onSelectItem(item) },
                    trailing = {
                        BasicText(
                            text = stringResource(R.string.files_on_both),
                            style = TigerTheme.type.rowSub.copy(color = colours.stateOk),
                        )
                    },
                )
            }
            queued -> {
                val sizeStr = LocaleDigits.formatByteSize(item.size, bn)
                TigerActionRow(
                    title = item.name,
                    subtitle = sizeStr,
                    leadingIcon = iconForFilename(item.name),
                    leadingTint = colours.accentBase,
                    onClick = { onSelectItem(item) },
                    trailing = {
                        BasicText(
                            text = stringResource(R.string.shared_comes_later),
                            style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                        )
                    },
                )
            }
            else -> {
                val sizeStr = LocaleDigits.formatByteSize(item.size, bn)
                val sub = when {
                    !item.dateLabel.isNullOrBlank() -> "$sizeStr, ${item.dateLabel}"
                    !isOffline -> stringResource(R.string.shared_size_today, sizeStr)
                    else -> sizeStr
                }
                TigerActionRow(
                    title = item.name,
                    subtitle = sub,
                    leadingIcon = iconForFilename(item.name),
                    leadingTint = colours.accentBase,
                    onClick = { onSelectItem(item) },
                    trailing = {
                        TigerIcon(
                            resId = R.drawable.ic_download_simple,
                            size = 20.dp,
                            tint = colours.accentBase,
                        )
                    },
                )
            }
        }
    }
}

@Composable
fun SharedEmptyCard(modifier: Modifier = Modifier) {
    val colours = TigerTheme.colours
    TigerLargeCard(modifier = modifier) {
        BasicText(
            text = stringResource(R.string.shared_empty_title),
            style = TigerTheme.type.cardTitle.copy(color = colours.textPrimary),
        )
        Spacer(Modifier.height(10.dp))
        BasicText(
            text = stringResource(R.string.shared_empty_body),
            style = TigerTheme.type.cardBody.copy(color = colours.textSecondary),
        )
    }
}

@Composable
private fun SharedActiveDownloadRow(
    item: SharedFolderItem,
    download: SharedFolderDownload,
    onStop: () -> Unit,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()
    val fraction = if (download.totalBytes > 0L) {
        (download.downloadedBytes.toFloat() / download.totalBytes.toFloat()).coerceIn(0f, 1f)
    } else {
        0f
    }
    val progressText = if (download.waitingForWifi) {
        stringResource(R.string.files_waiting_wifi)
    } else {
        formatBytesProgress(download.downloadedBytes, download.totalBytes, bn)
    }

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = 68.dp)
            .clip(TigerTheme.shapes.row)
            .background(colours.surfaceRaised)
            .padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        TigerIcon(
            resId = if (item.folder) R.drawable.ic_folder else iconForFilename(item.name),
            size = 20.dp,
            tint = colours.accentBase,
        )
        Column(modifier = Modifier.weight(1f)) {
            BasicText(
                text = item.name,
                style = TigerTheme.type.rowTitle.copy(color = colours.textPrimary),
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Spacer(Modifier.height(8.dp))
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(3.dp)
                    .clip(RoundedCornerShape(2.dp))
                    .background(colours.lineStrong),
            ) {
                if (fraction > 0f) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(fraction)
                            .height(3.dp)
                            .clip(RoundedCornerShape(2.dp))
                            .background(colours.accentBase),
                    )
                }
            }
            Spacer(Modifier.height(4.dp))
            BasicText(
                text = progressText,
                style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        TigerPillButton(
            text = stringResource(R.string.files_action_stop),
            onClick = onStop,
        )
    }
}

@Composable
private fun TransferRowCard(
    item: FileTransferItem,
    isBluetoothOnly: Boolean,
    onCancel: () -> Unit,
    onSendOverBluetooth: () -> Unit,
    onRetry: () -> Unit,
    onOpen: (() -> Unit)?,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()
    val fileIcon = iconForFilename(item.name)

    // 1. Bluetooth-only pre-send cost / waiting state (R21.5)
    if (isBluetoothOnly && (item.awaitingBluetoothConfirm || item.status == TransferStatus.WAITING_WIFI)) {
        val sizeStr = LocaleDigits.formatByteSize(item.sizeBytes, bn)
        val tooLarge = item.sizeBytes > BLUETOOTH_SOFT_LIMIT_BYTES
        if (!tooLarge) {
            val seconds = TigerSmallMessages.estimatedBluetoothSeconds(item.sizeBytes)
            val sub = LocaleDigits.localize(
                stringResource(R.string.files_bt_estimate, sizeStr, seconds),
                bn,
            )
            TigerActionRow(
                title = item.name,
                subtitle = sub,
                leadingIcon = fileIcon,
                leadingTint = colours.accentBase,
                trailing = {
                    TigerPillButton(
                        text = stringResource(R.string.files_action_send),
                        onClick = onSendOverBluetooth,
                    )
                },
            )
        } else {
            val sub = stringResource(R.string.files_bt_too_large, sizeStr)
            TigerActionRow(
                title = item.name,
                subtitle = sub,
                leadingIcon = fileIcon,
                leadingTint = colours.textSecondary,
                trailing = {
                    BasicText(
                        text = stringResource(R.string.files_status_waiting),
                        style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                    )
                },
            )
        }
        return
    }

    // 2. Link dropped, auto-resuming (R21.10)
    if (item.linkDroppedResuming) {
        TigerActionRow(
            title = item.name,
            subtitle = stringResource(R.string.files_link_dropped_resuming),
            subtitleColour = colours.stateWarn,
            leadingIcon = fileIcon,
            leadingTint = colours.textSecondary,
        )
        return
    }

    // 3. In progress with progress bar and "X of Y MB" + Stop pill (R21.10, R21.12)
    if (item.status == TransferStatus.IN_PROGRESS) {
        val progressLabel = formatTransferProgress(item, bn)
        val fraction = if (item.sizeBytes > 0L && item.transferredBytes > 0L) {
            (item.transferredBytes.toFloat() / item.sizeBytes.toFloat()).coerceIn(0f, 1f)
        } else {
            (item.progress.coerceIn(0, 100)) / 100f
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .defaultMinSize(minHeight = 68.dp)
                .clip(TigerTheme.shapes.row)
                .background(colours.surfaceRaised)
                .padding(horizontal = 16.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            TigerIcon(
                resId = fileIcon,
                size = 20.dp,
                tint = colours.textSecondary,
            )
            Column(
                modifier = Modifier.weight(1f),
            ) {
                BasicText(
                    text = item.name,
                    style = TigerTheme.type.rowTitle.copy(color = colours.textPrimary),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Spacer(Modifier.height(8.dp))
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(3.dp)
                        .clip(RoundedCornerShape(2.dp))
                        .background(colours.lineStrong),
                ) {
                    if (fraction > 0f) {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth(fraction)
                                .height(3.dp)
                                .clip(RoundedCornerShape(2.dp))
                                .background(colours.accentBase),
                        )
                    }
                }
                Spacer(Modifier.height(4.dp))
                BasicText(
                    text = progressLabel,
                    style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            TigerPillButton(
                text = stringResource(R.string.files_action_stop),
                onClick = onCancel,
            )
        }
        return
    }

    // 4. Waiting for Wi-Fi (R21.12)
    if (item.status == TransferStatus.WAITING_WIFI) {
        TigerActionRow(
            title = item.name,
            subtitle = stringResource(R.string.files_waiting_wifi),
            leadingIcon = fileIcon,
            leadingTint = colours.textSecondary,
        )
        return
    }

    // 5. Failed / Canceled with reason + Try again (R21.10)
    if (item.status == TransferStatus.FAILED || item.status == TransferStatus.CANCELED) {
        val reason = item.failureReason ?: if (item.status == TransferStatus.CANCELED) {
            stringResource(R.string.files_status_canceled)
        } else {
            stringResource(R.string.files_status_failed)
        }
        TigerActionRow(
            title = item.name,
            subtitle = reason,
            subtitleColour = colours.stateStop,
            leadingIcon = fileIcon,
            leadingTint = colours.textSecondary,
            trailing = {
                TigerPillButton(
                    text = stringResource(R.string.files_action_try_again),
                    onClick = onRetry,
                )
            },
        )
        return
    }

    // 6. Done / verified on both (R21.10, R21.12)
    val verified = item.onPhone && item.onDesk
    val sub = if (verified) {
        stringResource(R.string.files_same_fingerprint)
    } else {
        LocaleDigits.formatByteSize(item.sizeBytes, bn)
    }
    TigerActionRow(
        title = item.name,
        subtitle = sub,
        leadingIcon = fileIcon,
        leadingTint = colours.textSecondary,
        onClick = onOpen,
        trailing = if (verified) {
            {
                BasicText(
                    text = stringResource(R.string.files_on_both),
                    style = TigerTheme.type.rowSub.copy(color = colours.stateOk),
                )
            }
        } else {
            null
        },
    )
}

@Composable
private fun formatTransferProgress(item: FileTransferItem, bn: Boolean): String {
    if (item.sizeBytes <= 0L) {
        return LocaleDigits.formatPercent(item.progress, bn)
    }
    val done = if (item.transferredBytes > 0L) {
        item.transferredBytes.coerceAtMost(item.sizeBytes)
    } else {
        (item.sizeBytes * item.progress.coerceIn(0, 100)) / 100L
    }
    return formatBytesProgress(done, item.sizeBytes, bn)
}

@Composable
private fun formatBytesProgress(done: Long, total: Long, bn: Boolean): String {
    val mb = 1024.0 * 1024.0
    val gb = mb * 1024.0
    val formatted = when {
        total >= gb -> {
            val d = String.format(Locale.US, "%.1f", done / gb)
            val t = String.format(Locale.US, "%.1f GB", total / gb)
            stringResource(R.string.files_progress_of, d, t)
        }
        total >= mb -> {
            val dVal = done / mb
            val tVal = total / mb
            val d = if (tVal >= 10.0) "${dVal.toInt()}" else String.format(Locale.US, "%.1f", dVal)
            val t = if (tVal >= 10.0) "${tVal.toInt()} MB" else String.format(Locale.US, "%.1f MB", tVal)
            stringResource(R.string.files_progress_of, d, t)
        }
        else -> {
            val d = LocaleDigits.formatByteSize(done, false)
            val t = LocaleDigits.formatByteSize(total, false)
            stringResource(R.string.files_progress_of, d, t)
        }
    }
    return LocaleDigits.localize(formatted, bn)
}

private fun iconForFilename(name: String): Int {
    val ext = name.substringAfterLast('.', "").lowercase(Locale.ROOT)
    return when (ext) {
        "jpg", "jpeg", "png", "webp", "gif", "heic", "avif" -> R.drawable.ic_image
        else -> R.drawable.ic_file_text
    }
}
