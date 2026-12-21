/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskConnection
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerLargeCard
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerPageHeader
import com.tanziro.tigershell.ui.kit.refineBottomInsetPadding
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale
import com.tanziro.tigershell.voice.VoiceRecorder
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.firstOrNull
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.math.hypot

private enum class SpeakPhase {
    IDLE,
    RECORDING,
    CANCELLING,
    SENDING,
    WAITING_DESK,
    WRITTEN,
    NOTHING_HEARD,
    FAILED,
}

@Composable
fun SpeakScreen(
    deskStatus: DeskStatus,
    connectionProvider: () -> DeskConnection?,
    micAllowedForDesk: Boolean = true,
    onClose: () -> Unit,
    targetSubtitle: String? = null,
    initialTranscript: String = "",
    initialNothingHeard: Boolean = false,
    showCloseButton: Boolean = true,
) {
    val colours = TigerTheme.colours
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val density = LocalDensity.current
    val cancelDragPx = with(density) { 90.dp.toPx() }

    val recorder = remember(context) { VoiceRecorder(context) }
    DisposableEffect(recorder) {
        onDispose { recorder.stopAndDiscard() }
    }

    var hasMicPermission by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
                PackageManager.PERMISSION_GRANTED,
        )
    }
    val micPermissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted ->
        hasMicPermission = granted
    }

    var phase by remember {
        mutableStateOf(if (initialNothingHeard) SpeakPhase.NOTHING_HEARD else SpeakPhase.IDLE)
    }
    var elapsedSec by remember { mutableLongStateOf(0L) }
    var transcriptText by remember { mutableStateOf(initialTranscript) }
    val bars = remember { mutableStateListOf<Float>().apply { repeat(22) { add(0.15f) } } }

    val currentDeskConnected by rememberUpdatedState(deskStatus.isConnected)
    val currentHasMic by rememberUpdatedState(hasMicPermission)
    val currentMicAllowed by rememberUpdatedState(micAllowedForDesk)

    LaunchedEffect(phase) {
        if (phase == SpeakPhase.RECORDING || phase == SpeakPhase.CANCELLING) {
            val start = System.currentTimeMillis()
            while (phase == SpeakPhase.RECORDING || phase == SpeakPhase.CANCELLING) {
                elapsedSec = (System.currentTimeMillis() - start) / 1000L
                val amp = recorder.currentAmplitudeNormalized()
                bars.removeAt(0)
                bars.add(amp)
                delay(70L)
            }
        } else {
            elapsedSec = 0L
            for (i in bars.indices) bars[i] = 0.15f
        }
    }

    fun sendClipAndWatchDesk(heldMs: Long) {
        val clip = recorder.stopAndFinish()
        // Short tap or silent clip: keep existing words untouched and show a quiet hint
        if (clip == null || heldMs < 350L) {
            clip?.file?.delete()
            phase = SpeakPhase.NOTHING_HEARD
            return
        }
        val conn = connectionProvider()
        if (conn == null) {
            clip.file.delete()
            phase = SpeakPhase.FAILED
            return
        }

        phase = SpeakPhase.SENDING

        scope.launch {
            val bytes = withContext(Dispatchers.IO) {
                try {
                    clip.file.readBytes()
                } finally {
                    clip.file.delete()
                }
            }
            val sendRes = conn.sendBytes(clip.wireFilename, bytes)
            if (sendRes.isFailure) {
                phase = SpeakPhase.FAILED
                return@launch
            }
            phase = SpeakPhase.WAITING_DESK
            val reply = withTimeoutOrNull(25_000L) {
                conn.packets.firstOrNull { np ->
                    if (np.type != "kdeconnect.notification") return@firstOrNull false
                    val appName = np.getString("appName")
                    val title = np.getString("title")
                    val text = np.getString("text")
                    appName.contains("Tiger", ignoreCase = true) ||
                        appName.contains("SayDraft", ignoreCase = true) ||
                        title.contains("Typed", ignoreCase = true) ||
                        title.contains("Written", ignoreCase = true) ||
                        title.contains("Nothing heard", ignoreCase = true) ||
                        text.contains("Typed", ignoreCase = true)
                }
            }
            val replyText = reply?.getStringOrNull("text")?.trim().orEmpty()
            val replyTitle = reply?.getString("title").orEmpty()
            if (replyTitle.contains("Nothing heard", ignoreCase = true)) {
                // Keep existing words; short silence is not an error
                phase = SpeakPhase.NOTHING_HEARD
            } else {
                if (replyText.isNotEmpty()) {
                    transcriptText = if (transcriptText.isBlank()) {
                        replyText
                    } else {
                        "$transcriptText $replyText"
                    }
                }
                phase = SpeakPhase.WRITTEN
            }
        }
    }

    val headerSubtitle = targetSubtitle ?: when (deskStatus.transport) {
        TransportKind.WIFI -> stringResource(R.string.status_connected_wifi)
        TransportKind.BLUETOOTH -> stringResource(R.string.status_connected_bluetooth)
        TransportKind.BOTH -> stringResource(R.string.status_connected_both)
        TransportKind.NONE -> stringResource(R.string.status_no_desk)
    }
    val headerDot = if (deskStatus.isConnected) colours.stateOk else colours.textTertiary

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow),
    ) {
        TigerPageHeader(
            title = stringResource(R.string.speak_title),
            statusText = headerSubtitle,
            statusDotColour = headerDot,
            trailing = if (showCloseButton) {
                {
                    Box(
                        modifier = Modifier
                            .defaultMinSize(minWidth = 40.dp, minHeight = 40.dp)
                            .clip(TigerTheme.shapes.button)
                            .background(colours.surfaceRaised)
                            .clickable(
                                interactionSource = remember { MutableInteractionSource() },
                                indication = null,
                                onClick = onClose,
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        TigerIcon(
                            resId = R.drawable.ic_x,
                            contentDescription = stringResource(R.string.action_close),
                            size = 18.dp,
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
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            if (!deskStatus.isConnected) {
                TigerNotice(
                    title = stringResource(R.string.speak_desk_not_reachable_title),
                    body = stringResource(R.string.speak_desk_not_reachable_body),
                    tone = TigerNoticeTone.Warn,
                )
            } else if (!micAllowedForDesk) {
                TigerNotice(
                    title = stringResource(R.string.speak_mic_disabled_title),
                    body = stringResource(R.string.speak_mic_disabled_body),
                    tone = TigerNoticeTone.Neutral,
                )
            } else if (!hasMicPermission && !initialNothingHeard) {
                TigerNotice(
                    title = stringResource(R.string.perm_mic_title),
                    body = stringResource(R.string.perm_mic_reason),
                    tone = TigerNoticeTone.Warn,
                    actions = {
                        TigerButton(
                            text = stringResource(R.string.perm_allow),
                            onClick = { micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO) },
                            style = TigerButtonStyle.Primary,
                        )
                    },
                )
            }

            // Transcript card matching R21.11 (height 250dp, words at top never lost, note at bottom)
            TigerLargeCard(
                modifier = Modifier.height(250.dp),
                contentPadding = PaddingValues(horizontal = 18.dp, vertical = 20.dp),
            ) {
                Column(
                    modifier = Modifier.fillMaxSize(),
                    verticalArrangement = Arrangement.SpaceBetween,
                ) {
                    if (transcriptText.isNotEmpty()) {
                        BasicText(
                            text = transcriptText,
                            style = TigerTheme.type.transcript.copy(color = colours.textPrimary),
                        )
                    } else {
                        Spacer(Modifier.height(1.dp))
                    }

                    when (phase) {
                        SpeakPhase.NOTHING_HEARD -> {
                            BasicText(
                                text = stringResource(R.string.speak_nothing_heard),
                                style = TigerTheme.type.rowSub.copy(color = colours.stateWarn),
                            )
                        }
                        SpeakPhase.SENDING -> {
                            BasicText(
                                text = stringResource(R.string.speak_sending),
                                style = TigerTheme.type.rowSub.copy(color = colours.accentBase),
                            )
                        }
                        SpeakPhase.WAITING_DESK -> {
                            BasicText(
                                text = stringResource(R.string.speak_waiting_desk),
                                style = TigerTheme.type.rowSub.copy(color = colours.accentBase),
                            )
                        }
                        SpeakPhase.WRITTEN -> {
                            BasicText(
                                text = stringResource(R.string.speak_written_on_desk),
                                style = TigerTheme.type.rowSub.copy(color = colours.stateOk),
                            )
                        }
                        SpeakPhase.FAILED -> {
                            BasicText(
                                text = stringResource(R.string.speak_failed),
                                style = TigerTheme.type.rowSub.copy(color = colours.stateStop),
                            )
                        }
                        else -> {
                            BasicText(
                                text = stringResource(R.string.speak_privacy_note),
                                style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                            )
                        }
                    }
                }
            }
        }

        // Bottom hold-to-talk zone (R21.11: 84dp circle at y=545.5, "Hold to talk" 16dp below)
        val canRecord = deskStatus.isConnected && (hasMicPermission || initialNothingHeard) && micAllowedForDesk
        val buttonBg by animateColorAsState(
            targetValue = when (phase) {
                SpeakPhase.CANCELLING -> colours.stateStop
                SpeakPhase.RECORDING -> colours.stateRecord
                else -> if (canRecord) colours.stateRecord else colours.surfaceRaised
            },
            animationSpec = tween(durationMillis = 120),
            label = "micBg",
        )
        val buttonFg = if (canRecord || phase == SpeakPhase.RECORDING || phase == SpeakPhase.CANCELLING) {
            Color.White
        } else {
            colours.textTertiary
        }

        Box(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth(),
            contentAlignment = Alignment.Center,
        ) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                if (phase == SpeakPhase.RECORDING || phase == SpeakPhase.CANCELLING) {
                    val bn = isBanglaLocale()
                    BasicText(
                        text = LocaleDigits.formatTimer(elapsedSec, bn),
                        style = TigerTheme.type.mono.copy(color = colours.textSecondary),
                    )
                    // High-contrast waveform on both dark and light (Padma) themes
                    val waveColour = if (phase == SpeakPhase.CANCELLING) colours.stateStop else colours.accentBase
                    Canvas(
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(48.dp)
                            .padding(horizontal = 36.dp),
                    ) {
                        val count = bars.size
                        val gap = 6.dp.toPx()
                        val barW = ((size.width - gap * (count - 1)) / count).coerceAtLeast(3.dp.toPx())
                        val centerY = size.height / 2f
                        for (i in 0 until count) {
                            val h = (bars[i] * size.height).coerceIn(6.dp.toPx(), size.height)
                            val x = i * (barW + gap)
                            drawRoundRect(
                                color = waveColour,
                                topLeft = Offset(x, centerY - h / 2f),
                                size = Size(barW, h),
                                cornerRadius = CornerRadius(barW / 2f, barW / 2f),
                            )
                        }
                    }
                }

                Box(
                    modifier = Modifier
                        .size(84.dp)
                        .clip(CircleShape)
                        .background(buttonBg)
                        .pointerInput(Unit) {
                            awaitEachGesture {
                                val down = awaitFirstDown(requireUnconsumed = false)
                                if (!currentDeskConnected || !currentHasMic || !currentMicAllowed) {
                                    return@awaitEachGesture
                                }
                                if (!recorder.start()) {
                                    phase = SpeakPhase.FAILED
                                    return@awaitEachGesture
                                }
                                val downAt = System.currentTimeMillis()
                                phase = SpeakPhase.RECORDING
                                val origin = down.position
                                var slidAway = false

                                while (true) {
                                    val event = awaitPointerEvent()
                                    val ch = event.changes.firstOrNull { it.pressed } ?: break
                                    val dist = hypot(
                                        (ch.position.x - origin.x).toDouble(),
                                        (ch.position.y - origin.y).toDouble(),
                                    ).toFloat()
                                    slidAway = dist > cancelDragPx
                                    phase = if (slidAway) SpeakPhase.CANCELLING else SpeakPhase.RECORDING
                                    ch.consume()
                                }

                                if (slidAway) {
                                    recorder.stopAndDiscard()
                                    phase = SpeakPhase.IDLE
                                } else {
                                    sendClipAndWatchDesk(System.currentTimeMillis() - downAt)
                                }
                            }
                        },
                    contentAlignment = Alignment.Center,
                ) {
                    TigerIcon(
                        resId = R.drawable.ic_microphone,
                        contentDescription = stringResource(R.string.speak_hold_hint),
                        size = 30.dp,
                        tint = buttonFg,
                    )
                }

                BasicText(
                    text = when (phase) {
                        SpeakPhase.RECORDING -> stringResource(R.string.speak_release_or_slide)
                        SpeakPhase.CANCELLING -> stringResource(R.string.speak_release_to_cancel)
                        else -> stringResource(R.string.speak_hold_hint)
                    },
                    style = TigerTheme.type.rowSub.copy(
                        color = if (phase == SpeakPhase.CANCELLING) colours.stateStop else colours.textSecondary,
                        textAlign = TextAlign.Center,
                    ),
                )
            }
        }
    }
}
