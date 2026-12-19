/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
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
import com.tanziro.tigershell.desk.TransferDirection
import com.tanziro.tigershell.desk.TransferStatus
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerTile
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale

@Composable
fun FilesScreen(
    deskStatus: DeskStatus,
    transfers: List<FileTransferItem>,
    onPickFiles: () -> Unit,
    onCancelTransfer: (String) -> Unit,
    onSendOverBluetoothAnyway: (String) -> Unit,
    onOpenReceivedFile: ((FileTransferItem) -> Unit)? = null,
    arrivalsContent: (@Composable () -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val moving = transfers.filter {
        it.status == TransferStatus.IN_PROGRESS || it.status == TransferStatus.WAITING_WIFI
    }
    val completed = transfers.filterNot {
        it.status == TransferStatus.IN_PROGRESS || it.status == TransferStatus.WAITING_WIFI
    }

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
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (moving.isNotEmpty()) {
                BasicText(
                    text = stringResource(R.string.files_moving_section),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                )
                for (item in moving) {
                    ActiveTransferCard(
                        item = item,
                        onCancel = { onCancelTransfer(item.id) },
                        onSendOverBluetooth = { onSendOverBluetoothAnyway(item.id) },
                    )
                }
            }

            if (arrivalsContent != null) {
                arrivalsContent()
            }

            if (completed.isNotEmpty()) {
                BasicText(
                    text = stringResource(R.string.files_history_section),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 4.dp),
                )
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (item in completed) {
                        HistoryTransferRow(
                            item = item,
                            onClick = if (item.direction == TransferDirection.FROM_DESK &&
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
            } else if (moving.isEmpty() && arrivalsContent == null) {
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
                .padding(horizontal = 16.dp, vertical = 4.dp),
        ) {
            TigerButton(
                text = stringResource(R.string.files_send_button),
                onClick = onPickFiles,
                leadingIcon = R.drawable.ic_plus,
                enabled = deskStatus.isConnected,
                style = TigerButtonStyle.Primary,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

@Composable
private fun ActiveTransferCard(
    item: FileTransferItem,
    onCancel: () -> Unit,
    onSendOverBluetooth: () -> Unit,
) {
    val colours = TigerTheme.colours
    TigerTile(modifier = Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Row(
                modifier = Modifier.weight(1f),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                TigerIcon(
                    resId = if (item.direction == TransferDirection.TO_DESK) {
                        R.drawable.ic_export
                    } else {
                        R.drawable.ic_download_simple
                    },
                    size = 18.dp,
                    tint = colours.accentBase,
                )
                BasicText(
                    text = item.name,
                    style = TigerTheme.type.section.copy(color = colours.textPrimary),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            val bn = isBanglaLocale()
            BasicText(
                text = if (item.status == TransferStatus.WAITING_WIFI) {
                    stringResource(R.string.files_waiting_wifi)
                } else {
                    LocaleDigits.formatPercent(item.progress, bn)
                },
                style = TigerTheme.type.body.copy(color = colours.textSecondary),
            )
        }

        Spacer(Modifier.height(10.dp))

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(6.dp)
                .clip(RoundedCornerShape(3.dp))
                .background(colours.lineStrong),
        ) {
            val fraction = (item.progress.coerceIn(0, 100)) / 100f
            if (fraction > 0f) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth(fraction)
                        .height(6.dp)
                        .clip(RoundedCornerShape(3.dp))
                        .background(colours.accentBase),
                )
            }
        }

        Spacer(Modifier.height(10.dp))

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            if (item.status == TransferStatus.WAITING_WIFI) {
                TigerButton(
                    text = stringResource(R.string.files_send_bt_anyway),
                    onClick = onSendOverBluetooth,
                    style = TigerButtonStyle.Primary,
                    modifier = Modifier.weight(1f),
                )
            }
            TigerButton(
                text = stringResource(R.string.action_cancel),
                onClick = onCancel,
                style = TigerButtonStyle.Stop,
            )
        }
    }
}

@Composable
private fun HistoryTransferRow(
    item: FileTransferItem,
    onClick: (() -> Unit)?,
) {
    val colours = TigerTheme.colours
    val directionLabel = when (item.direction) {
        TransferDirection.TO_DESK -> stringResource(R.string.files_dir_sent)
        TransferDirection.FROM_DESK -> stringResource(R.string.files_dir_received)
    }
    val bn = isBanglaLocale()
    val statusLabel = when (item.status) {
        TransferStatus.DONE -> LocaleDigits.formatByteSize(item.sizeBytes, bn)
        TransferStatus.CANCELED -> stringResource(R.string.files_status_canceled)
        TransferStatus.FAILED -> stringResource(R.string.files_status_failed)
        else -> ""
    }
    val sub = if (statusLabel.isNotEmpty()) "$directionLabel · $statusLabel" else directionLabel

    TigerRow(
        title = item.name,
        subtitle = sub,
        leadingIcon = if (item.direction == TransferDirection.TO_DESK) {
            R.drawable.ic_export
        } else {
            R.drawable.ic_download_simple
        },
        leadingTint = when (item.status) {
            TransferStatus.DONE -> colours.stateOk
            TransferStatus.FAILED, TransferStatus.CANCELED -> colours.stateStop
            else -> colours.accentBase
        },
        onClick = onClick,
        trailing = {
            if (item.onPhone && item.onDesk) {
                BasicText(
                    text = stringResource(R.string.files_on_both),
                    style = TigerTheme.type.label.copy(color = colours.stateOk),
                )
            }
        },
    )
}
