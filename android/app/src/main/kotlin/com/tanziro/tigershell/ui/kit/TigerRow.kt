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
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.ui.theme.TigerTheme

@Composable
fun TigerRow(
    title: String,
    modifier: Modifier = Modifier,
    subtitle: String? = null,
    @DrawableRes leadingIcon: Int? = null,
    leadingTint: Color? = null,
    selected: Boolean = false,
    onClick: (() -> Unit)? = null,
    trailing: (@Composable RowScope.() -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()

    val bgTarget = when {
        selected -> colours.accentSoft
        pressed && onClick != null -> colours.surfaceHover
        else -> colours.surfaceRaised
    }
    val bg by animateColorAsState(
        targetValue = bgTarget,
        animationSpec = tween(durationMillis = 120),
        label = "rowBg",
    )

    val clickModifier = if (onClick != null) {
        Modifier.clickable(
            interactionSource = interactionSource,
            indication = null,
            onClick = onClick,
        )
    } else {
        Modifier
    }

    val scaledMinHeight = (48f * TigerTheme.type.scale.coerceAtLeast(1f)).dp

    Row(
        modifier = modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = scaledMinHeight)
            .clip(TigerTheme.shapes.card)
            .background(bg)
            .then(clickModifier)
            .padding(horizontal = 16.dp, vertical = (12f * TigerTheme.type.scale.coerceAtLeast(1f)).dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        if (leadingIcon != null) {
            TigerIcon(
                resId = leadingIcon,
                size = 20.dp,
                tint = leadingTint ?: if (selected) colours.accentBase else colours.textSecondary,
            )
        }
        Column(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(2.dp),
        ) {
            BasicText(
                text = title,
                style = TigerTheme.type.section.copy(
                    color = if (selected) colours.accentBase else colours.textPrimary,
                ),
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
            )
            if (!subtitle.isNullOrEmpty()) {
                BasicText(
                    text = subtitle,
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                    maxLines = 4,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        if (trailing != null) {
            trailing()
        }
    }
}
