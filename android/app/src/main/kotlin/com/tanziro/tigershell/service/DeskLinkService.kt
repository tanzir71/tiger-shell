/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.service

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.MainActivity
import com.tanziro.tigershell.R
import com.tanziro.tigershell.TigerShellApp
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskConnectionState
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.launch

class DeskLinkService : Service() {

    private val scope = CoroutineScope(Dispatchers.Main.immediate + SupervisorJob())
    private var watchJob: Job? = null
    private var idleStopJob: Job? = null

    @Volatile
    private var microphoneActive: Boolean = false

    override fun onCreate() {
        super.onCreate()
        ensureChannel()
        BackgroundHelper.onServiceStarted(this)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                stopSelfCleanly()
                return START_NOT_STICKY
            }
            ACTION_MIC_START -> {
                microphoneActive = true
            }
            ACTION_MIC_STOP -> {
                microphoneActive = false
            }
        }

        val app = application as TigerShellApp
        app.deskFinder.start()

        val active = app.deskFinder.desks.value.firstOrNull { it.isPaired && it.isReachable }
        promoteForeground(buildNotification(active))

        if (watchJob == null) {
            watchJob = scope.launch {
                app.deskFinder.desks.collectLatest { list ->
                    val reachablePaired = list.firstOrNull { it.isPaired && it.isReachable }
                    if (reachablePaired != null) {
                        idleStopJob?.cancel()
                        idleStopJob = null
                        updateNotification(reachablePaired)
                    } else {
                        updateNotification(null)
                        scheduleIdleStop()
                    }
                }
            }
        }

        return START_STICKY
    }

    private fun scheduleIdleStop() {
        if (idleStopJob?.isActive == true) return
        idleStopJob = scope.launch {
            delay(IDLE_STOP_DELAY_MS)
            val app = application as TigerShellApp
            val stillReachable = app.deskFinder.desks.value.any { it.isPaired && it.isReachable }
            if (!stillReachable) {
                Log.i(TAG, "No paired desk in reach for 10 minutes; stopping foreground service")
                stopSelfCleanly()
            }
        }
    }

    private fun stopSelfCleanly() {
        BackgroundHelper.onServiceCleanlyStopped(this)
        idleStopJob?.cancel()
        watchJob?.cancel()
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    private fun promoteForeground(notification: Notification) {
        val hasMicPerm = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.RECORD_AUDIO,
        ) == PackageManager.PERMISSION_GRANTED
        val types = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            if (microphoneActive && hasMicPerm && Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE or
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE
            } else {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE
            }
        } else {
            0
        }
        try {
            ServiceCompat.startForeground(this, NOTIFICATION_ID, notification, types)
        } catch (e: Exception) {
            Log.w(TAG, "Could not start foreground service with type $types: ${e.message}")
            stopSelf()
        }
    }

    private fun updateNotification(active: DeskConnectionState?) {
        val notification = buildNotification(active)
        if (microphoneActive) {
            promoteForeground(notification)
        } else {
            getSystemService<NotificationManager>()?.notify(NOTIFICATION_ID, notification)
        }
    }

    private fun buildNotification(active: DeskConnectionState?): Notification {
        val launchIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            this,
            0,
            launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val title = active?.name ?: getString(R.string.app_name)
        val content = when (active?.transport) {
            TransportKind.WIFI -> getString(R.string.status_connected_wifi)
            TransportKind.BLUETOOTH -> getString(R.string.status_connected_bluetooth)
            TransportKind.BOTH -> getString(R.string.status_connected_both)
            else -> getString(R.string.service_looking_for_desk)
        }

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(title)
            .setContentText(content)
            .setOngoing(true)
            .setSilent(true)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .setContentIntent(pendingIntent)
            .build()
    }

    private fun ensureChannel() {
        val nm = getSystemService<NotificationManager>() ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.service_channel_name),
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = getString(R.string.service_channel_desc)
            setShowBadge(false)
            enableLights(false)
            enableVibration(false)
            setSound(null, null)
        }
        nm.createNotificationChannel(channel)
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    companion object {
        private const val TAG = "TigerLink/Service"
        const val CHANNEL_ID = "tiger_desk_link"
        const val NOTIFICATION_ID = 1001
        private const val IDLE_STOP_DELAY_MS = 10L * 60L * 1000L

        const val ACTION_START = "com.tanziro.tigershell.action.START_LINK"
        const val ACTION_STOP = "com.tanziro.tigershell.action.STOP_LINK"
        const val ACTION_MIC_START = "com.tanziro.tigershell.action.MIC_START"
        const val ACTION_MIC_STOP = "com.tanziro.tigershell.action.MIC_STOP"

        fun start(context: Context) {
            val intent = Intent(context, DeskLinkService::class.java).setAction(ACTION_START)
            runCatching {
                ContextCompat.startForegroundService(context, intent)
            }.onFailure { Log.w(TAG, "Unable to start DeskLinkService: ${it.message}") }
        }

        fun setMicrophoneActive(context: Context, active: Boolean) {
            val action = if (active) ACTION_MIC_START else ACTION_MIC_STOP
            val intent = Intent(context, DeskLinkService::class.java).setAction(action)
            runCatching {
                ContextCompat.startForegroundService(context, intent)
            }.onFailure { Log.w(TAG, "Unable to update microphone service state: ${it.message}") }
        }

        fun stop(context: Context) {
            val intent = Intent(context, DeskLinkService::class.java).setAction(ACTION_STOP)
            runCatching { context.startService(intent) }
        }
    }
}
