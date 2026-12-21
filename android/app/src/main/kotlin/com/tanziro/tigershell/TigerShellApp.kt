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
import com.tanziro.tigershell.files.SharedFolderManager
import com.tanziro.tigershell.link.DeskFinder
import com.tanziro.tigershell.notices.DeskNoticeManager
import com.tanziro.tigershell.view.DeskViewManager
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

    lateinit var sharedFolderManager: SharedFolderManager
        private set

    lateinit var deskViewManager: DeskViewManager
        private set

    override fun onCreate() {
        super.onCreate()
        VoiceRecorder.pruneOrphanedClips(this)
        themeRepository = ThemeRepository(this)
        deskFinder = DeskFinder(this)
        deskControlManager = DeskControlManager(this, deskFinder).apply {
            clipboardEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).clipboard }
        }
        sharedFolderManager = SharedFolderManager.create(
            context = this,
            deskFinder = deskFinder,
            filesAllowedProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).files },
        )
        deskViewManager = DeskViewManager.create(
            deskFinder = deskFinder,
            isLockedProvider = { deskControlManager.deskLocked.value },
            filesAllowedProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).files },
            trackpadAllowedProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).trackpadAndTyping },
        )
        fileTransferManager = FileTransferManager(this, deskFinder).apply {
            filesEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).files }
            trackpadEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).trackpadAndTyping }
            onDeskFolderMessage = { deviceId, certFp, bytes ->
                sharedFolderManager.onIncomingFolderMessage(deviceId, certFp, bytes)
            }
            onDeskViewMessage = { deviceId, certFp, bytes ->
                deskViewManager.onIncomingViewMessage(deviceId, certFp, bytes)
            }
        }
        arrivalsManager = ArrivalsManager(this, deskFinder, fileTransferManager, themeRepository)
        deskNoticeManager = DeskNoticeManager(this, deskFinder).apply {
            noticesEnabledProvider = { deskId -> themeRepository.currentDeskFeatures(deskId).notices }
        }
    }
}
