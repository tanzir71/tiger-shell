/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.theme

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalConfiguration

@Composable
fun isBanglaLocale(): Boolean {
    val locales = LocalConfiguration.current.locales
    if (locales.isEmpty) return false
    return locales[0]?.language.equals("bn", ignoreCase = true)
}

fun Context.isBanglaLocale(): Boolean {
    val locales = resources.configuration.locales
    if (locales.isEmpty) return false
    return locales[0]?.language.equals("bn", ignoreCase = true)
}
