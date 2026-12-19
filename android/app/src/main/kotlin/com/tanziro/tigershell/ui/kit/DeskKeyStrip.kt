/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.kit

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.SpecialKeys
import com.tanziro.tigershell.ui.theme.TigerTheme

interface DeskKeySink {
    fun sendKey(
        key: String? = null,
        specialKey: Int? = null,
        ctrl: Boolean = false,
        alt: Boolean = false,
        shift: Boolean = false,
        superKey: Boolean = false,
    )
}

@Composable
fun DeskKeyStrip(
    enabled: Boolean,
    terminalMode: Boolean,
    sink: DeskKeySink,
    modifier: Modifier = Modifier,
) {
    val colours = TigerTheme.colours

    var ctrlOn by remember { mutableStateOf(false) }
    var altOn by remember { mutableStateOf(false) }
    var shiftOn by remember { mutableStateOf(false) }
    var superOn by remember { mutableStateOf(false) }

    fun fireKey(key: String? = null, specialKey: Int? = null) {
        sink.sendKey(
            key = key,
            specialKey = specialKey,
            ctrl = ctrlOn,
            alt = altOn,
            shift = shiftOn,
            superKey = superOn,
        )
        ctrlOn = false
        altOn = false
        shiftOn = false
        superOn = false
    }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(colours.surfaceSidebar)
            .padding(vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        // Row 1: Esc, Tab, sticky modifiers, arrows, Home/End/PgUp/PgDn/Delete, F1..F12
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            TigerKey(
                label = stringResource(R.string.key_esc),
                onClick = { fireKey(specialKey = SpecialKeys.ESCAPE) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_tab),
                onClick = { fireKey(specialKey = SpecialKeys.TAB) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_ctrl),
                active = ctrlOn,
                onClick = { ctrlOn = !ctrlOn },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_alt),
                active = altOn,
                onClick = { altOn = !altOn },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_shift),
                active = shiftOn,
                onClick = { shiftOn = !shiftOn },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_super),
                active = superOn,
                onClick = { superOn = !superOn },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_left),
                onClick = { fireKey(specialKey = SpecialKeys.LEFT) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_up),
                onClick = { fireKey(specialKey = SpecialKeys.UP) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_down),
                onClick = { fireKey(specialKey = SpecialKeys.DOWN) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_right),
                onClick = { fireKey(specialKey = SpecialKeys.RIGHT) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_home),
                onClick = { fireKey(specialKey = SpecialKeys.HOME) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_end),
                onClick = { fireKey(specialKey = SpecialKeys.END) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_page_up),
                onClick = { fireKey(specialKey = SpecialKeys.PAGE_UP) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_page_down),
                onClick = { fireKey(specialKey = SpecialKeys.PAGE_DOWN) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.key_delete),
                onClick = { fireKey(specialKey = SpecialKeys.DELETE) },
                enabled = enabled,
            )

            val fKeys = listOf(
                R.string.key_f1 to SpecialKeys.F1,
                R.string.key_f2 to SpecialKeys.F2,
                R.string.key_f3 to SpecialKeys.F3,
                R.string.key_f4 to SpecialKeys.F4,
                R.string.key_f5 to SpecialKeys.F5,
                R.string.key_f6 to SpecialKeys.F6,
                R.string.key_f7 to SpecialKeys.F7,
                R.string.key_f8 to SpecialKeys.F8,
                R.string.key_f9 to SpecialKeys.F9,
                R.string.key_f10 to SpecialKeys.F10,
                R.string.key_f11 to SpecialKeys.F11,
                R.string.key_f12 to SpecialKeys.F12,
            )
            for ((labelRes, code) in fKeys) {
                TigerKey(
                    label = stringResource(labelRes),
                    onClick = { fireKey(specialKey = code) },
                    enabled = enabled,
                )
            }
        }

        // Row 2: one-tap desk shortcuts
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            TigerKey(
                label = stringResource(R.string.shortcut_copy),
                onClick = { sink.sendKey(key = "c", ctrl = true, shift = terminalMode) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.shortcut_paste),
                onClick = { sink.sendKey(key = "v", ctrl = true, shift = terminalMode) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.shortcut_undo),
                onClick = { sink.sendKey(key = "z", ctrl = true) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.shortcut_close_window),
                onClick = { sink.sendKey(specialKey = SpecialKeys.F4, alt = true) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.shortcut_switch_window),
                onClick = { sink.sendKey(specialKey = SpecialKeys.TAB, alt = true) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.shortcut_launcher),
                onClick = { sink.sendKey(key = " ", superKey = true) },
                enabled = enabled,
            )
            TigerKey(
                label = stringResource(R.string.shortcut_arrange),
                onClick = { sink.sendKey(specialKey = SpecialKeys.ENTER, superKey = true) },
                enabled = enabled,
            )
        }
    }
}
