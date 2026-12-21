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
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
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
    NavPlace(DeskTab.DESK, R.string.nav_home, R.drawable.ic_squares_four),
    NavPlace(DeskTab.TRACKPAD, R.string.nav_trackpad, R.drawable.ic_corners_out),
    NavPlace(DeskTab.TYPE, R.string.nav_type, R.drawable.ic_keyboard),
    NavPlace(DeskTab.FILES, R.string.nav_files, R.drawable.ic_arrows_clockwise),
)

@Composable
fun TigerBottomBar(
    current: DeskTab,
    onSelect: (DeskTab) -> Unit,
    modifier: Modifier = Modifier,
) {
    val colours = TigerTheme.colours
    val density = LocalDensity.current
    val navBottom = with(density) { WindowInsets.navigationBars.getBottom(density).toDp() }
    val barHeight = maxOf(80.dp, 56.dp + navBottom)
    val contentBottomPad = (barHeight - 55.dp).coerceAtLeast(10.dp)

    Row(
        modifier = modifier
            .fillMaxWidth()
            .background(colours.surfaceSidebar)
            .height(barHeight)
            .padding(start = 10.dp, end = 10.dp, top = 14.dp, bottom = contentBottomPad),
        horizontalArrangement = Arrangement.SpaceEvenly,
        verticalAlignment = Alignment.Top,
    ) {
        for (place in NavPlaces) {
            val selected = place.tab == current
            val fg by animateColorAsState(
                targetValue = if (selected) colours.accentBase else colours.textSecondary,
                animationSpec = tween(durationMillis = 120),
                label = "navFg",
            )
            Column(
                modifier = Modifier
                    .weight(1f)
                    .defaultMinSize(minHeight = 40.dp)
                    .clickable(
                        role = Role.Tab,
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = { onSelect(place.tab) },
                    ),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(5.dp),
            ) {
                TigerIcon(
                    resId = place.iconRes,
                    contentDescription = null,
                    size = 20.dp,
                    tint = fg,
                )
                BasicText(
                    text = stringResource(place.labelRes),
                    style = TigerTheme.type.caption.copy(color = fg),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}
