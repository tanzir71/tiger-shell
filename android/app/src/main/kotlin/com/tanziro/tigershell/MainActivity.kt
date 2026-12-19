/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.graphics.Color as AndroidColor
import android.os.Bundle
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.ui.screens.TigerShellRoot
import com.tanziro.tigershell.ui.theme.TigerTheme
import kotlinx.coroutines.launch

class MainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        val app = application as TigerShellApp
        val themeRepo = app.themeRepository

        setContent {
            val tokens = remember { themeRepo.tokens }
            val themeSelection by themeRepo.themeSelection.collectAsStateWithLifecycle(
                initialValue = ThemeSelection.FOLLOW_DESK,
            )
            val textScale by themeRepo.textScale.collectAsStateWithLifecycle(initialValue = 1f)
            val scope = rememberCoroutineScope()

            val deskStatus = remember { DeskStatus() }
            val resolvedId = themeSelection.resolve(deskStatus.deskTheme)
            val themeSpec = tokens[resolvedId]

            LaunchedEffect(themeSpec.isLight) {
                val style = if (themeSpec.isLight) {
                    SystemBarStyle.light(AndroidColor.TRANSPARENT, AndroidColor.TRANSPARENT)
                } else {
                    SystemBarStyle.dark(AndroidColor.TRANSPARENT)
                }
                enableEdgeToEdge(statusBarStyle = style, navigationBarStyle = style)
            }

            TigerTheme(spec = themeSpec, textScale = textScale) {
                TigerShellRoot(
                    deskStatus = deskStatus,
                    themeSelection = themeSelection,
                    onSelectTheme = { selection ->
                        scope.launch { themeRepo.setThemeSelection(selection) }
                    },
                )
            }
        }
    }
}
