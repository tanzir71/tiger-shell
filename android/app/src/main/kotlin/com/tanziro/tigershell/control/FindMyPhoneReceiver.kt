/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.control

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.tanziro.tigershell.TigerShellApp

class FindMyPhoneReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == ACTION_STOP_RINGING) {
            (context.applicationContext as? TigerShellApp)?.deskControlManager?.stopRinging()
        }
    }

    companion object {
        const val ACTION_STOP_RINGING = "com.tanziro.tigershell.action.STOP_RINGING"
    }
}
