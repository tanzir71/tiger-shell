/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.kit

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale
import kotlinx.coroutines.delay
import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * Wraps any non-trackpad screen so a two-finger pinch grows or shrinks text and rows
 * between 85% and 160% in 5% steps and persists the scale.
 */
@Composable
fun PinchTextScaleBox(
    enabled: Boolean,
    textScale: Float,
    onScaleChange: (Float) -> Unit,
    modifier: Modifier = Modifier,
    content: @Composable BoxScope.() -> Unit,
) {
    val colours = TigerTheme.colours
    val currentScale by rememberUpdatedState(textScale)
    val currentOnChange by rememberUpdatedState(onScaleChange)
    val currentEnabled by rememberUpdatedState(enabled)

    var showPill by remember { mutableStateOf(false) }
    var lastInteractionToken by remember { mutableFloatStateOf(0f) }

    LaunchedEffect(lastInteractionToken) {
        if (lastInteractionToken > 0f) {
            showPill = true
            delay(1_600L)
            showPill = false
        }
    }

    Box(
        modifier = modifier.pointerInput(Unit) {
            awaitEachGesture {
                awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
                var liveScale = currentScale
                var pinched = false
                while (true) {
                    val event = awaitPointerEvent(PointerEventPass.Initial)
                    val pressed = event.changes.filter { it.pressed }
                    if (pressed.isEmpty()) break
                    if (currentEnabled && pressed.size == 2) {
                        val zoom = event.calculateZoom()
                        if (abs(zoom - 1f) > 0.01f) {
                            pinched = true
                            liveScale = (liveScale * zoom).coerceIn(MIN_SCALE, MAX_SCALE)
                            val snapped = snapToStep(liveScale)
                            if (abs(snapped - currentScale) >= 0.001f) {
                                currentOnChange(snapped)
                            }
                            lastInteractionToken += 1f
                            for (ch in pressed) {
                                ch.consume()
                            }
                        }
                    }
                }
                if (pinched) {
                    currentOnChange(snapToStep(liveScale))
                    lastInteractionToken += 1f
                }
            }
        },
    ) {
        content()

        AnimatedVisibility(
            visible = showPill && enabled,
            enter = fadeIn(animationSpec = tween(durationMillis = 120)),
            exit = fadeOut(animationSpec = tween(durationMillis = 120)),
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(top = 12.dp, end = 16.dp),
        ) {
            val pct = (textScale * 100f).roundToInt()
            val bn = isBanglaLocale()
            Box(
                modifier = Modifier
                    .clip(RoundedCornerShape(16.dp))
                    .background(colours.surfaceRaised)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = {
                            onScaleChange(1f)
                            lastInteractionToken += 1f
                        },
                    )
                    .padding(horizontal = 12.dp, vertical = 6.dp),
            ) {
                BasicText(
                    text = LocaleDigits.localize(stringResource(R.string.text_scale_percent, pct), bn),
                    style = TigerTheme.type.label.copy(color = colours.accentBase),
                )
            }
        }
    }
}

private const val MIN_SCALE = 0.85f
private const val MAX_SCALE = 1.60f

private fun snapToStep(raw: Float): Float {
    val clamped = raw.coerceIn(MIN_SCALE, MAX_SCALE)
    return (clamped * 20f).roundToInt() / 20f
}
