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
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskConnectionState
import com.tanziro.tigershell.link.kde.PairingFailureReason
import com.tanziro.tigershell.link.kde.PairingHandler
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerField
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerTile
import com.tanziro.tigershell.ui.theme.TigerTheme
import kotlinx.coroutines.delay

@Composable
fun FindDeskScreen(
    desks: List<DeskConnectionState>,
    needsLocalNetworkPermission: Boolean,
    onRequestLocalNetworkPermission: () -> Unit,
    onRefresh: () -> Unit,
    onSelectDesk: (DeskConnectionState) -> Unit,
    onConfirmMatch: (DeskConnectionState) -> Unit,
    onRejectMatch: (DeskConnectionState) -> Unit,
    onConnectAddress: (String) -> Unit,
    onDismiss: () -> Unit,
    lookingOverBluetoothToo: Boolean = false,
    extraBottomAction: (@Composable () -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val reachable = desks.filter { it.isReachable }

    var showFallbackHelp by remember { mutableStateOf(false) }
    var selectedDeskId by remember { mutableStateOf<String?>(null) }
    var userConfirmedMatch by remember { mutableStateOf(false) }
    var addressInput by remember { mutableStateOf("") }
    var sentToAddress by remember { mutableStateOf<String?>(null) }

    // Wait 8 seconds before showing troubleshooting hints and manual address field
    LaunchedEffect(reachable.isEmpty()) {
        if (reachable.isEmpty()) {
            showFallbackHelp = false
            delay(8_000L)
            showFallbackHelp = true
        } else {
            showFallbackHelp = false
        }
    }

    // Automatically focus a desk that has an active pairing request
    val pairingDesk = reachable.firstOrNull {
        it.pairState == PairingHandler.PairState.Requested ||
            it.pairState == PairingHandler.PairState.RequestedByPeer
    }
    val activeDesk = pairingDesk ?: reachable.firstOrNull { it.deviceId == selectedDeskId }

    LaunchedEffect(activeDesk?.deviceId, activeDesk?.pairState) {
        if (activeDesk?.pairState == PairingHandler.PairState.NotPaired) {
            userConfirmedMatch = false
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow)
            .windowInsetsPadding(WindowInsets.statusBars)
            .windowInsetsPadding(WindowInsets.navigationBars)
            .imePadding(),
    ) {
        // Header matching 8.11-find-my-desk
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                BasicText(
                    text = stringResource(R.string.find_desk_title),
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
                            .background(colours.stateOk),
                    )
                    BasicText(
                        text = stringResource(
                            if (lookingOverBluetoothToo) {
                                R.string.find_desk_looking_both
                            } else {
                                R.string.find_desk_looking
                            },
                        ),
                        style = TigerTheme.type.body.copy(color = colours.textSecondary),
                    )
                }
            }
            TigerButton(
                text = stringResource(R.string.find_desk_refresh),
                onClick = onRefresh,
                style = TigerButtonStyle.Quiet,
            )
        }

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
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

            // Hero card when a desk is selected or pairing
            if (activeDesk != null) {
                DeskHeroCard(desk = activeDesk)

                val code = activeDesk.verificationCode
                if (code != null && (
                        activeDesk.pairState == PairingHandler.PairState.Requested ||
                            activeDesk.pairState == PairingHandler.PairState.RequestedByPeer
                        )
                ) {
                    TigerTile(modifier = Modifier.fillMaxWidth()) {
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            BasicText(
                                text = stringResource(R.string.find_desk_code_prompt),
                                style = TigerTheme.type.body.copy(
                                    color = colours.textSecondary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            BasicText(
                                text = formatVerificationCode(code),
                                style = TigerTheme.type.monoLarge.copy(
                                    color = colours.textPrimary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            if (userConfirmedMatch && activeDesk.pairState == PairingHandler.PairState.Requested) {
                                BasicText(
                                    text = stringResource(R.string.find_desk_confirmed_waiting),
                                    style = TigerTheme.type.body.copy(
                                        color = colours.accentBase,
                                        textAlign = TextAlign.Center,
                                    ),
                                )
                            }
                        }
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        TigerButton(
                            text = stringResource(R.string.find_desk_they_dont),
                            onClick = {
                                userConfirmedMatch = false
                                onRejectMatch(activeDesk)
                            },
                            style = TigerButtonStyle.Stop,
                            modifier = Modifier.weight(1f),
                        )
                        TigerButton(
                            text = stringResource(R.string.find_desk_they_match),
                            onClick = {
                                userConfirmedMatch = true
                                onConfirmMatch(activeDesk)
                            },
                            style = TigerButtonStyle.Primary,
                            modifier = Modifier.weight(1f),
                        )
                    }
                }

                activeDesk.lastPairingFailure?.let { failure ->
                    PairingFailureNotice(reason = failure)
                }
            }

            // Reachable desks list
            if (reachable.isNotEmpty()) {
                BasicText(
                    text = stringResource(R.string.find_desk_nearby_section),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 4.dp),
                )
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (desk in reachable) {
                        val typeLabel = localizedDeviceType(desk.deviceType)
                        val transportLabel = when (desk.transport) {
                            TransportKind.WIFI -> stringResource(R.string.status_connected_wifi)
                            TransportKind.BLUETOOTH -> stringResource(R.string.status_connected_bluetooth)
                            TransportKind.BOTH -> stringResource(R.string.status_connected_both)
                            TransportKind.NONE -> ""
                        }
                        val sub = if (transportLabel.isNotEmpty()) "$typeLabel · $transportLabel" else typeLabel
                        TigerRow(
                            title = desk.name,
                            subtitle = sub,
                            leadingIcon = deviceTypeIcon(desk.deviceType),
                            selected = desk.deviceId == activeDesk?.deviceId,
                            onClick = {
                                selectedDeskId = desk.deviceId
                                userConfirmedMatch = false
                                onSelectDesk(desk)
                            },
                            trailing = {
                                TigerIcon(
                                    resId = if (desk.isPaired) R.drawable.ic_check else R.drawable.ic_caret_right,
                                    size = 18.dp,
                                    tint = if (desk.isPaired) colours.stateOk else colours.textTertiary,
                                )
                            },
                        )
                    }
                }
            }

            // Troubleshooting + direct address after 8 seconds with nothing found
            if (reachable.isEmpty() && showFallbackHelp) {
                BasicText(
                    text = stringResource(R.string.find_desk_nothing_title),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 4.dp),
                )
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    TigerRow(
                        title = stringResource(R.string.find_desk_try_wifi_title),
                        subtitle = stringResource(R.string.find_desk_try_wifi_body),
                        leadingIcon = R.drawable.ic_wifi_high,
                        leadingTint = colours.accentBase,
                    )
                    TigerRow(
                        title = stringResource(R.string.find_desk_try_hotspot_title),
                        subtitle = stringResource(R.string.find_desk_try_hotspot_body),
                        leadingIcon = R.drawable.ic_broadcast,
                        leadingTint = colours.accentBase,
                    )
                    TigerRow(
                        title = stringResource(R.string.find_desk_try_bt_title),
                        subtitle = stringResource(R.string.find_desk_try_bt_body),
                        leadingIcon = R.drawable.ic_bluetooth,
                        leadingTint = colours.accentBase,
                    )
                }

                BasicText(
                    text = stringResource(R.string.find_desk_address_section),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 6.dp),
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    TigerField(
                        value = addressInput,
                        onValueChange = { addressInput = it },
                        placeholder = stringResource(R.string.find_desk_address_hint),
                        singleLine = true,
                        mono = true,
                        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                        keyboardActions = KeyboardActions(
                            onDone = {
                                val host = addressInput.trim()
                                if (host.isNotEmpty()) {
                                    onConnectAddress(host)
                                    sentToAddress = host
                                }
                            },
                        ),
                        modifier = Modifier.weight(1f),
                    )
                    TigerButton(
                        text = stringResource(R.string.find_desk_connect),
                        onClick = {
                            val host = addressInput.trim()
                            if (host.isNotEmpty()) {
                                onConnectAddress(host)
                                sentToAddress = host
                            }
                        },
                        enabled = addressInput.isNotBlank(),
                    )
                }
                if (sentToAddress != null) {
                    BasicText(
                        text = stringResource(R.string.find_desk_address_sent, sentToAddress!!),
                        style = TigerTheme.type.body.copy(color = colours.textSecondary),
                    )
                }
            }

            Spacer(Modifier.height(8.dp))
        }

        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            if (extraBottomAction != null) {
                extraBottomAction()
            }
            TigerButton(
                text = stringResource(R.string.find_desk_open_app),
                onClick = onDismiss,
                style = TigerButtonStyle.Quiet,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

@Composable
private fun DeskHeroCard(desk: DeskConnectionState) {
    val colours = TigerTheme.colours
    val statusLine = when (desk.pairState) {
        PairingHandler.PairState.Paired -> stringResource(R.string.find_desk_paired_reachable)
        PairingHandler.PairState.Requested -> stringResource(R.string.find_desk_waiting_peer)
        PairingHandler.PairState.RequestedByPeer -> stringResource(R.string.find_desk_incoming_request)
        PairingHandler.PairState.NotPaired -> stringResource(R.string.find_desk_nearby_unpaired)
    }

    TigerTile(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = 8.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            TigerIcon(
                resId = R.drawable.ic_tiger_shell,
                contentDescription = stringResource(R.string.app_name),
                size = 48.dp,
                tint = null,
            )
            BasicText(
                text = desk.name,
                style = TigerTheme.type.title.copy(color = colours.textPrimary),
            )
            BasicText(
                text = "${localizedDeviceType(desk.deviceType)} · $statusLine",
                style = TigerTheme.type.body.copy(color = colours.textSecondary),
            )
        }
    }
}

