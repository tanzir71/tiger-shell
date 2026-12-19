/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import android.annotation.SuppressLint
import android.content.Intent
import android.provider.Settings
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.HidKeymap
import com.tanziro.tigershell.desk.TrackpadSettings
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.BluetoothHidController
import com.tanziro.tigershell.link.HidState
import com.tanziro.tigershell.ui.kit.DeskKeySink
import com.tanziro.tigershell.ui.kit.DeskKeyStrip
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerField
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.theme.TigerTheme
import kotlinx.coroutines.launch

@SuppressLint("MissingPermission")
@Composable
fun PlainBluetoothScreen(
    controller: BluetoothHidController,
    trackpadSettings: TrackpadSettings,
    onUpdateTrackpadSettings: (TrackpadSettings) -> Unit,
    onRequestBluetoothPermission: () -> Unit,
    onBack: () -> Unit,
) {
    val colours = TigerTheme.colours
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val hidStatus by controller.status.collectAsStateWithLifecycle()

    var passphrase by remember { mutableStateOf("") }
    var sendingPassphrase by remember { mutableStateOf(false) }

    DisposableEffect(controller) {
        controller.start()
        onDispose {
            passphrase = ""
            controller.stop()
        }
    }

    val isConnected = hidStatus.state == HidState.CONNECTED
    val hidDeskStatus = DeskStatus(
        deskId = if (isConnected) "hid" else null,
        deskName = hidStatus.hostName ?: stringResource(R.string.hid_title),
        transport = if (isConnected) TransportKind.BLUETOOTH else TransportKind.NONE,
    )

    val hidTrackpadSink = remember(controller) {
        object : TrackpadSink {
            override fun onMove(dx: Float, dy: Float) = controller.move(dx, dy)
            override fun onScroll(dx: Float, dy: Float) = controller.scroll(dy)
            override fun onClick() = controller.click(HidKeymap.BUTTON_LEFT)
            override fun onRightClick() = controller.click(HidKeymap.BUTTON_RIGHT)
            override fun onMiddleClick() = controller.click(HidKeymap.BUTTON_MIDDLE)
            override fun onDragStart() = controller.setDragHold(true)
            override fun onDragEnd() = controller.setDragHold(false)
            override fun onQuickKey(specialKey: Int?, ctrl: Boolean, alt: Boolean, superKey: Boolean) {
                controller.sendKey(specialKey = specialKey, ctrl = ctrl, alt = alt, superKey = superKey)
            }
        }
    }

    val hidKeySink = remember(controller) {
        object : DeskKeySink {
            override fun sendKey(
                key: String?,
                specialKey: Int?,
                ctrl: Boolean,
                alt: Boolean,
                shift: Boolean,
                superKey: Boolean,
            ) {
                controller.sendKey(
                    key = key,
                    specialKey = specialKey,
                    ctrl = ctrl,
                    alt = alt,
                    shift = shift,
                    superKey = superKey,
                )
            }
        }
    }

    fun sendPassphraseNow() {
        if (!isConnected || passphrase.isEmpty() || sendingPassphrase) return
        val chars = passphrase.toCharArray()
        passphrase = ""
        scope.launch {
            sendingPassphrase = true
            controller.sendPassphrase(chars, pressEnter = true)
            sendingPassphrase = false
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
        // Top status/guidance bar
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                BasicText(
                    text = stringResource(R.string.hid_latin_only_note),
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                )
                TigerButton(
                    text = stringResource(R.string.action_close),
                    onClick = onBack,
                    style = TigerButtonStyle.Quiet,
                )
            }

            when (hidStatus.state) {
                HidState.UNSUPPORTED -> {
                    TigerNotice(
                        title = stringResource(R.string.hid_unsupported_title),
                        body = stringResource(R.string.hid_unsupported_body),
                        tone = TigerNoticeTone.Stop,
                    )
                }
                HidState.PERMISSION_NEEDED -> {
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
                HidState.BLUETOOTH_OFF -> {
                    TigerNotice(
                        title = stringResource(R.string.hid_bt_off_title),
                        body = stringResource(R.string.hid_bt_off_body),
                        tone = TigerNoticeTone.Warn,
                        actions = {
                            TigerButton(
                                text = stringResource(R.string.hid_open_bt_settings),
                                onClick = {
                                    context.startActivity(
                                        Intent(Settings.ACTION_BLUETOOTH_SETTINGS)
                                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                                    )
                                },
                                style = TigerButtonStyle.Primary,
                            )
                        },
                    )
                }
                HidState.REGISTERING, HidState.WAITING_FOR_HOST, HidState.IDLE -> {
                    TigerNotice(
                        title = stringResource(R.string.hid_waiting_title),
                        body = stringResource(R.string.hid_waiting_body),
                        tone = TigerNoticeTone.Neutral,
                        actions = {
                            TigerButton(
                                text = stringResource(R.string.hid_open_bt_settings),
                                onClick = {
                                    context.startActivity(
                                        Intent(Settings.ACTION_BLUETOOTH_SETTINGS)
                                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                                    )
                                },
                                style = TigerButtonStyle.Quiet,
                            )
                        },
                    )
                    for (host in hidStatus.bondedHosts.take(3)) {
                        TigerRow(
                            title = host.name ?: host.address,
                            subtitle = stringResource(R.string.hid_tap_to_connect),
                            leadingIcon = R.drawable.ic_bluetooth,
                            onClick = { controller.connectHost(host) },
                        )
                    }
                }
                HidState.CONNECTED -> {
                    // Hidden passphrase field that sends key by key and forgets immediately
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        TigerField(
                            value = passphrase,
                            onValueChange = { passphrase = it },
                            placeholder = stringResource(R.string.hid_passphrase_hint),
                            singleLine = true,
                            visualTransformation = PasswordVisualTransformation(),
                            keyboardOptions = KeyboardOptions(
                                keyboardType = KeyboardType.Password,
                                autoCorrectEnabled = false,
                                imeAction = ImeAction.Send,
                            ),
                            keyboardActions = KeyboardActions(onSend = { sendPassphraseNow() }),
                            modifier = Modifier.weight(1f),
                        )
                        TigerButton(
                            text = stringResource(R.string.type_send),
                            onClick = { sendPassphraseNow() },
                            enabled = passphrase.isNotEmpty() && !sendingPassphrase,
                            style = TigerButtonStyle.Primary,
                        )
                    }
                }
            }
        }

        // Same trackpad
        Box(modifier = Modifier.weight(1f)) {
            TrackpadScreen(
                deskStatus = hidDeskStatus,
                settings = trackpadSettings,
                sink = hidTrackpadSink,
                onUpdateSettings = onUpdateTrackpadSettings,
                enabledOverride = isConnected,
            )
        }

        // Same key strip
        DeskKeyStrip(
            enabled = isConnected,
            terminalMode = false,
            sink = hidKeySink,
        )
    }
}
