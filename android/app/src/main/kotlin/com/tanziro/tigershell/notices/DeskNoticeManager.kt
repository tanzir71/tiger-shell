/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.notices

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import androidx.core.app.NotificationCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.MainActivity
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskNotice
import com.tanziro.tigershell.link.DeskConnection
import com.tanziro.tigershell.link.DeskFinder
import com.tanziro.tigershell.link.kde.NetworkPacket
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.util.concurrent.ConcurrentHashMap

class DeskNoticeManager(
    private val context: Context,
    private val deskFinder: DeskFinder,
) {
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private val listeners = ConcurrentHashMap<String, Pair<DeskConnection, Job>>()

    private val _notices = MutableStateFlow<List<DeskNotice>>(emptyList())
    val notices: StateFlow<List<DeskNotice>> = _notices.asStateFlow()

    @Volatile
    var noticesEnabledProvider: (String) -> Boolean = { true }

    init {
        ensureChannel()
        observeConnections()
    }

    private fun observeConnections() {
        scope.launch {
            deskFinder.desks.collectLatest { list ->
                for (desk in list) {
                    if (desk.isPaired && desk.isReachable) {
                        val conn = deskFinder.connectionFor(desk.deviceId) ?: continue
                        attachListener(conn)
                    }
                }
            }
        }
    }

    private fun attachListener(conn: DeskConnection) {
        val existing = listeners[conn.deviceId]
        if (existing != null && existing.first === conn && existing.second.isActive) return
        existing?.second?.cancel()
        val job = scope.launch {
            conn.packets.collect { np ->
                if (np.type == PACKET_NOTIFICATION) {
                    handleNotificationPacket(conn.deviceId, np)
                }
            }
        }
        listeners[conn.deviceId] = conn to job
    }

    private fun handleNotificationPacket(deskId: String, np: NetworkPacket) {
        val id = np.getStringOrNull("id") ?: return
        val isCancel = np.getBoolean("isCancel", false)
        if (isCancel) {
            removeLocally(id)
            return
        }
        if (!noticesEnabledProvider(deskId)) {
            return
        }

        val notice = DeskNotice(
            id = id,
            deskId = deskId,
            appName = np.getString("appName", ""),
            title = np.getString("title", ""),
            text = np.getString("text", ""),
            actions = np.getStringList("actions", emptyList()),
            silent = np.getBoolean("silent", false),
        )
        _notices.update { list ->
            listOf(notice) + list.filterNot { it.id == id }
        }
        postAndroidNotification(notice)
    }

    fun triggerAction(noticeId: String, actionName: String) {
        val notice = _notices.value.firstOrNull { it.id == noticeId }
        val conn = notice?.let { deskFinder.connectionFor(it.deskId) } ?: deskFinder.activeConnection()
        if (conn != null) {
            val np = NetworkPacket(PACKET_NOTIFICATION_ACTION)
            np["key"] = noticeId
            np["action"] = actionName
            conn.send(np)
        }
        removeLocally(noticeId)
    }

    fun dismissNotice(noticeId: String) {
        val notice = _notices.value.firstOrNull { it.id == noticeId }
        val conn = notice?.let { deskFinder.connectionFor(it.deskId) } ?: deskFinder.activeConnection()
        if (conn != null) {
            val np = NetworkPacket(PACKET_NOTIFICATION_REQUEST)
            np["cancel"] = noticeId
            conn.send(np)
        }
        removeLocally(noticeId)
    }

    private fun removeLocally(noticeId: String) {
        _notices.update { list -> list.filterNot { it.id == noticeId } }
        context.getSystemService<NotificationManager>()?.cancel(notifIdFor(noticeId))
    }

    private fun postAndroidNotification(notice: DeskNotice) {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val notifId = notifIdFor(notice.id)

        val openPending = PendingIntent.getActivity(
            context,
            notifId,
            Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val deletePending = PendingIntent.getBroadcast(
            context,
            notifId + 99,
            Intent(context, DeskNoticeReceiver::class.java).apply {
                action = DeskNoticeReceiver.ACTION_DISMISS
                putExtra(DeskNoticeReceiver.EXTRA_NOTICE_ID, notice.id)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val displayTitle = notice.title.ifBlank { notice.appName.ifBlank { context.getString(R.string.app_name) } }
        val builder = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(displayTitle)
            .setContentText(notice.text)
            .setStyle(NotificationCompat.BigTextStyle().bigText(notice.text))
            .setSubText(notice.appName.takeIf { it.isNotBlank() && it != displayTitle })
            .setSilent(notice.silent)
            .setAutoCancel(false)
            .setContentIntent(openPending)
            .setDeleteIntent(deletePending)

        notice.actions.take(3).forEachIndexed { idx, actionName ->
            val actionPending = PendingIntent.getBroadcast(
                context,
                notifId + 1 + idx,
                Intent(context, DeskNoticeReceiver::class.java).apply {
                    action = DeskNoticeReceiver.ACTION_REPLY
                    putExtra(DeskNoticeReceiver.EXTRA_NOTICE_ID, notice.id)
                    putExtra(DeskNoticeReceiver.EXTRA_ACTION_NAME, actionName)
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            builder.addAction(0, actionName, actionPending)
        }

        val res = runCatching { nm.notify(notifId, builder.build()) }
        if (res.isFailure) return
    }

    private fun notifIdFor(noticeId: String): Int =
        40000 + (noticeId.hashCode() and 0x3FFF)

    private fun ensureChannel() {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.notices_channel_name),
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = context.getString(R.string.notices_channel_desc)
        }
        nm.createNotificationChannel(channel)
    }

    companion object {
        const val CHANNEL_ID = "tiger_desk_notices"
        const val PACKET_NOTIFICATION = "kdeconnect.notification"
        const val PACKET_NOTIFICATION_ACTION = "kdeconnect.notification.action"
        const val PACKET_NOTIFICATION_REQUEST = "kdeconnect.notification.request"
    }
}
