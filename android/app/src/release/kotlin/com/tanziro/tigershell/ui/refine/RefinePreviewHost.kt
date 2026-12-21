/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.refine

import androidx.compose.runtime.Composable
import com.tanziro.tigershell.desk.TigerTokenSet

/**
 * Release no-op stub: debug preview states do not exist in release builds.
 */
fun previewThemeIsLight(stateId: String?): Boolean = false

@Composable
fun RefinePreviewHost(
    stateId: String,
    tokens: TigerTokenSet,
    onClose: () -> Unit,
) {
    onClose()
}
