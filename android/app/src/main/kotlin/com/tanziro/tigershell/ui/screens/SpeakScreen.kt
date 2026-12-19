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
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsPadding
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
import com.tanziro.tigershell.link.DeskConnection
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerTile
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
    FAILED,
}

@Composable
fun SpeakScreen(
    deskStatus: DeskStatus,
    connectionProvider: () -> DeskConnection?,
    micAllowedForDesk: Boolean = true,
    onClose: () -> Unit,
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

    var phase by remember { mutableStateOf(SpeakPhase.IDLE) }
    var elapsedSec by remember { mutableLongStateOf(0L) }
    var writtenPreview by remember { mutableStateOf<String?>(null) }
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
        } else if (phase == SpeakPhase.IDLE) {
            elapsedSec = 0L
            for (i in bars.indices) bars[i] = 0.15f
        }
    }

    fun sendClipAndWatchDesk() {
        val clip = recorder.stopAndFinish()
        if (clip == null) {
            phase = SpeakPhase.IDLE
            return
        }
        val conn = connectionProvider()
        if (conn == null) {
            clip.file.delete()
            phase = SpeakPhase.FAILED
            return
        }

        phase = SpeakPhase.SENDING
        writtenPreview = null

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
            // Watch for Tiger Shell / SayDraft notification packet confirming the desk typed it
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
                        text.contains("Typed", ignoreCase = true)
                }
            }
            if (reply != null) {
                writtenPreview = reply.getStringOrNull("text")?.takeIf { it.isNotBlank() }
                phase = SpeakPhase.WRITTEN
            } else {
                phase = SpeakPhase.WRITTEN
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow)
            .windowInsetsPadding(WindowInsets.statusBars)
            .windowInsetsPadding(WindowInsets.navigationBars),
    ) {
        // Header matching 8.10-speak
        ScreenHeader(
            title = stringResource(R.string.speak_title),
            deskStatus = deskStatus,
            trailing = {
                Box(
                    modifier = Modifier
                        .defaultMinSize(minWidth = 48.dp, minHeight = 48.dp)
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
                        size = 20.dp,
                        tint = colours.textPrimary,
                    )
                }
            },
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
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
            } else if (!hasMicPermission) {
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

            // Explanation / transcription result tile matching 8.10-speak
            TigerTile(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth(),
            ) {
                Column(
                    modifier = Modifier.fillMaxSize(),
                    verticalArrangement = Arrangement.SpaceBetween,
                ) {
                    when (phase) {
                        SpeakPhase.WRITTEN -> {
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                BasicText(
                                    text = stringResource(R.string.speak_written_on_desk),
                                    style = TigerTheme.type.section.copy(color = colours.stateOk),
                                )
                                if (!writtenPreview.isNullOrBlank()) {
                                    BasicText(
                                        text = writtenPreview!!,
                                        style = TigerTheme.type.title.copy(color = colours.textPrimary),
                                    )
                                }
                            }
                        }
                        SpeakPhase.SENDING -> {
                            BasicText(
                                text = stringResource(R.string.speak_sending),
                                style = TigerTheme.type.section.copy(color = colours.accentBase),
                            )
                        }
                        SpeakPhase.WAITING_DESK -> {
                            BasicText(
                                text = stringResource(R.string.speak_waiting_desk),
                                style = TigerTheme.type.section.copy(color = colours.accentBase),
                            )
                        }
                        SpeakPhase.FAILED -> {
                            BasicText(
                                text = stringResource(R.string.speak_failed),
                                style = TigerTheme.type.section.copy(color = colours.stateStop),
                            )
                        }
                        else -> {
                            Spacer(Modifier.height(1.dp))
                        }
                    }

                    BasicText(
                        text = stringResource(R.string.speak_privacy_note),
                        style = TigerTheme.type.body.copy(color = colours.textSecondary),
                    )
                }
            }
        }

        // Bottom waveform + hold-to-talk button panel matching 8.10-speak
        val canRecord = deskStatus.isConnected && hasMicPermission && micAllowedForDesk
        val buttonBg by animateColorAsState(
            targetValue = when (phase) {
                SpeakPhase.RECORDING, SpeakPhase.CANCELLING -> colours.stateStop
                else -> if (canRecord) colours.accentBase else colours.surfaceRaised
            },
            animationSpec = tween(durationMillis = 120),
            label = "micBg",
        )
        val buttonFg = when {
            phase == SpeakPhase.RECORDING || phase == SpeakPhase.CANCELLING -> colours.surfaceWindow
            canRecord -> colours.accentOn
            else -> colours.textTertiary
        }

        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            val bn = isBanglaLocale()
            BasicText(
                text = LocaleDigits.formatTimer(elapsedSec, bn),
                style = TigerTheme.type.mono.copy(color = colours.textSecondary),
            )

            // Waveform bars
            val waveColour = if (phase == SpeakPhase.CANCELLING) colours.stateStop else colours.accentBase
            Canvas(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(52.dp)
                    .padding(horizontal = 24.dp),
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

            // Hold-to-talk circular button with slide-away to cancel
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
                                sendClipAndWatchDesk()
                            }
                        }
                    },
                contentAlignment = Alignment.Center,
            ) {
                TigerIcon(
                    resId = R.drawable.ic_waveform,
                    contentDescription = stringResource(R.string.speak_hold_hint),
                    size = 32.dp,
                    tint = buttonFg,
                )
            }

            BasicText(
                text = when (phase) {
                    SpeakPhase.RECORDING -> stringResource(R.string.speak_release_or_slide)
                    SpeakPhase.CANCELLING -> stringResource(R.string.speak_release_to_cancel)
                    else -> stringResource(R.string.speak_hold_hint)
                },
                style = TigerTheme.type.body.copy(
                    color = if (phase == SpeakPhase.CANCELLING) colours.stateStop else colours.textSecondary,
                    textAlign = TextAlign.Center,
                ),
            )
        }
    }
}
