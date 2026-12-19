/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.files

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.net.Uri
import com.tanziro.tigershell.TigerShellApp

class TransferActionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val app = context.applicationContext as? TigerShellApp ?: return
        val transferId = intent.getStringExtra(EXTRA_TRANSFER_ID)
        val uriString = intent.getStringExtra(EXTRA_URI)
        val mime = intent.getStringExtra(EXTRA_MIME)

        when (intent.action) {
            ACTION_CANCEL_TRANSFER -> {
                if (transferId != null) {
                    app.fileTransferManager.cancelTransfer(transferId)
                }
            }
            ACTION_OPEN_FILE -> {
                if (uriString != null) {
                    ReceivedFileStorage.openFile(context, Uri.parse(uriString), mime)
                }
            }
            ACTION_SHARE_FILE -> {
                if (uriString != null) {
                    ReceivedFileStorage.shareFile(context, Uri.parse(uriString), mime)
                }
            }
            ACTION_DELETE_FILE -> {
                if (transferId != null && uriString != null) {
                    app.fileTransferManager.deleteReceivedTransfer(transferId, Uri.parse(uriString))
                }
            }
        }
    }

    companion object {
        const val ACTION_CANCEL_TRANSFER = "com.tanziro.tigershell.action.CANCEL_TRANSFER"
        const val ACTION_OPEN_FILE = "com.tanziro.tigershell.action.OPEN_FILE"
        const val ACTION_SHARE_FILE = "com.tanziro.tigershell.action.SHARE_FILE"
        const val ACTION_DELETE_FILE = "com.tanziro.tigershell.action.DELETE_FILE"
        const val EXTRA_TRANSFER_ID = "transfer_id"
        const val EXTRA_URI = "file_uri"
        const val EXTRA_MIME = "file_mime"
    }
}
