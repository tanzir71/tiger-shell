/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.app.Application
import com.tanziro.tigershell.control.DeskControlManager
import com.tanziro.tigershell.data.ThemeRepository
import com.tanziro.tigershell.files.ArrivalsManager
import com.tanziro.tigershell.files.FileTransferManager
import com.tanziro.tigershell.link.DeskFinder
import com.tanziro.tigershell.notices.DeskNoticeManager
import com.tanziro.tigershell.voice.VoiceRecorder

class TigerShellApp : Application() {
    lateinit var themeRepository: ThemeRepository
        private set

    lateinit var deskFinder: DeskFinder
        private set

    lateinit var fileTransferManager: FileTransferManager
        private set

    lateinit var arrivalsManager: ArrivalsManager
        private set

    lateinit var deskNoticeManager: DeskNoticeManager
        private set

    lateinit var deskControlManager: DeskControlManager
        private set

    override fun onCreate() {
        super.onCreate()
        VoiceRecorder.pruneOrphanedClips(this)
        themeRepository = ThemeRepository(this)
        deskFinder = DeskFinder(this)
        fileTransferManager = FileTransferManager(this, deskFinder).apply {
            filesEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).files }
        }
        arrivalsManager = ArrivalsManager(this, deskFinder, fileTransferManager, themeRepository)
        deskNoticeManager = DeskNoticeManager(this, deskFinder).apply {
            noticesEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).notices }
        }
        deskControlManager = DeskControlManager(this, deskFinder).apply {
            clipboardEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).clipboard }
        }
    }
}
