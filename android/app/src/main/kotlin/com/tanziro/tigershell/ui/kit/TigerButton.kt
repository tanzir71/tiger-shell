/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.kit

import androidx.annotation.DrawableRes
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.ui.theme.TigerTheme

enum class TigerButtonStyle {
    Primary,
    Quiet,
    Stop,
}

@Composable
fun TigerButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    style: TigerButtonStyle = TigerButtonStyle.Primary,
    enabled: Boolean = true,
    @DrawableRes leadingIcon: Int? = null,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()

    val baseBg = when (style) {
        TigerButtonStyle.Primary -> colours.accentBase
        TigerButtonStyle.Quiet -> colours.surfaceRaised
        TigerButtonStyle.Stop -> colours.stateStop.copy(alpha = 0.22f)
    }
    val pressedBg = when (style) {
        TigerButtonStyle.Primary -> colours.accentBase.copy(alpha = 0.85f)
        TigerButtonStyle.Quiet -> colours.surfaceHover
        TigerButtonStyle.Stop -> colours.stateStop.copy(alpha = 0.34f)
    }
    val fg = when (style) {
        TigerButtonStyle.Primary -> colours.accentOn
        TigerButtonStyle.Quiet -> colours.textPrimary
        TigerButtonStyle.Stop -> colours.stateStop
    }

    val disabledScale = if (enabled) 1f else 0.45f
    val targetBg = (if (pressed && enabled) pressedBg else baseBg).let {
        it.copy(alpha = it.alpha * disabledScale)
    }
    val effectiveFg = fg.copy(alpha = fg.alpha * disabledScale)

    val bg by animateColorAsState(
        targetValue = targetBg,
        animationSpec = tween(durationMillis = 120),
        label = "buttonBg",
    )

    val scaledMinHeight = (48f * TigerTheme.type.scale.coerceAtLeast(1f)).dp

    Row(
        modifier = modifier
            .defaultMinSize(minHeight = scaledMinHeight)
            .clip(TigerTheme.shapes.button)
            .background(bg)
            .clickable(
                enabled = enabled,
                role = Role.Button,
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
    ) {
        if (leadingIcon != null) {
            TigerIcon(resId = leadingIcon, size = 18.dp, tint = effectiveFg)
        }
        BasicText(
            text = text,
            style = TigerTheme.type.section.copy(color = effectiveFg),
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
    }
}
