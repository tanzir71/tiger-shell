/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.control

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.MediaPlayer
import android.media.RingtoneManager
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.MainActivity
import com.tanziro.tigershell.R
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * Rings the phone at full alarm volume (even when silent) until touched.
 */
class FindMyPhoneRinger(private val context: Context) {
    private val _isRinging = MutableStateFlow(false)
    val isRinging: StateFlow<Boolean> = _isRinging.asStateFlow()

    private var player: MediaPlayer? = null
    private var previousAlarmVolume: Int? = null

    init {
        ensureChannel()
    }

    @Synchronized
    fun startRinging() {
        if (_isRinging.value) return
        _isRinging.value = true

        val audioManager = context.getSystemService<AudioManager>()
        if (audioManager != null) {
            previousAlarmVolume = audioManager.getStreamVolume(AudioManager.STREAM_ALARM)
            val maxVol = audioManager.getStreamMaxVolume(AudioManager.STREAM_ALARM)
            val ignored = runCatching {
                audioManager.setStreamVolume(AudioManager.STREAM_ALARM, maxVol, 0)
            }
            if (ignored.isFailure) Log.w(TAG, "Could not raise alarm volume")
        }

        val uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)
            ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
            ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)

        if (uri != null) {
            val mp = MediaPlayer()
            val prepared = runCatching {
                mp.setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build(),
                )
                mp.setDataSource(context, uri)
                mp.isLooping = true
                mp.prepare()
                mp.start()
            }
            if (prepared.isSuccess) {
                player = mp
            } else {
                mp.release()
            }
        }

        startVibration()
        postRingingNotification()
    }

    @Synchronized
    fun stopRinging() {
        if (!_isRinging.value) return
        _isRinging.value = false

        val mp = player
        player = null
        if (mp != null) {
            val r = runCatching {
                if (mp.isPlaying) mp.stop()
                mp.release()
            }
            if (r.isFailure) Log.d(TAG, "MediaPlayer release error")
        }

        stopVibration()

        val prev = previousAlarmVolume
        previousAlarmVolume = null
        if (prev != null) {
            val r = runCatching {
                context.getSystemService<AudioManager>()?.setStreamVolume(AudioManager.STREAM_ALARM, prev, 0)
            }
            if (r.isFailure) Log.d(TAG, "Restore alarm volume error")
        }

        context.getSystemService<NotificationManager>()?.cancel(NOTIFICATION_ID)
    }

    @Suppress("DEPRECATION")
    private fun startVibration() {
        val pattern = longArrayOf(0, 600, 400)
        val vib = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            context.getSystemService<VibratorManager>()?.defaultVibrator
        } else {
            context.getSystemService<Vibrator>()
        } ?: return
        val r = runCatching {
            vib.vibrate(VibrationEffect.createWaveform(pattern, 0))
        }
        if (r.isFailure) Log.d(TAG, "Vibration error")
    }

    @Suppress("DEPRECATION")
    private fun stopVibration() {
        val vib = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            context.getSystemService<VibratorManager>()?.defaultVibrator
        } else {
            context.getSystemService<Vibrator>()
        } ?: return
        val r = runCatching { vib.cancel() }
        if (r.isFailure) Log.d(TAG, "Stop vibration error")
    }

    private fun postRingingNotification() {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val stopPending = PendingIntent.getBroadcast(
            context,
            NOTIFICATION_ID,
            Intent(context, FindMyPhoneReceiver::class.java).setAction(FindMyPhoneReceiver.ACTION_STOP_RINGING),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val openPending = PendingIntent.getActivity(
            context,
            NOTIFICATION_ID + 1,
            Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
                putExtra(MainActivity.EXTRA_STOP_RINGING, true)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(context.getString(R.string.ring_phone_title))
            .setContentText(context.getString(R.string.ring_phone_body))
            .setPriority(NotificationCompat.PRIORITY_MAX)
            .setCategory(NotificationCompat.CATEGORY_ALARM)
            .setOngoing(true)
            .setContentIntent(openPending)
            .setFullScreenIntent(openPending, true)
            .addAction(0, context.getString(R.string.ring_phone_stop), stopPending)
            .build()
        val r = runCatching { nm.notify(NOTIFICATION_ID, notification) }
        if (r.isFailure) Log.w(TAG, "Could not show ring notification")
    }

    private fun ensureChannel() {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.ring_channel_name),
            NotificationManager.IMPORTANCE_HIGH,
        ).apply {
            description = context.getString(R.string.ring_channel_desc)
            setBypassDnd(true)
        }
        nm.createNotificationChannel(channel)
    }

    companion object {
        private const val TAG = "TigerControl/Ring"
        const val CHANNEL_ID = "tiger_ring_phone"
        const val NOTIFICATION_ID = 5001
    }
}
