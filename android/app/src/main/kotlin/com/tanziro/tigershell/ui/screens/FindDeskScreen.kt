/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskConnectionState
import com.tanziro.tigershell.link.kde.PairingFailureReason
import com.tanziro.tigershell.link.kde.PairingHandler
import com.tanziro.tigershell.ui.kit.TigerActionRow
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerField
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerLargeCard
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerPageHeader
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerSheet
import com.tanziro.tigershell.ui.kit.TigerWideButton
import com.tanziro.tigershell.ui.kit.refineBottomInsetPadding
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
    initialFallbackVisible: Boolean = false,
    initialCodeMismatch: Boolean = false,
    networkNameHint: String? = null,
) {
    val colours = TigerTheme.colours
    val reachable = desks.filter { it.isReachable }

    var showFallbackHelp by remember { mutableStateOf(initialFallbackVisible) }
    var searchAttempt by remember { mutableStateOf(0) }
    var selectedDeskId by remember { mutableStateOf<String?>(null) }
    var userConfirmedMatch by remember { mutableStateOf(false) }
    var codeMismatchActive by remember { mutableStateOf(initialCodeMismatch) }
    var showAddressSheet by remember { mutableStateOf(false) }
    var addressInput by remember { mutableStateOf("") }
    var sentToAddress by remember { mutableStateOf<String?>(null) }

    // Wait 30 seconds before showing R21.1 "Nothing found" troubleshooting view
    LaunchedEffect(reachable.isEmpty(), searchAttempt) {
        if (reachable.isEmpty() && !initialFallbackVisible) {
            showFallbackHelp = false
            delay(30_000L)
            showFallbackHelp = true
        } else if (reachable.isNotEmpty()) {
            showFallbackHelp = false
        }
    }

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

    val isComparingCode = !codeMismatchActive &&
        activeDesk != null &&
        activeDesk.verificationCode != null &&
        (
            activeDesk.pairState == PairingHandler.PairState.Requested ||
                activeDesk.pairState == PairingHandler.PairState.RequestedByPeer
            )

    val isNothingFound = !codeMismatchActive && !isComparingCode && reachable.isEmpty() && showFallbackHelp

    val headerStatusText: String? = when {
        codeMismatchActive -> null
        isComparingCode -> stringResource(R.string.find_desk_asking_to_pair)
        isNothingFound -> stringResource(R.string.find_desk_looked_both)
        lookingOverBluetoothToo -> stringResource(R.string.find_desk_looking_both)
        else -> stringResource(R.string.find_desk_looking)
    }
    val headerDotColour = when {
        isComparingCode -> colours.stateOk
        isNothingFound -> colours.textTertiary
        else -> colours.stateOk
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow)
            .imePadding(),
    ) {
        TigerPageHeader(
            title = stringResource(R.string.find_desk_title),
            statusText = headerStatusText,
            statusDotColour = headerDotColour,
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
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

            when {
                // R21.3: The codes were different
                codeMismatchActive -> {
                    TigerLargeCard {
                        BasicText(
                            text = stringResource(R.string.find_desk_nothing_paired_title),
                            style = TigerTheme.type.cardTitle.copy(color = colours.textPrimary),
                        )
                        Spacer(Modifier.height(10.dp))
                        BasicText(
                            text = stringResource(R.string.find_desk_nothing_paired_body),
                            style = TigerTheme.type.cardBody.copy(color = colours.textSecondary),
                        )
                    }
                }

                // R21.2: Compare the code
                isComparingCode && activeDesk != null -> {
                    val networkSub = when {
                        !networkNameHint.isNullOrBlank() ->
                            stringResource(R.string.find_desk_on_network, networkNameHint)
                        activeDesk.transport == TransportKind.BLUETOOTH ->
                            stringResource(R.string.status_connected_bluetooth)
                        activeDesk.transport == TransportKind.BOTH ->
                            stringResource(R.string.status_connected_both)
                        else ->
                            stringResource(R.string.status_connected_wifi)
                    }
                    TigerLargeCard(
                        modifier = Modifier.defaultMinSize(minHeight = 157.dp),
                        contentPadding = PaddingValues(horizontal = 18.dp, vertical = 26.dp),
                    ) {
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            TigerIcon(
                                resId = R.drawable.ic_tiger_shell,
                                contentDescription = stringResource(R.string.app_name),
                                size = 44.dp,
                                tint = null,
                            )
                            Spacer(Modifier.height(16.dp))
                            BasicText(
                                text = activeDesk.name,
                                style = TigerTheme.type.cardTitle.copy(
                                    color = colours.textPrimary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            Spacer(Modifier.height(7.dp))
                            BasicText(
                                text = networkSub,
                                style = TigerTheme.type.rowSub.copy(
                                    color = colours.textSecondary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                        }
                    }

                    TigerLargeCard(
                        modifier = Modifier.defaultMinSize(minHeight = 98.dp),
                        containerColour = colours.accentSoft,
                        contentPadding = PaddingValues(horizontal = 18.dp, vertical = 20.dp),
                    ) {
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            BasicText(
                                text = stringResource(R.string.find_desk_show_this_too),
                                style = TigerTheme.type.rowSub.copy(
                                    color = colours.textSecondary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            Spacer(Modifier.height(6.dp))
                            BasicText(
                                text = formatVerificationCode(activeDesk.verificationCode!!),
                                style = TigerTheme.type.monoLarge.copy(
                                    color = colours.textPrimary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            if (userConfirmedMatch && activeDesk.pairState == PairingHandler.PairState.Requested) {
                                Spacer(Modifier.height(6.dp))
                                BasicText(
                                    text = stringResource(R.string.find_desk_confirmed_waiting),
                                    style = TigerTheme.type.rowSub.copy(
                                        color = colours.accentBase,
                                        textAlign = TextAlign.Center,
                                    ),
                                )
                            }
                        }
                    }
                }

                // R21.1: Nothing found after 30 seconds
                isNothingFound -> {
                    TigerLargeCard {
                        BasicText(
                            text = stringResource(R.string.find_desk_no_desk_yet),
                            style = TigerTheme.type.cardTitle.copy(color = colours.textPrimary),
                        )
                        Spacer(Modifier.height(10.dp))
                        BasicText(
                            text = stringResource(R.string.find_desk_awake_prompt),
                            style = TigerTheme.type.cardBody.copy(color = colours.textSecondary),
                        )
                    }

                    TigerActionRow(
                        title = stringResource(R.string.find_desk_same_wifi_q),
                        subtitle = stringResource(R.string.find_desk_same_wifi_sub),
                        leadingIcon = R.drawable.ic_wifi_high,
                        leadingTint = colours.accentBase,
                    )
                    TigerActionRow(
                        title = stringResource(R.string.find_desk_hotspot_title),
                        subtitle = stringResource(R.string.find_desk_hotspot_sub),
                        leadingIcon = R.drawable.ic_device_mobile,
                        leadingTint = colours.accentBase,
                    )
                    TigerActionRow(
                        title = stringResource(R.string.find_desk_bt_title),
                        subtitle = stringResource(R.string.find_desk_bt_sub),
                        leadingIcon = R.drawable.ic_bluetooth,
                        leadingTint = colours.accentBase,
                    )
                }

                // Active discovery & reachable desks list
                else -> {
                    if (activeDesk != null) {
                        activeDesk.lastPairingFailure?.let { failure ->
                            PairingFailureNotice(reason = failure)
                        }
                    }

                    if (reachable.isNotEmpty()) {
                        BasicText(
                            text = stringResource(R.string.find_desk_nearby_section),
                            style = TigerTheme.type.label.copy(color = colours.textTertiary),
                            modifier = Modifier.padding(top = 4.dp),
                        )
                        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            for (desk in reachable) {
                                val typeLabel = localizedDeviceType(desk.deviceType)
                                val transportLabel = when (desk.transport) {
                                    TransportKind.WIFI -> stringResource(R.string.status_connected_wifi)
                                    TransportKind.BLUETOOTH -> stringResource(R.string.status_connected_bluetooth)
                                    TransportKind.BOTH -> stringResource(R.string.status_connected_both)
                                    TransportKind.NONE -> ""
                                }
                                val sub = if (transportLabel.isNotEmpty()) "$typeLabel · $transportLabel" else typeLabel
                                TigerActionRow(
                                    title = desk.name,
                                    subtitle = sub,
                                    leadingIcon = deviceTypeIcon(desk.deviceType),
                                    leadingTint = if (desk.isPaired) colours.stateOk else colours.accentBase,
                                    onClick = {
                                        selectedDeskId = desk.deviceId
                                        userConfirmedMatch = false
                                        codeMismatchActive = false
                                        onSelectDesk(desk)
                                    },
                                    trailing = {
                                        TigerIcon(
                                            resId = if (desk.isPaired) R.drawable.ic_check else R.drawable.ic_caret_right,
                                            size = 16.dp,
                                            tint = if (desk.isPaired) colours.stateOk else colours.textTertiary,
                                        )
                                    },
                                )
                            }
                        }
                    } else {
                        TigerLargeCard {
                            BasicText(
                                text = stringResource(R.string.find_desk_no_desk_yet),
                                style = TigerTheme.type.cardTitle.copy(color = colours.textPrimary),
                            )
                            Spacer(Modifier.height(10.dp))
                            BasicText(
                                text = stringResource(R.string.find_desk_awake_prompt),
                                style = TigerTheme.type.cardBody.copy(color = colours.textSecondary),
                            )
                        }
                    }
                }
            }

            Spacer(Modifier.height(8.dp))
        }

        val bottomPad = refineBottomInsetPadding(16.dp)
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = bottomPad),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            when {
                codeMismatchActive -> {
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_refresh),
                        onClick = {
                            codeMismatchActive = false
                            searchAttempt++
                            onRefresh()
                        },
                        primary = true,
                    )
                }

                isComparingCode && activeDesk != null -> {
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_they_match),
                        onClick = {
                            userConfirmedMatch = true
                            onConfirmMatch(activeDesk)
                        },
                        primary = true,
                    )
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_no),
                        onClick = {
                            userConfirmedMatch = false
                            codeMismatchActive = true
                            onRejectMatch(activeDesk)
                        },
                        primary = false,
                    )
                }

                isNothingFound -> {
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_refresh),
                        onClick = {
                            searchAttempt++
                            onRefresh()
                        },
                        primary = true,
                    )
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_enter_address),
                        onClick = { showAddressSheet = true },
                        primary = false,
                    )
                }

                else -> {
                    if (extraBottomAction != null) {
                        extraBottomAction()
                    }
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_refresh),
                        onClick = {
                            searchAttempt++
                            onRefresh()
                        },
                        primary = true,
                    )
                    TigerWideButton(
                        text = stringResource(R.string.find_desk_enter_address),
                        onClick = { showAddressSheet = true },
                        primary = false,
                    )
                }
            }
        }
    }

    TigerSheet(
        visible = showAddressSheet,
        title = stringResource(R.string.find_desk_enter_address),
        onDismiss = { showAddressSheet = false },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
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
            TigerButton(
                text = stringResource(R.string.find_desk_open_app),
                onClick = {
                    showAddressSheet = false
                    onDismiss()
                },
                style = TigerButtonStyle.Quiet,
                modifier = Modifier.fillMaxWidth(),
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
    val clean = raw.replace(" ", "").uppercase()
    return if (clean.length == 8) {
        "${clean.substring(0, 4)} ${clean.substring(4, 8)}"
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
