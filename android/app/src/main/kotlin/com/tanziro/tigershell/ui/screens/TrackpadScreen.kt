/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import android.os.SystemClock
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.MotionBatcher
import com.tanziro.tigershell.desk.PointerAccelerator
import com.tanziro.tigershell.desk.SpecialKeys
import com.tanziro.tigershell.desk.TrackpadSettings
import com.tanziro.tigershell.ui.kit.TigerActionRow
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerKey
import com.tanziro.tigershell.ui.kit.TigerLargeCard
import com.tanziro.tigershell.ui.kit.TigerPageHeader
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerSheet
import com.tanziro.tigershell.ui.kit.TigerSwitch
import com.tanziro.tigershell.ui.kit.TigerWideButton
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.abs
import kotlin.math.hypot

interface TrackpadSink {
    fun onMove(dx: Float, dy: Float)
    fun onScroll(dx: Float, dy: Float)
    fun onClick()
    fun onRightClick()
    fun onMiddleClick()
    fun onDragStart()
    fun onDragEnd()
    fun onQuickKey(specialKey: Int?, ctrl: Boolean = false, alt: Boolean = false, superKey: Boolean = false)
}

@Composable
fun TrackpadScreen(
    deskStatus: DeskStatus,
    settings: TrackpadSettings,
    sink: TrackpadSink,
    onUpdateSettings: (TrackpadSettings) -> Unit,
    headerActionLabel: String? = null,
    onHeaderAction: (() -> Unit)? = null,
    enabledOverride: Boolean? = null,
    waitingFilesCount: Int = 0,
    onOpenWaitingFiles: (() -> Unit)? = null,
    noticesCount: Int = 0,
    onOpenNotices: (() -> Unit)? = null,
    onLookAgain: (() -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()

    // R21.4: Out of reach (paired desk currently unreachable; last tab stays)
    if (deskStatus.isPaired && !deskStatus.isConnected) {
        val lastSeen = LocaleDigits.localize(deskStatus.lastSeenTime ?: "—", bn)
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(colours.surfaceWindow),
        ) {
            TigerPageHeader(
                title = stringResource(R.string.trackpad_title),
                statusText = stringResource(R.string.status_away_since, lastSeen),
                statusDotColour = colours.textTertiary,
            )

            Column(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                TigerLargeCard(
                    modifier = Modifier.height(330.dp),
                ) {
                    Box(
                        modifier = Modifier.fillMaxSize(),
                        contentAlignment = Alignment.Center,
                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            modifier = Modifier.padding(horizontal = 12.dp),
                        ) {
                            TigerIcon(
                                resId = R.drawable.ic_monitor,
                                size = 26.dp,
                                tint = colours.textTertiary,
                            )
                            Spacer(Modifier.height(16.dp))
                            BasicText(
                                text = stringResource(R.string.trackpad_out_of_reach_title),
                                style = TigerTheme.type.cardTitle.copy(
                                    color = colours.textPrimary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            Spacer(Modifier.height(8.dp))
                            BasicText(
                                text = stringResource(R.string.trackpad_out_of_reach_body, lastSeen),
                                style = TigerTheme.type.cardBody.copy(
                                    color = colours.textSecondary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                        }
                    }
                }

                if (waitingFilesCount > 0) {
                    val waitingTitle = if (waitingFilesCount == 1) {
                        stringResource(R.string.trackpad_waiting_files_one)
                    } else {
                        LocaleDigits.localize(
                            stringResource(R.string.trackpad_waiting_files_many, waitingFilesCount),
                            bn,
                        )
                    }
                    TigerActionRow(
                        title = waitingTitle,
                        subtitle = stringResource(R.string.trackpad_waiting_files_sub),
                        leadingIcon = R.drawable.ic_file_text,
                        leadingTint = colours.textSecondary,
                        onClick = onOpenWaitingFiles,
                        trailing = {
                            TigerIcon(
                                resId = R.drawable.ic_caret_right,
                                size = 14.dp,
                                tint = colours.textTertiary,
                            )
                        },
                    )
                }
            }

            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(start = 16.dp, end = 16.dp, bottom = 16.dp),
            ) {
                TigerWideButton(
                    text = stringResource(R.string.find_desk_refresh),
                    onClick = { onLookAgain?.invoke() },
                    primary = false,
                )
            }
        }
        return
    }

    // R21.6: The desk is locked (trackpad waits; unlocking from phone is P03 so not offered)
    if (deskStatus.isConnected && deskStatus.isLocked) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(colours.surfaceWindow),
        ) {
            TigerPageHeader(
                title = stringResource(R.string.trackpad_title),
                statusText = stringResource(R.string.status_near_locked),
                statusDotColour = colours.stateWarn,
            )

            Column(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                TigerLargeCard(
                    modifier = Modifier.height(330.dp),
                ) {
                    Box(
                        modifier = Modifier.fillMaxSize(),
                        contentAlignment = Alignment.Center,
                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            modifier = Modifier.padding(horizontal = 14.dp),
                        ) {
                            TigerIcon(
                                resId = R.drawable.ic_lock_simple,
                                size = 26.dp,
                                tint = colours.textSecondary,
                            )
                            Spacer(Modifier.height(16.dp))
                            BasicText(
                                text = stringResource(R.string.trackpad_locked_title),
                                style = TigerTheme.type.cardTitle.copy(
                                    color = colours.textPrimary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                            Spacer(Modifier.height(8.dp))
                            BasicText(
                                text = stringResource(R.string.trackpad_locked_body),
                                style = TigerTheme.type.cardBody.copy(
                                    color = colours.textSecondary,
                                    textAlign = TextAlign.Center,
                                ),
                            )
                        }
                    }
                }

                if (noticesCount > 0) {
                    val noticesTitle = if (noticesCount == 1) {
                        stringResource(R.string.trackpad_notices_one)
                    } else {
                        LocaleDigits.localize(
                            stringResource(R.string.trackpad_notices_many, noticesCount),
                            bn,
                        )
                    }
                    TigerActionRow(
                        title = noticesTitle,
                        subtitle = stringResource(R.string.trackpad_notices_sub),
                        leadingIcon = R.drawable.ic_bell,
                        leadingTint = colours.textSecondary,
                        onClick = onOpenNotices,
                        trailing = {
                            TigerIcon(
                                resId = R.drawable.ic_caret_right,
                                size = 14.dp,
                                tint = colours.textTertiary,
                            )
                        },
                    )
                }
            }
        }
        return
    }

    val view = LocalView.current
    val scope = rememberCoroutineScope()
    val isActive = enabledOverride ?: deskStatus.isConnected

    var fingerDown by remember { mutableStateOf(false) }
    var showSettings by remember { mutableStateOf(false) }

    // Keep screen awake only while a finger is on the trackpad
    DisposableEffect(view, fingerDown) {
        view.keepScreenOn = fingerDown
        onDispose {
            view.keepScreenOn = false
        }
    }

    val currentSettings by rememberUpdatedState(settings)
    val currentSink by rememberUpdatedState(sink)
    val currentActive by rememberUpdatedState(isActive)

    val trailPoints = remember { mutableStateListOf<Offset>() }
    var inertiaJob by remember { mutableStateOf<Job?>(null) }

    var ctrlLatched by remember { mutableStateOf(false) }
    var altLatched by remember { mutableStateOf(false) }
    var superLatched by remember { mutableStateOf(false) }

    fun launchScrollInertia(vx: Float, vy: Float) {
        inertiaJob?.cancel()
        if (hypot(vx.toDouble(), vy.toDouble()) < 0.8) return
        inertiaJob = scope.launch {
            var curVx = vx
            var curVy = vy
            repeat(22) {
                delay(16L)
                curVx *= 0.84f
                curVy *= 0.84f
                if (abs(curVx) < 0.2f && abs(curVy) < 0.2f) return@launch
                if (currentActive) {
                    currentSink.onScroll(curVx, curVy)
                }
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(bottom = 12.dp),
    ) {
        ScreenHeader(
            title = deskStatus.deskName ?: stringResource(R.string.trackpad_title),
            deskStatus = deskStatus,
            trailing = {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (headerActionLabel != null && onHeaderAction != null && isActive) {
                        TigerButton(
                            text = headerActionLabel,
                            onClick = onHeaderAction,
                            style = TigerButtonStyle.Quiet,
                        )
                    }
                    TigerButton(
                        text = stringResource(R.string.trackpad_settings_btn),
                        onClick = { showSettings = true },
                        style = TigerButtonStyle.Quiet,
                        leadingIcon = R.drawable.ic_gear_six,
                    )
                }
            },
        )

        // Dotted trackpad surface + thin right-side scroll strip
        Row(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
                    .clip(TigerTheme.shapes.card)
                    .background(colours.surfaceRaised)
                    .pointerInput(Unit) {
                        val moveBatcher = MotionBatcher(16L)
                        val scrollBatcher = MotionBatcher(16L)
                        var lastTapUpTime = 0L

                        awaitEachGesture {
                            inertiaJob?.cancel()
                            val firstDown = awaitFirstDown(requireUnconsumed = false)
                            fingerDown = true
                            moveBatcher.reset()
                            scrollBatcher.reset()

                            val downTime = SystemClock.elapsedRealtime()
                            var maxPointers = 1
                            var totalTravel = 0f
                            var lastEventTime = downTime
                            var lastScrollVx = 0f
                            var lastScrollVy = 0f

                            // Tap, then hold and move -> drag
                            val isTapHoldDrag = currentActive &&
                                currentSettings.tapToClick &&
                                (downTime - lastTapUpTime) in 1L..260L
                            var dragActive = false

                            trailPoints.clear()
                            trailPoints.add(firstDown.position)

                            while (true) {
                                val event = awaitPointerEvent()
                                val pressed = event.changes.filter { it.pressed }
                                if (pressed.isEmpty()) break

                                val count = pressed.size
                                if (count > maxPointers) maxPointers = count

                                val now = SystemClock.elapsedRealtime()
                                val dt = (now - lastEventTime).coerceAtLeast(1L)
                                lastEventTime = now

                                if (count == 1) {
                                    val ch = pressed.first()
                                    val delta = ch.positionChange()
                                    if (delta != Offset.Zero) {
                                        totalTravel += hypot(delta.x.toDouble(), delta.y.toDouble()).toFloat()
                                        if (isTapHoldDrag && !dragActive && totalTravel > 6f) {
                                            dragActive = true
                                            currentSink.onDragStart()
                                        }
                                        if (currentActive) {
                                            val (sx, sy) = PointerAccelerator.scale(
                                                delta.x,
                                                delta.y,
                                                dt,
                                                currentSettings.speed,
                                            )
                                            moveBatcher.add(sx, sy, now)?.let { (bx, by) ->
                                                currentSink.onMove(bx, by)
                                            }
                                        }
                                        trailPoints.add(ch.position)
                                        if (trailPoints.size > 28) {
                                            trailPoints.removeAt(0)
                                        }
                                        ch.consume()
                                    }
                                } else if (count == 2) {
                                    var sumX = 0f
                                    var sumY = 0f
                                    for (ch in pressed) {
                                        val d = ch.positionChange()
                                        sumX += d.x
                                        sumY += d.y
                                        ch.consume()
                                    }
                                    val avgX = sumX / 2f
                                    val avgY = sumY / 2f
                                    totalTravel += hypot(avgX.toDouble(), avgY.toDouble()).toFloat()
                                    if (currentActive && (avgX != 0f || avgY != 0f)) {
                                        val dir = if (currentSettings.naturalScroll) 1f else -1f
                                        val sx = avgX * dir * 0.45f
                                        val sy = avgY * dir * 0.45f
                                        lastScrollVx = sx
                                        lastScrollVy = sy
                                        scrollBatcher.add(sx, sy, now)?.let { (bx, by) ->
                                            currentSink.onScroll(bx, by)
                                        }
                                    }
                                } else {
                                    for (ch in pressed) ch.consume()
                                }
                            }

                            val upTime = SystemClock.elapsedRealtime()
                            val elapsed = upTime - downTime

                            if (currentActive) {
                                moveBatcher.flush(upTime)?.let { (bx, by) ->
                                    currentSink.onMove(bx, by)
                                }
                                scrollBatcher.flush(upTime)?.let { (bx, by) ->
                                    currentSink.onScroll(bx, by)
                                }
                                if (dragActive) {
                                    currentSink.onDragEnd()
                                } else if (totalTravel < 18f && elapsed < 260L) {
                                    when (maxPointers) {
                                        1 -> if (currentSettings.tapToClick) {
                                            currentSink.onClick()
                                            lastTapUpTime = upTime
                                        }
                                        2 -> currentSink.onRightClick()
                                        3 -> currentSink.onMiddleClick()
                                    }
                                } else if (maxPointers == 2 && totalTravel >= 18f) {
                                    launchScrollInertia(lastScrollVx, lastScrollVy)
                                }
                            }

                            fingerDown = false
                            trailPoints.clear()
                        }
                    },
            ) {
                val dotColour = colours.lineHairline
                val trailColour = colours.accentBase
                Canvas(modifier = Modifier.fillMaxSize()) {
                    val step = 22.dp.toPx()
                    var x = step
                    while (x < size.width - step / 2f) {
                        var y = step
                        while (y < size.height - step / 2f) {
                            drawCircle(color = dotColour, radius = 1.5.dp.toPx(), center = Offset(x, y))
                            y += step
                        }
                        x += step
                    }
                    if (trailPoints.size >= 2) {
                        val path = Path().apply {
                            moveTo(trailPoints.first().x, trailPoints.first().y)
                            for (i in 1 until trailPoints.size) {
                                lineTo(trailPoints[i].x, trailPoints[i].y)
                            }
                        }
                        drawPath(
                            path = path,
                            color = trailColour.copy(alpha = 0.7f),
                            style = Stroke(
                                width = 3.dp.toPx(),
                                cap = StrokeCap.Round,
                                join = StrokeJoin.Round,
                            ),
                        )
                        drawCircle(
                            color = trailColour,
                            radius = 7.dp.toPx(),
                            center = trailPoints.last(),
                        )
                    }
                }
                BasicText(
                    text = if (isActive) {
                        stringResource(R.string.trackpad_hint)
                    } else {
                        stringResource(R.string.trackpad_not_connected)
                    },
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .padding(horizontal = 14.dp, vertical = 14.dp),
                )
            }

            // Thin right-edge scroll strip
            Box(
                modifier = Modifier
                    .width(28.dp)
                    .fillMaxHeight()
                    .clip(TigerTheme.shapes.card)
                    .background(colours.surfaceRaised)
                    .pointerInput(Unit) {
                        val stripBatcher = MotionBatcher(16L)
                        awaitEachGesture {
                            inertiaJob?.cancel()
                            awaitFirstDown(requireUnconsumed = false)
                            fingerDown = true
                            stripBatcher.reset()
                            var lastVy = 0f
                            while (true) {
                                val event = awaitPointerEvent()
                                val ch = event.changes.firstOrNull { it.pressed } ?: break
                                val dy = ch.positionChange().y
                                ch.consume()
                                if (currentActive && dy != 0f) {
                                    val dir = if (currentSettings.naturalScroll) 1f else -1f
                                    val sy = dy * dir * 0.55f
                                    lastVy = sy
                                    val now = SystemClock.elapsedRealtime()
                                    stripBatcher.add(0f, sy, now)?.let { (_, by) ->
                                        currentSink.onScroll(0f, by)
                                    }
                                }
                            }
                            val now = SystemClock.elapsedRealtime()
                            if (currentActive) {
                                stripBatcher.flush(now)?.let { (_, by) ->
                                    currentSink.onScroll(0f, by)
                                }
                                launchScrollInertia(0f, lastVy)
                            }
                            fingerDown = false
                        }
                    },
                contentAlignment = Alignment.Center,
            ) {
                Box(
                    modifier = Modifier
                        .width(4.dp)
                        .height(48.dp)
                        .clip(RoundedCornerShape(2.dp))
                        .background(colours.lineStrong),
                )
            }
        }

        Spacer(Modifier.height(10.dp))

        // Two wide buttons at the bottom
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            TigerButton(
                text = stringResource(R.string.trackpad_click),
                onClick = { sink.onClick() },
                style = TigerButtonStyle.Quiet,
                enabled = isActive,
                modifier = Modifier.weight(1f),
            )
            TigerButton(
                text = stringResource(R.string.trackpad_right_click),
                onClick = { sink.onRightClick() },
                style = TigerButtonStyle.Quiet,
                enabled = isActive,
                modifier = Modifier.weight(1f),
            )
        }

        Spacer(Modifier.height(8.dp))

        // Compact modifier & key row matching 8.1-trackpad
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            TigerKey(
                label = stringResource(R.string.key_esc),
                onClick = {
                    sink.onQuickKey(SpecialKeys.ESCAPE, ctrlLatched, altLatched, superLatched)
                    ctrlLatched = false; altLatched = false; superLatched = false
                },
                enabled = isActive,
                idleBackground = colours.surfaceRaised,
                modifier = Modifier.weight(1f),
            )
            TigerKey(
                label = stringResource(R.string.key_tab),
                onClick = {
                    sink.onQuickKey(SpecialKeys.TAB, ctrlLatched, altLatched, superLatched)
                    ctrlLatched = false; altLatched = false; superLatched = false
                },
                enabled = isActive,
                idleBackground = colours.surfaceRaised,
                modifier = Modifier.weight(1f),
            )
            TigerKey(
                label = stringResource(R.string.key_ctrl),
                active = ctrlLatched,
                onClick = { ctrlLatched = !ctrlLatched },
                enabled = isActive,
                idleBackground = colours.surfaceRaised,
                modifier = Modifier.weight(1f),
            )
            TigerKey(
                label = stringResource(R.string.key_alt),
                active = altLatched,
                onClick = { altLatched = !altLatched },
                enabled = isActive,
                idleBackground = colours.surfaceRaised,
                modifier = Modifier.weight(1f),
            )
            TigerKey(
                label = stringResource(R.string.key_super),
                active = superLatched,
                onClick = {
                    if (!ctrlLatched && !altLatched && !superLatched) {
                        superLatched = true
                    } else {
                        superLatched = false
                        sink.onQuickKey(null, superKey = true)
                    }
                },
                enabled = isActive,
                idleBackground = colours.surfaceRaised,
                modifier = Modifier.weight(1f),
            )
        }
    }

    TigerSheet(
        visible = showSettings,
        title = stringResource(R.string.trackpad_settings_title),
        onDismiss = { showSettings = false },
    ) {
        TrackpadSettingsContent(
            settings = settings,
            onUpdate = onUpdateSettings,
        )
    }
}

