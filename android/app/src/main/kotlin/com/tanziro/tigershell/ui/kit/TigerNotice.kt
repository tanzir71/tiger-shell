/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.kit

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.ui.theme.TigerTheme

enum class TigerNoticeTone {
    Neutral,
    Ok,
    Warn,
    Stop,
}

@Composable
fun TigerNotice(
    title: String,
    modifier: Modifier = Modifier,
    body: String? = null,
    tone: TigerNoticeTone = TigerNoticeTone.Neutral,
    actions: (@Composable RowScope.() -> Unit)? = null,
) {
    val colours = TigerTheme.colours
    val dotColour = when (tone) {
        TigerNoticeTone.Neutral -> colours.accentBase
        TigerNoticeTone.Ok -> colours.stateOk
        TigerNoticeTone.Warn -> colours.stateWarn
        TigerNoticeTone.Stop -> colours.stateStop
    }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .clip(TigerTheme.shapes.card)
            .background(colours.surfaceRaised)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(dotColour),
            )
            BasicText(
                text = title,
                style = TigerTheme.type.section.copy(color = colours.textPrimary),
            )
        }
        if (!body.isNullOrEmpty()) {
            BasicText(
                text = body,
                style = TigerTheme.type.body.copy(color = colours.textSecondary),
            )
        }
        if (actions != null) {
            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                content = actions,
            )
        }
    }
}
