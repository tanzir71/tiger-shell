/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

enum class TransferDirection {
    TO_DESK,
    FROM_DESK,
}

enum class TransferStatus {
    IN_PROGRESS,
    WAITING_WIFI,
    DONE,
    CANCELED,
    FAILED,
}

data class FileTransferItem(
    val id: String,
    val name: String,
    val sizeBytes: Long,
    val direction: TransferDirection,
    val status: TransferStatus,
    val progress: Int = 0,
    val timestampMs: Long = System.currentTimeMillis(),
    val uriString: String? = null,
    val sha256: String? = null,
    val onPhone: Boolean = false,
    val onDesk: Boolean = false,
    val transferredBytes: Long = 0L,
    val failureReason: String? = null,
    val linkDroppedResuming: Boolean = false,
    val awaitingBluetoothConfirm: Boolean = false,
)

@Serializable
data class TigerReceiptMessage(
    val v: Int = 1,
    val name: String,
    val size: Long,
    val sha256: String,
    val kept: Boolean = true,
)

@Serializable
data class TigerArrivedMessage(
    val v: Int = 1,
    val name: String,
    val size: Long = 0L,
    val kind: String = "file",
    val sha256: String,
)

@Serializable
data class TigerWantMessage(
    val v: Int = 1,
    val sha256: String,
)

object TigerSmallMessages {
    const val PREFIX_TIGER = "tiger-"
    const val PREFIX_VOICE = "tiger-voice-"
    const val PREFIX_RECEIPT = "tiger-receipt-"
    const val PREFIX_ARRIVED = "tiger-arrived-"
    const val PREFIX_WANT = "tiger-want-"
    const val PREFIX_FOLDER = "tiger-folder-"
    const val PREFIX_VIEW = "tiger-view-"
    const val MAX_JSON_BYTES = 64 * 1024

    private val json = Json {
        ignoreUnknownKeys = true
        encodeDefaults = true
    }

    fun isTigerControlFile(filename: String): Boolean = filename.startsWith(PREFIX_TIGER)

    fun encodeReceipt(msg: TigerReceiptMessage): ByteArray =
        json.encodeToString(msg).toByteArray(Charsets.UTF_8)

    fun decodeReceipt(bytes: ByteArray): TigerReceiptMessage? {
        if (bytes.size > MAX_JSON_BYTES) return null
        val msg = runCatching {
            json.decodeFromString<TigerReceiptMessage>(bytes.toString(Charsets.UTF_8))
        }.getOrNull() ?: return null
        return if (msg.v == 1) msg else null
    }

    fun encodeArrived(msg: TigerArrivedMessage): ByteArray =
        json.encodeToString(msg).toByteArray(Charsets.UTF_8)

    fun decodeArrived(bytes: ByteArray): TigerArrivedMessage? {
        if (bytes.size > MAX_JSON_BYTES) return null
        val msg = runCatching {
            json.decodeFromString<TigerArrivedMessage>(bytes.toString(Charsets.UTF_8))
        }.getOrNull() ?: return null
        return if (msg.v == 1) msg else null
    }

    fun encodeWant(msg: TigerWantMessage): ByteArray =
        json.encodeToString(msg).toByteArray(Charsets.UTF_8)

    fun decodeWant(bytes: ByteArray): TigerWantMessage? {
        if (bytes.size > MAX_JSON_BYTES) return null
        val msg = runCatching {
            json.decodeFromString<TigerWantMessage>(bytes.toString(Charsets.UTF_8))
        }.getOrNull() ?: return null
        return if (msg.v == 1) msg else null
    }

    fun estimatedBluetoothSeconds(sizeBytes: Long): Int {
        if (sizeBytes <= 0L) return 1
        // Typical RFCOMM Bluetooth throughput ~160 KB/s (3.1 MB ≈ 20s)
        val bytesPerSec = 160.0 * 1024.0
        return kotlin.math.round(sizeBytes / bytesPerSec).toInt().coerceAtLeast(1)
    }

    fun formatSize(bytes: Long): String {
        if (bytes <= 0L) return "0 B"
        val kb = 1024.0
        val mb = kb * 1024.0
        val gb = mb * 1024.0
        return when {
            bytes >= gb -> String.format("%.1f GB", bytes / gb)
            bytes >= mb -> String.format("%.1f MB", bytes / mb)
            bytes >= kb -> String.format("%.0f KB", bytes / kb)
            else -> "$bytes B"
        }
    }
}
