/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.graphics.Color as AndroidColor
import android.os.Bundle
import androidx.activity.SystemBarStyle
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.LocalNetworkPermission
import com.tanziro.tigershell.ui.screens.TigerShellRoot
import com.tanziro.tigershell.ui.theme.TigerTheme
import kotlinx.coroutines.launch

class MainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        val app = application as TigerShellApp
        val themeRepo = app.themeRepository
        val deskFinder = app.deskFinder

        setContent {
            val tokens = remember { themeRepo.tokens }
            val themeSelection by themeRepo.themeSelection.collectAsStateWithLifecycle(
                initialValue = ThemeSelection.FOLLOW_DESK,
            )
            val textScale by themeRepo.textScale.collectAsStateWithLifecycle(initialValue = 1f)
            val desks by deskFinder.desks.collectAsStateWithLifecycle()
            val scope = rememberCoroutineScope()

            var hasLocalNet by remember {
                mutableStateOf(LocalNetworkPermission.isGranted(this@MainActivity))
            }
            val localNetLauncher = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.RequestPermission(),
            ) { granted ->
                hasLocalNet = granted || LocalNetworkPermission.isGranted(this@MainActivity)
                if (hasLocalNet) {
                    deskFinder.refresh()
                }
            }

            LaunchedEffect(Unit) {
                deskFinder.start()
            }

            val activeDesk = desks.firstOrNull { it.isPaired && it.isReachable }
            val deskStatus = DeskStatus(
                deskId = activeDesk?.deviceId,
                deskName = activeDesk?.name,
                transport = activeDesk?.transport ?: TransportKind.NONE,
            )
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
                    needsLocalNetworkPermission = LocalNetworkPermission.isRequired() && !hasLocalNet,
                    onRequestLocalNetworkPermission = {
                        if (LocalNetworkPermission.isRequired()) {
                            localNetLauncher.launch(LocalNetworkPermission.permissionName())
                        }
                    },
                    onSelectTheme = { selection ->
                        scope.launch { themeRepo.setThemeSelection(selection) }
                    },
                )
            }
        }
    }
}
