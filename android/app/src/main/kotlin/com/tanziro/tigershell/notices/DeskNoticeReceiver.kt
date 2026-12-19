/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.notices

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.tanziro.tigershell.TigerShellApp

class DeskNoticeReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val app = context.applicationContext as? TigerShellApp ?: return
        val noticeId = intent.getStringExtra(EXTRA_NOTICE_ID) ?: return
        when (intent.action) {
            ACTION_REPLY -> {
                val actionName = intent.getStringExtra(EXTRA_ACTION_NAME) ?: return
                app.deskNoticeManager.triggerAction(noticeId, actionName)
            }
            ACTION_DISMISS -> {
                app.deskNoticeManager.dismissNotice(noticeId)
            }
        }
    }

    companion object {
        const val ACTION_REPLY = "com.tanziro.tigershell.action.DESK_NOTICE_REPLY"
        const val ACTION_DISMISS = "com.tanziro.tigershell.action.DESK_NOTICE_DISMISS"
        const val EXTRA_NOTICE_ID = "notice_id"
        const val EXTRA_ACTION_NAME = "action_name"
    }
}