@Composable
private fun PairingFailureNotice(reason: PairingFailureReason) {
    val (titleRes, bodyRes) = when (reason) {
        PairingFailureReason.CANCELED_BY_USER ->
            R.string.find_desk_refused_user_title to R.string.find_desk_refused_user_body
        PairingFailureReason.CANCELED_BY_PEER ->
            R.string.find_desk_refused_peer_title to R.string.find_desk_refused_peer_body
        PairingFailureReason.CLOCKS_MISMATCH ->
            R.string.find_desk_refused_clock_title to R.string.find_desk_refused_clock_body
        PairingFailureReason.TIMED_OUT ->
            R.string.find_desk_refused_timeout_title to R.string.find_desk_refused_timeout_body
        PairingFailureReason.NOT_REACHABLE ->
            R.string.find_desk_refused_unreachable_title to R.string.find_desk_refused_unreachable_body
    }
    TigerNotice(
        title = stringResource(titleRes),
        body = stringResource(bodyRes),
        tone = TigerNoticeTone.Stop,
    )
}

private fun formatVerificationCode(raw: String): String {
    val clean = raw.uppercase()
    return if (clean.length == 8) {
        "${clean.substring(0, 4)}  ${clean.substring(4, 8)}"
    } else {
        clean
    }
}

@Composable
private fun localizedDeviceType(type: String): String = when (type.lowercase()) {
    "laptop" -> stringResource(R.string.device_type_laptop)
    "phone" -> stringResource(R.string.device_type_phone)
    "tablet" -> stringResource(R.string.device_type_tablet)
    "tv" -> stringResource(R.string.device_type_tv)
    else -> stringResource(R.string.device_type_desktop)
}

private fun deviceTypeIcon(type: String): Int = when (type.lowercase()) {
    "phone", "tablet" -> R.drawable.ic_device_mobile
    else -> R.drawable.ic_monitor
}
