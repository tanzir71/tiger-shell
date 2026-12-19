/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.service

import android.companion.AssociationInfo
import android.companion.CompanionDeviceService
import android.os.Build
import android.util.Log
import androidx.annotation.RequiresApi
import com.tanziro.tigershell.TigerShellApp

@RequiresApi(Build.VERSION_CODES.S)
class DeskCompanionService : CompanionDeviceService() {

    @RequiresApi(Build.VERSION_CODES.TIRAMISU)
    override fun onDeviceAppeared(associationInfo: AssociationInfo) {
        Log.i(TAG, "Companion desk appeared: ${associationInfo.displayName}")
        val app = application as? TigerShellApp
        app?.deskFinder?.refresh()
        DeskLinkService.start(this)
    }

    @Suppress("DEPRECATION")
    override fun onDeviceAppeared(address: String) {
        Log.i(TAG, "Companion desk appeared: $address")
        val app = application as? TigerShellApp
        app?.deskFinder?.refresh()
        DeskLinkService.start(this)
    }

    @RequiresApi(Build.VERSION_CODES.TIRAMISU)
    override fun onDeviceDisappeared(associationInfo: AssociationInfo) {
        Log.i(TAG, "Companion desk disappeared: ${associationInfo.displayName}")
        (application as? TigerShellApp)?.deskFinder?.refresh()
    }

    @Suppress("DEPRECATION")
    override fun onDeviceDisappeared(address: String) {
        Log.i(TAG, "Companion desk disappeared: $address")
        (application as? TigerShellApp)?.deskFinder?.refresh()
    }

    companion object {
        private const val TAG = "TigerLink/Companion"
    }
}
