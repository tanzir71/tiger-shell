/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.app.Application
import com.tanziro.tigershell.data.ThemeRepository
import com.tanziro.tigershell.link.DeskFinder

class TigerShellApp : Application() {
    lateinit var themeRepository: ThemeRepository
        private set

    lateinit var deskFinder: DeskFinder
        private set

    override fun onCreate() {
        super.onCreate()
        themeRepository = ThemeRepository(this)
        deskFinder = DeskFinder(this)
    }
}
