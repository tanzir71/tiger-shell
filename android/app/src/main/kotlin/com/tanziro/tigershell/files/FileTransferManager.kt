/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.files

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.MainActivity
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.FileTransferItem
import com.tanziro.tigershell.desk.TransferDirection
import com.tanziro.tigershell.desk.TransferStatus
import com.tanziro.tigershell.link.DeskFinder
import com.tanziro.tigershell.link.FileSendHandle
import com.tanziro.tigershell.link.LargeFileRequiresWifiException
import com.tanziro.tigershell.link.kde.NetworkPacket
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap

class FileTransferManager(
    private val context: Context,
    private val deskFinder: DeskFinder,
) {
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private val cancelHandles = ConcurrentHashMap<String, FileSendHandle>()
    private val pendingWifiUris = ConcurrentHashMap<String, Uri>()

    private val _transfers = MutableStateFlow<List<FileTransferItem>>(emptyList())
    val transfers: StateFlow<List<FileTransferItem>> = _transfers.asStateFlow()

    init {
        ensureChannel()
    }

    fun sendUris(uris: List<Uri>, allowOverBluetooth: Boolean = false) {
        if (uris.isEmpty()) return
        scope.launch {
            val conn = deskFinder.activeConnection() ?: return@launch
            val metas = uris.map { uri -> uri to queryMeta(uri) }
            val totalSize = metas.sumOf { (_, m) -> m.second.coerceAtLeast(0L) }

            if (metas.size > 1) {
                val updatePacket = NetworkPacket("kdeconnect.share.request.update")
                updatePacket["numberOfFiles"] = metas.size
                updatePacket["totalPayloadSize"] = totalSize
                conn.send(updatePacket)
            }

            for ((uri, meta) in metas) {
                val (name, size) = meta
                sendSingleUri(
                    uri = uri,
                    filename = name,
                    sizeBytes = size,
                    numberOfFiles = metas.size,
                    totalPayloadSize = totalSize,
                    allowOverBluetooth = allowOverBluetooth,
                )
            }
        }
    }

    fun sendWaitingOverBluetooth(transferId: String) {
        val uri = pendingWifiUris.remove(transferId) ?: return
        val existing = _transfers.value.firstOrNull { it.id == transferId } ?: return
        removeTransfer(transferId)
        sendUris(listOf(uri), allowOverBluetooth = true)
    }

    fun sendSharedTextOrUrl(raw: String) {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) return
        val conn = deskFinder.activeConnection() ?: return
        val isUrl = trimmed.lines().size == 1 &&
            (trimmed.startsWith("http://", ignoreCase = true) || trimmed.startsWith("https://", ignoreCase = true))

        val np = NetworkPacket("kdeconnect.share.request")
        if (isUrl) {
            np["url"] = trimmed
        } else {
            np["text"] = trimmed
        }
        val itemId = UUID.randomUUID().toString()
        val label = if (isUrl) trimmed else trimmed.take(60)
        addOrUpdateTransfer(
            FileTransferItem(
                id = itemId,
                name = label,
                sizeBytes = trimmed.toByteArray(Charsets.UTF_8).size.toLong(),
                direction = TransferDirection.TO_DESK,
                status = TransferStatus.IN_PROGRESS,
                progress = 0,
                onPhone = true,
                onDesk = false,
            ),
        )
        conn.send(np) { ok ->
            updateTransfer(itemId) {
                it.copy(
                    status = if (ok) TransferStatus.DONE else TransferStatus.FAILED,
                    progress = if (ok) 100 else it.progress,
                    onDesk = ok,
                )
            }
        }
    }

    fun cancelTransfer(transferId: String) {
        pendingWifiUris.remove(transferId)
        cancelHandles.remove(transferId)?.cancel?.invoke()
        updateTransfer(transferId) { it.copy(status = TransferStatus.CANCELED) }
        dismissProgressNotification(transferId)
    }

    fun markReceiptFromDesk(sha256: String, name: String) {
        _transfers.update { list ->
            list.map { item ->
                if ((item.sha256 != null && item.sha256.equals(sha256, ignoreCase = true)) ||
                    (item.direction == TransferDirection.TO_DESK && item.name == name && !item.onDesk)
                ) {
                    item.copy(onDesk = true, sha256 = sha256)
                } else {
                    item
                }
            }
        }
    }

    fun addOrUpdateTransfer(item: FileTransferItem) {
        _transfers.update { list ->
            val idx = list.indexOfFirst { it.id == item.id }
            if (idx >= 0) {
                list.toMutableList().apply { this[idx] = item }
            } else {
                listOf(item) + list
            }
        }
    }

    fun updateTransfer(id: String, transform: (FileTransferItem) -> FileTransferItem) {
        _transfers.update { list ->
            list.map { if (it.id == id) transform(it) else it }
        }
    }

    fun removeTransfer(id: String) {
        _transfers.update { list -> list.filterNot { it.id == id } }
    }

    private suspend fun sendSingleUri(
        uri: Uri,
        filename: String,
        sizeBytes: Long,
        numberOfFiles: Int,
        totalPayloadSize: Long,
        allowOverBluetooth: Boolean,
    ) {
        val conn = deskFinder.activeConnection() ?: return
        val id = UUID.randomUUID().toString()
        val initial = FileTransferItem(
            id = id,
            name = filename,
            sizeBytes = sizeBytes,
            direction = TransferDirection.TO_DESK,
            status = TransferStatus.IN_PROGRESS,
            progress = 0,
            uriString = uri.toString(),
            onPhone = true,
            onDesk = false,
        )
        addOrUpdateTransfer(initial)
        showProgressNotification(id, filename, 0)

        val result = conn.sendFile(
            uri = uri,
            filename = filename,
            numberOfFiles = numberOfFiles,
            totalPayloadSize = totalPayloadSize,
            allowOverBluetooth = allowOverBluetooth,
            onProgress = { pct ->
                updateTransfer(id) { it.copy(progress = pct) }
                showProgressNotification(id, filename, pct)
            },
            onHandleReady = { handle ->
                cancelHandles[id] = handle
            },
        )
        cancelHandles.remove(id)
        dismissProgressNotification(id)

        result.onSuccess {
            updateTransfer(id) {
                it.copy(
                    status = TransferStatus.DONE,
                    progress = 100,
                    onDesk = true,
                )
            }
        }.onFailure { err ->
            when (err) {
                is LargeFileRequiresWifiException -> {
                    pendingWifiUris[id] = uri
                    updateTransfer(id) { it.copy(status = TransferStatus.WAITING_WIFI) }
                }
                else -> {
                    val wasCanceled = _transfers.value.firstOrNull { it.id == id }?.status == TransferStatus.CANCELED
                    if (!wasCanceled) {
                        Log.w(TAG, "File send failed for $filename: ${err.message}")
                        updateTransfer(id) { it.copy(status = TransferStatus.FAILED) }
                    }
                }
            }
        }
    }

    private fun queryMeta(uri: Uri): Pair<String, Long> {
        var name: String? = null
        var size = -1L
        runCatching {
            context.contentResolver.query(
                uri,
                arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE),
                null,
                null,
                null,
            )?.use { cursor ->
                if (cursor.moveToFirst()) {
                    val nIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    val sIdx = cursor.getColumnIndex(OpenableColumns.SIZE)
                    if (nIdx >= 0 && !cursor.isNull(nIdx)) name = cursor.getString(nIdx)
                    if (sIdx >= 0 && !cursor.isNull(sIdx)) size = cursor.getLong(sIdx)
                }
            }
        }
        val finalName = name ?: uri.lastPathSegment?.substringAfterLast('/') ?: "file"
        return finalName to size
    }

    private fun showProgressNotification(transferId: String, filename: String, progress: Int) {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val openIntent = PendingIntent.getActivity(
            context,
            0,
            Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val cancelIntent = PendingIntent.getBroadcast(
            context,
            transferId.hashCode(),
            Intent(context, TransferActionReceiver::class.java).apply {
                action = TransferActionReceiver.ACTION_CANCEL_TRANSFER
                putExtra(TransferActionReceiver.EXTRA_TRANSFER_ID, transferId)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(context.getString(R.string.files_notif_sending, filename))
            .setContentText("$progress%")
            .setProgress(100, progress, progress == 0)
            .setOngoing(true)
            .setSilent(true)
            .setContentIntent(openIntent)
            .addAction(0, context.getString(R.string.action_cancel), cancelIntent)
            .build()
        runCatching { nm.notify(notifIdFor(transferId), notification) }
    }

    private fun dismissProgressNotification(transferId: String) {
        context.getSystemService<NotificationManager>()?.cancel(notifIdFor(transferId))
    }

    private fun notifIdFor(transferId: String): Int =
        2000 + (transferId.hashCode() and 0x7FFF)

    private fun ensureChannel() {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.files_channel_name),
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = context.getString(R.string.files_channel_desc)
            setShowBadge(false)
            enableVibration(false)
            setSound(null, null)
        }
        nm.createNotificationChannel(channel)
    }

    companion object {
        private const val TAG = "TigerFiles/Manager"
        const val CHANNEL_ID = "tiger_file_transfer"
    }
}
