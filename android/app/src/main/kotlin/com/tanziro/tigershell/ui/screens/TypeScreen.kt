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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.SpecialKeys
import com.tanziro.tigershell.desk.TypingHistory
import com.tanziro.tigershell.link.DeskInputSender
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerField
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerSwitch
import com.tanziro.tigershell.ui.theme.TigerTheme
import kotlinx.coroutines.launch

@Composable
fun TypeScreen(
    deskStatus: DeskStatus,
    inputSender: DeskInputSender?,
    terminalMode: Boolean,
    onSetTerminalMode: (Boolean) -> Unit,
    pinnedSnippets: List<String>,
    onTogglePin: (String) -> Unit,
    recentInMemory: List<String>,
    onRecordRecent: (String) -> Unit,
    onOpenVoice: (() -> Unit)? = null,
    keyStripContent: (@Composable () -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val scope = rememberCoroutineScope()

    var draft by remember { mutableStateOf("") }
    var lastSentForUndo by remember { mutableStateOf<String?>(null) }
    var sending by remember { mutableStateOf(false) }

    fun performSend(text: String, pressEnter: Boolean, fromDraft: Boolean) {
        if (!deskStatus.isConnected || text.isEmpty() || inputSender == null) return
        scope.launch {
            sending = true
            val ok = inputSender.sendFinishedText(
                text = text,
                forTerminal = terminalMode,
                pressEnter = pressEnter,
            )
            sending = false
            if (ok) {
                onRecordRecent(text)
                if (fromDraft) {
                    lastSentForUndo = draft
                    draft = ""
                }
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .imePadding(),
    ) {
        ScreenHeader(
            title = stringResource(R.string.type_title),
            deskStatus = deskStatus,
            trailing = if (onOpenVoice != null) {
                {
                    Box(
                        modifier = Modifier
                            .defaultMinSize(minWidth = 48.dp, minHeight = 48.dp)
                            .clip(TigerTheme.shapes.button)
                            .background(colours.surfaceRaised)
                            .clickable(
                                interactionSource = remember { MutableInteractionSource() },
                                indication = null,
                                onClick = onOpenVoice,
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        TigerIcon(
                            resId = R.drawable.ic_microphone,
                            contentDescription = stringResource(R.string.type_voice_action),
                            size = 20.dp,
                            tint = colours.textPrimary,
                        )
                    }
                }
            } else {
                null
            },
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (!deskStatus.isConnected) {
                TigerNotice(
                    title = stringResource(R.string.type_not_connected),
                    tone = TigerNoticeTone.Neutral,
                )
            }

            // Native keyboard input field (no IME interception, preserves swipe/speech/phonetic Bangla)
            TigerField(
                value = draft,
                onValueChange = { draft = it },
                placeholder = stringResource(R.string.type_field_hint),
                minLines = 5,
                maxLines = 9,
                modifier = Modifier.onPreviewKeyEvent { event ->
                    if (event.type == KeyEventType.KeyDown &&
                        event.key == Key.Backspace &&
                        draft.isEmpty() &&
                        deskStatus.isConnected
                    ) {
                        inputSender?.sendKey(specialKey = SpecialKeys.BACKSPACE)
                        true
                    } else {
                        false
                    }
                },
            )

            // Undo bar immediately after clearing the field
            if (lastSentForUndo != null && draft.isEmpty()) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(TigerTheme.shapes.card)
                        .background(colours.surfaceRaised)
                        .padding(horizontal = 14.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    BasicText(
                        text = stringResource(R.string.type_sent_feedback),
                        style = TigerTheme.type.body.copy(color = colours.stateOk),
                    )
                    TigerButton(
                        text = stringResource(R.string.type_undo),
                        onClick = {
                            draft = lastSentForUndo ?: ""
                            lastSentForUndo = null
                        },
                        style = TigerButtonStyle.Quiet,
                    )
                }
            }

            // Primary send actions
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                TigerButton(
                    text = stringResource(R.string.type_send),
                    onClick = { performSend(draft, pressEnter = false, fromDraft = true) },
                    enabled = deskStatus.isConnected && draft.isNotEmpty() && !sending,
                    style = TigerButtonStyle.Primary,
                    modifier = Modifier.weight(1f),
                )
                TigerButton(
                    text = stringResource(R.string.type_send_enter),
                    onClick = { performSend(draft, pressEnter = true, fromDraft = true) },
                    enabled = deskStatus.isConnected && draft.isNotEmpty() && !sending,
                    style = TigerButtonStyle.Quiet,
                    modifier = Modifier.weight(1.3f),
                )
            }

            // Terminal switch (remembered)
            TigerRow(
                title = stringResource(R.string.type_terminal),
                subtitle = stringResource(R.string.type_terminal_sub),
                leadingIcon = R.drawable.ic_terminal,
                onClick = { onSetTerminalMode(!terminalMode) },
                trailing = {
                    TigerSwitch(
                        checked = terminalMode,
                        onCheckedChange = onSetTerminalMode,
                    )
                },
            )

            // Pinned items (persisted only when explicitly pinned)
            if (pinnedSnippets.isNotEmpty()) {
                BasicText(
                    text = stringResource(R.string.type_pinned_section),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 4.dp),
                )
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (item in pinnedSnippets) {
                        SnippetRow(
                            text = item,
                            pinned = true,
                            enabled = deskStatus.isConnected,
                            onSendAgain = { performSend(item, pressEnter = false, fromDraft = false) },
                            onTogglePin = { onTogglePin(item) },
                        )
                    }
                }
            }

            // Recent sent (last 10 in memory only)
            val unpinnedRecent = recentInMemory.filterNot { it in pinnedSnippets }
            if (unpinnedRecent.isNotEmpty()) {
                BasicText(
                    text = stringResource(R.string.type_recent_section),
                    style = TigerTheme.type.label.copy(color = colours.textTertiary),
                    modifier = Modifier.padding(top = 4.dp),
                )
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (item in unpinnedRecent.take(TypingHistory.MAX_RECENT)) {
                        SnippetRow(
                            text = item,
                            pinned = false,
                            enabled = deskStatus.isConnected,
                            onSendAgain = { performSend(item, pressEnter = false, fromDraft = false) },
                            onTogglePin = { onTogglePin(item) },
                        )
                    }
                }
            }

            Spacer(Modifier.height(8.dp))
        }

        if (keyStripContent != null) {
            keyStripContent()
        }
    }
}

@Composable
private fun SnippetRow(
    text: String,
    pinned: Boolean,
    enabled: Boolean,
    onSendAgain: () -> Unit,
    onTogglePin: () -> Unit,
) {
    val colours = TigerTheme.colours
    TigerRow(
        title = text,
        onClick = if (enabled) onSendAgain else null,
        trailing = {
            Box(
                modifier = Modifier
                    .defaultMinSize(minWidth = 48.dp, minHeight = 48.dp)
                    .clip(TigerTheme.shapes.button)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = onTogglePin,
                    ),
                contentAlignment = Alignment.Center,
            ) {
                TigerIcon(
                    resId = R.drawable.ic_push_pin,
                    contentDescription = stringResource(
                        if (pinned) R.string.type_unpin else R.string.type_pin,
                    ),
                    size = 18.dp,
                    tint = if (pinned) colours.accentBase else colours.textTertiary,
                )
            }
        },
    )
}
