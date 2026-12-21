/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.kit

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.ui.theme.TigerTheme

@Composable
fun TigerKey(
    label: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    active: Boolean = false,
    enabled: Boolean = true,
    idleBackground: Color? = null,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()

    val disabledScale = if (enabled) 1f else 0.45f
    val baseIdle = idleBackground ?: if (colours.isLight) colours.surfaceWindow else colours.surfaceRaised
    val bgTarget = when {
        active -> colours.accentBase
        pressed && enabled -> colours.surfaceHover
        else -> baseIdle
    }.let { it.copy(alpha = it.alpha * disabledScale) }

    val bg by animateColorAsState(
        targetValue = bgTarget,
        animationSpec = tween(durationMillis = 120),
        label = "keyBg",
    )
    val fg = (if (active) colours.accentOn else colours.textPrimary).let {
        it.copy(alpha = it.alpha * disabledScale)
    }

    Box(
        modifier = modifier
            .defaultMinSize(minWidth = 48.dp, minHeight = TigerTheme.spacing.minTouch)
            .clip(TigerTheme.shapes.key)
            .background(bg)
            .clickable(
                enabled = enabled,
                role = Role.Button,
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 12.dp, vertical = 10.dp),
        contentAlignment = Alignment.Center,
    ) {
        BasicText(
            text = label,
            style = TigerTheme.type.bodyMedium.copy(color = fg),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}
