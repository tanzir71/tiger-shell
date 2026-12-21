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
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.ui.theme.TigerTheme

@Composable
fun refineTopInsetPadding(): Dp {
    val density = LocalDensity.current
    val statusTop = with(density) { WindowInsets.statusBars.getTop(density).toDp() }
    return maxOf(64.dp, statusTop + 16.dp)
}

@Composable
fun refineBottomInsetPadding(basePadding: Dp = 16.dp): Dp {
    val density = LocalDensity.current
    val navBottom = with(density) { WindowInsets.navigationBars.getBottom(density).toDp() }
    return maxOf(basePadding, navBottom)
}

@Composable
fun TigerPageHeader(
    title: String,
    statusText: String? = null,
    statusDotColour: Color? = null,
    modifier: Modifier = Modifier,
    trailing: (@Composable () -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val topPad = refineTopInsetPadding()
    val bottomPad = if (statusText != null) 14.dp else 14.dp

    Row(
        modifier = modifier
            .fillMaxWidth()
            .padding(start = 20.dp, end = 16.dp, top = topPad, bottom = bottomPad),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(3.dp),
        ) {
            BasicText(
                text = title,
                style = TigerTheme.type.pageTitle.copy(color = colours.textPrimary),
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            if (statusText != null) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(7.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .size(7.dp)
                            .clip(CircleShape)
                            .background(statusDotColour ?: colours.textTertiary),
                    )
                    BasicText(
                        text = statusText,
                        style = TigerTheme.type.rowSub.copy(color = colours.textSecondary),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
        }
        if (trailing != null) {
            trailing()
        }
    }
}

@Composable
fun TigerLargeCard(
    modifier: Modifier = Modifier,
    containerColour: Color? = null,
    contentPadding: PaddingValues = PaddingValues(18.dp),
    content: @Composable ColumnScope.() -> Unit,
) {
    val colours = TigerTheme.colours
    Column(
        modifier = modifier
            .fillMaxWidth()
            .clip(TigerTheme.shapes.cardLarge)
            .background(containerColour ?: colours.surfaceRaised)
            .padding(contentPadding),
        content = content,
    )
}

@Composable
fun TigerActionRow(
    title: String,
    subtitle: String? = null,
    subtitleColour: Color? = null,
    @DrawableRes leadingIcon: Int? = null,
    leadingTint: Color? = null,
    onClick: (() -> Unit)? = null,
    trailing: (@Composable () -> Unit)? = null,
    modifier: Modifier = Modifier,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val bg by animateColorAsState(
        targetValue = if (pressed && onClick != null) colours.surfaceHover else colours.surfaceRaised,
        animationSpec = tween(durationMillis = 120),
        label = "actionRowBg",
    )

    val clickMod = if (onClick != null) {
        Modifier.clickable(
            interactionSource = interactionSource,
            indication = null,
            onClick = onClick,
        )
    } else {
        Modifier
    }

    Row(
        modifier = modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = 60.dp)
            .clip(TigerTheme.shapes.row)
            .background(bg)
            .then(clickMod)
            .padding(horizontal = 16.dp, vertical = 11.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        if (leadingIcon != null) {
            TigerIcon(
                resId = leadingIcon,
                size = 20.dp,
                tint = leadingTint ?: colours.textSecondary,
            )
        }
        Column(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(2.dp),
        ) {
            BasicText(
                text = title,
                style = TigerTheme.type.rowTitle.copy(color = colours.textPrimary),
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            if (subtitle != null) {
                BasicText(
                    text = subtitle,
                    style = TigerTheme.type.rowSub.copy(color = subtitleColour ?: colours.textSecondary),
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        if (trailing != null) {
            trailing()
        }
    }
}

@Composable
fun TigerWideButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primary: Boolean = true,
    enabled: Boolean = true,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()

    val baseBg = if (primary) colours.accentBase else colours.surfaceRaised
    val pressedBg = if (primary) colours.accentBase.copy(alpha = 0.85f) else colours.surfaceHover
    val fg = if (primary) colours.accentOn else colours.textPrimary
    val disabledScale = if (enabled) 1f else 0.45f

    val targetBg = (if (pressed && enabled) pressedBg else baseBg).let {
        it.copy(alpha = it.alpha * disabledScale)
    }
    val effectiveFg = fg.copy(alpha = fg.alpha * disabledScale)
    val bg by animateColorAsState(
        targetValue = targetBg,
        animationSpec = tween(durationMillis = 120),
        label = "wideBtnBg",
    )

    val minH = (48f * TigerTheme.type.scale.coerceAtLeast(1f)).dp
    Box(
        modifier = modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = minH)
            .clip(TigerTheme.shapes.buttonWide)
            .background(bg)
            .clickable(
                enabled = enabled,
                role = Role.Button,
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 16.dp, vertical = 14.dp),
        contentAlignment = Alignment.Center,
    ) {
        BasicText(
            text = text,
            style = TigerTheme.type.buttonWide.copy(color = effectiveFg),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun TigerCompactButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primary: Boolean = true,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val baseBg = if (primary) colours.accentBase else colours.surfaceHover
    val bg by animateColorAsState(
        targetValue = if (pressed) baseBg.copy(alpha = 0.82f) else baseBg,
        animationSpec = tween(durationMillis = 120),
        label = "compactBtnBg",
    )
    val fg = if (primary) colours.accentOn else colours.textPrimary

    Box(
        modifier = modifier
            .defaultMinSize(minHeight = 36.dp)
            .clip(TigerTheme.shapes.button)
            .background(bg)
            .clickable(
                role = Role.Button,
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 14.dp, vertical = 9.dp),
        contentAlignment = Alignment.Center,
    ) {
        BasicText(
            text = text,
            style = TigerTheme.type.buttonCompact.copy(color = fg),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun TigerPillButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val colours = TigerTheme.colours
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val bg by animateColorAsState(
        targetValue = if (pressed) colours.lineStrong else colours.surfaceHover,
        animationSpec = tween(durationMillis = 120),
        label = "pillBtnBg",
    )

    Box(
        modifier = modifier
            .defaultMinSize(minHeight = 28.dp)
            .clip(TigerTheme.shapes.pill)
            .background(bg)
            .clickable(
                role = Role.Button,
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 12.dp, vertical = 6.dp),
        contentAlignment = Alignment.Center,
    ) {
        BasicText(
            text = text,
            style = TigerTheme.type.rowSub.copy(color = colours.textPrimary),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}
