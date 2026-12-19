/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.app.Application
import com.tanziro.tigershell.data.ThemeRepository

class TigerShellApp : Application() {
    lateinit var themeRepository: ThemeRepository
        private set

    override fun onCreate() {
        super.onCreate()
        themeRepository = ThemeRepository(this)
    }
}
