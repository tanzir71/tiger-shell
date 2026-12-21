/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.voice

import android.content.Context
import android.media.MediaRecorder
import android.os.Build
import android.util.Log
import com.tanziro.tigershell.desk.TigerSmallMessages
import com.tanziro.tigershell.service.DeskLinkService
import java.io.File

data class RecordedVoiceClip(
    val file: File,
    val wireFilename: String,
    val durationMs: Long,
)

/**
 * Records mono 16 kHz Opus in OGG via MediaRecorder (up to 5 minutes) and toggles
 * the foreground service microphone type strictly while held.
 */
class VoiceRecorder(private val context: Context) {
    private var recorder: MediaRecorder? = null
    private var outputFile: File? = null
    private var wireFilename: String? = null
    private var startedAtMs: Long = 0L

    @Synchronized
    fun start(): Boolean {
        stopAndDiscard()
        val now = System.currentTimeMillis()
        val name = "${TigerSmallMessages.PREFIX_VOICE}$now.ogg"
        val file = File(context.cacheDir, name)
        return try {
            DeskLinkService.setMicrophoneActive(context, true)
            @Suppress("DEPRECATION")
            val mr = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                MediaRecorder(context)
            } else {
                MediaRecorder()
            }
            mr.setAudioSource(MediaRecorder.AudioSource.MIC)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                mr.setOutputFormat(MediaRecorder.OutputFormat.OGG)
                mr.setAudioEncoder(MediaRecorder.AudioEncoder.OPUS)
            } else {
                mr.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                mr.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
            }
            mr.setAudioChannels(1)
            mr.setAudioSamplingRate(16_000)
            mr.setAudioEncodingBitRate(24_000)
            mr.setMaxDuration(MAX_DURATION_MS)
            mr.setOutputFile(file.absolutePath)
            mr.prepare()
            mr.start()

            recorder = mr
            outputFile = file
            wireFilename = name
            startedAtMs = now
            true
        } catch (e: Exception) {
            Log.e(TAG, "Failed to start MediaRecorder: ${e.message}", e)
            file.delete()
            DeskLinkService.setMicrophoneActive(context, false)
            false
        }
    }

    @Synchronized
    fun currentAmplitudeNormalized(): Float {
        val mr = recorder ?: return 0f
        val amp = runCatching { mr.maxAmplitude }.getOrDefault(0)
        return (amp / 18_000f).coerceIn(0.08f, 1f)
    }

    @Synchronized
    fun stopAndFinish(): RecordedVoiceClip? {
        val mr = recorder ?: return null
        val file = outputFile
        val name = wireFilename
        val duration = (System.currentTimeMillis() - startedAtMs).coerceAtLeast(0L)
        recorder = null
        outputFile = null
        wireFilename = null

        return try {
            mr.stop()
            mr.release()
            DeskLinkService.setMicrophoneActive(context, false)
            if (file != null && file.exists() && file.length() > 0 && name != null) {
                RecordedVoiceClip(file = file, wireFilename = name, durationMs = duration)
            } else {
                file?.delete()
                null
            }
        } catch (e: Exception) {
            Log.w(TAG, "Recording too short or failed on stop: ${e.message}")
            runCatching { mr.release() }
            DeskLinkService.setMicrophoneActive(context, false)
            file?.delete()
            null
        }
    }

    @Synchronized
    fun stopAndDiscard() {
        val mr = recorder
        val file = outputFile
        recorder = null
        outputFile = null
        wireFilename = null
        if (mr != null) {
            runCatching { mr.stop() }
            runCatching { mr.release() }
            DeskLinkService.setMicrophoneActive(context, false)
        }
        file?.delete()
    }

    companion object {
        private const val TAG = "TigerVoice/Recorder"
        const val MAX_DURATION_MS = 5 * 60 * 1000

        /**
         * Removes any orphaned temporary voice clips from cacheDir left behind by an abrupt process kill.
         */
        fun pruneOrphanedClips(context: Context) {
            runCatching {
                context.cacheDir.listFiles()?.forEach { file ->
                    if (file.isFile && file.name.startsWith(TigerSmallMessages.PREFIX_VOICE)) {
                        file.delete()
                    }
                }
            }
        }
    }
}
