/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.service

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.tanziro.tigershell.link.Trust

class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val action = intent.action ?: return
        if (action != Intent.ACTION_BOOT_COMPLETED && action != Intent.ACTION_MY_PACKAGE_REPLACED) {
            return
        }
        if (!BackgroundHelper.isStartOnBootEnabled(context)) {
            return
        }
        val trust = Trust(context)
        if (trust.pairedDesks.value.isNotEmpty()) {
            DeskLinkService.start(context)
        }
    }
}