@Composable
fun TrackpadSettingsContent(
    settings: TrackpadSettings,
    onUpdate: (TrackpadSettings) -> Unit,
) {
    val colours = TigerTheme.colours
    val speedChoices = listOf(
        0.65f to R.string.trackpad_speed_slow,
        1.0f to R.string.trackpad_speed_normal,
        1.5f to R.string.trackpad_speed_fast,
        2.1f to R.string.trackpad_speed_faster,
    )

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        BasicText(
            text = stringResource(R.string.trackpad_speed_label),
            style = TigerTheme.type.label.copy(color = colours.textTertiary),
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            for ((value, labelRes) in speedChoices) {
                val selected = abs(settings.speed - value) < 0.15f
                TigerKey(
                    label = stringResource(labelRes),
                    active = selected,
                    onClick = { onUpdate(settings.copy(speed = value)) },
                    idleBackground = colours.surfaceRaised,
                    modifier = Modifier.weight(1f),
                )
            }
        }

        TigerRow(
            title = stringResource(R.string.trackpad_natural_scroll),
            subtitle = stringResource(R.string.trackpad_natural_scroll_sub),
            onClick = { onUpdate(settings.copy(naturalScroll = !settings.naturalScroll)) },
            trailing = {
                TigerSwitch(
                    checked = settings.naturalScroll,
                    onCheckedChange = { onUpdate(settings.copy(naturalScroll = it)) },
                )
            },
        )

        TigerRow(
            title = stringResource(R.string.trackpad_tap_click),
            subtitle = stringResource(R.string.trackpad_tap_click_sub),
            onClick = { onUpdate(settings.copy(tapToClick = !settings.tapToClick)) },
            trailing = {
                TigerSwitch(
                    checked = settings.tapToClick,
                    onCheckedChange = { onUpdate(settings.copy(tapToClick = it)) },
                )
            },
        )

        TigerRow(
            title = stringResource(R.string.trackpad_volume_click),
            subtitle = stringResource(R.string.trackpad_volume_click_sub),
            onClick = { onUpdate(settings.copy(volumeKeysClick = !settings.volumeKeysClick)) },
            trailing = {
                TigerSwitch(
                    checked = settings.volumeKeysClick,
                    onCheckedChange = { onUpdate(settings.copy(volumeKeysClick = it)) },
                )
            },
        )
    }
}
