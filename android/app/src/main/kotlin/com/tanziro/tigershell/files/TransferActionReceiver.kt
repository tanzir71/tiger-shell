/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.files

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.tanziro.tigershell.TigerShellApp

class TransferActionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val app = context.applicationContext as? TigerShellApp ?: return
        when (intent.action) {
            ACTION_CANCEL_TRANSFER -> {
                val id = intent.getStringExtra(EXTRA_TRANSFER_ID) ?: return
                app.fileTransferManager.cancelTransfer(id)
            }
        }
    }

    companion object {
        const val ACTION_CANCEL_TRANSFER = "com.tanziro.tigershell.action.CANCEL_TRANSFER"
        const val EXTRA_TRANSFER_ID = "transfer_id"
    }
}
