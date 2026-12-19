/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.kit

import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskTab
import com.tanziro.tigershell.ui.theme.TigerTheme

private data class NavPlace(
    val tab: DeskTab,
    @StringRes val labelRes: Int,
    @DrawableRes val iconRes: Int,
)

private val NavPlaces = listOf(
    NavPlace(DeskTab.TRACKPAD, R.string.nav_trackpad, R.drawable.ic_scan),
    NavPlace(DeskTab.TYPE, R.string.nav_type, R.drawable.ic_keyboard),
    NavPlace(DeskTab.FILES, R.string.nav_files, R.drawable.ic_arrows_clockwise),
    NavPlace(DeskTab.DESK, R.string.nav_desk, R.drawable.ic_squares_four),
)

@Composable
fun TigerBottomBar(
    current: DeskTab,
    onSelect: (DeskTab) -> Unit,
    modifier: Modifier = Modifier,
) {
    val colours = TigerTheme.colours

    Row(
        modifier = modifier
            .fillMaxWidth()
            .background(colours.surfaceSidebar)
            .windowInsetsPadding(WindowInsets.navigationBars)
            .padding(horizontal = 8.dp, vertical = 6.dp),
        horizontalArrangement = Arrangement.SpaceEvenly,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        for (place in NavPlaces) {
            val selected = place.tab == current
            val fg by animateColorAsState(
                targetValue = if (selected) colours.accentBase else colours.textTertiary,
                animationSpec = tween(durationMillis = 120),
                label = "navFg",
            )
            Column(
                modifier = Modifier
                    .weight(1f)
                    .defaultMinSize(minHeight = TigerTheme.spacing.minTouch)
                    .clickable(
                        role = Role.Tab,
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = { onSelect(place.tab) },
                    )
                    .padding(vertical = 6.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                TigerIcon(
                    resId = place.iconRes,
                    contentDescription = null,
                    size = 20.dp,
                    tint = fg,
                )
                BasicText(
                    text = stringResource(place.labelRes),
                    style = TigerTheme.type.label.copy(color = fg),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}
