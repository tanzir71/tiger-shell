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
import android.os.SystemClock
import android.provider.OpenableColumns
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.MainActivity
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.FileTransferItem
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.TigerArrivedMessage
import com.tanziro.tigershell.desk.TigerReceiptMessage
import com.tanziro.tigershell.desk.TigerSmallMessages
import com.tanziro.tigershell.desk.TigerWantMessage
import com.tanziro.tigershell.desk.TransferDirection
import com.tanziro.tigershell.desk.TransferStatus
import com.tanziro.tigershell.link.DeskConnection
import com.tanziro.tigershell.link.DeskFinder
import com.tanziro.tigershell.link.FileSendHandle
import com.tanziro.tigershell.link.LargeFileRequiresWifiException
import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.ui.theme.isBanglaLocale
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
import java.io.ByteArrayOutputStream
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap

class FileTransferManager(
    private val context: Context,
    private val deskFinder: DeskFinder,
) {
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private val cancelHandles = ConcurrentHashMap<String, FileSendHandle>()
    private val pendingWifiUris = ConcurrentHashMap<String, Uri>()
    private val connectionListeners = ConcurrentHashMap<String, Pair<DeskConnection, Job>>()
    private val verifiedDeskReceipts = ConcurrentHashMap.newKeySet<String>()

    @Volatile
    private var lastProgressNotifyMs: Long = 0L

    private val _transfers = MutableStateFlow<List<FileTransferItem>>(emptyList())
    val transfers: StateFlow<List<FileTransferItem>> = _transfers.asStateFlow()

    @Volatile
    var onDeskArrivedMessage: ((TigerArrivedMessage) -> Unit)? = null

    @Volatile
    var onDeskWantMessage: ((TigerWantMessage) -> Unit)? = null

    @Volatile
    var onDeskReceiptMessage: ((TigerReceiptMessage) -> Unit)? = null

    @Volatile
    var onPhoneReceivedSaved: ((SavedFileResult) -> Unit)? = null

    @Volatile
    var onDeskFolderMessage: ((deviceId: String, certFingerprint: String, bytes: ByteArray) -> Unit)? = null

    @Volatile
    var onDeskViewMessage: ((deviceId: String, certFingerprint: String, bytes: ByteArray) -> Unit)? = null

    @Volatile
    var filesEnabledProvider: (String) -> Boolean = { true }

    @Volatile
    var trackpadEnabledProvider: (String) -> Boolean = { true }

    init {
        ensureChannels()
        observeConnections()
    }

    private fun observeConnections() {
        scope.launch {
            deskFinder.desks.collectLatest { list ->
                for (desk in list) {
                    if (desk.isPaired && desk.isReachable) {
                        val conn = deskFinder.connectionFor(desk.deviceId) ?: continue
                        attachPacketListener(conn)
                    }
                }
            }
        }
    }

    private fun attachPacketListener(conn: DeskConnection) {
        val existing = connectionListeners[conn.deviceId]
        if (existing != null && existing.first === conn && existing.second.isActive) return
        existing?.second?.cancel()
        val job = scope.launch {
            conn.packets.collect { np ->
                if (np.type == "kdeconnect.share.request") {
                    handleIncomingSharePacket(conn, np)
                }
            }
        }
        connectionListeners[conn.deviceId] = conn to job
    }

    private fun handleIncomingSharePacket(conn: DeskConnection, np: NetworkPacket) {
        val filename = np.getStringOrNull("filename")
        if (filename != null && TigerSmallMessages.isTigerControlFile(filename)) {
            handleTigerControlFile(conn, filename, np)
            return
        }

        if (!filesEnabledProvider(conn.deviceId)) {
            np.payload?.close()
            return
        }

        if (np.hasPayload() && filename != null) {
            scope.launch { receiveIncomingFile(conn, filename, np) }
            return
        }

        val url = np.getStringOrNull("url")
        val text = np.getStringOrNull("text")
        if (!url.isNullOrBlank() || !text.isNullOrBlank()) {
            val content = url ?: text!!
            addOrUpdateTransfer(
                FileTransferItem(
                    id = UUID.randomUUID().toString(),
                    name = content.take(80),
                    sizeBytes = content.toByteArray(Charsets.UTF_8).size.toLong(),
                    direction = TransferDirection.FROM_DESK,
                    status = TransferStatus.DONE,
                    progress = 100,
                    onPhone = true,
                    onDesk = true,
                ),
            )
        }
    }

    private fun handleTigerControlFile(conn: DeskConnection, filename: String, np: NetworkPacket) {
        val payload = np.payload ?: return
        val bytes = try {
            val stream = payload.inputStream ?: return
            val out = ByteArrayOutputStream()
            val buf = ByteArray(4096)
            var total = 0
            while (total <= TigerSmallMessages.MAX_JSON_BYTES) {
                val r = stream.read(buf)
                if (r == -1) break
                total += r
                if (total <= TigerSmallMessages.MAX_JSON_BYTES) {
                    out.write(buf, 0, r)
                }
            }
            if (total > TigerSmallMessages.MAX_JSON_BYTES) return
            out.toByteArray()
        } catch (e: Exception) {
            Log.w(TAG, "Failed reading tiger control file $filename: ${e.message}")
            return
        } finally {
            payload.close()
        }

        val activeConn = deskFinder.activeConnection()
        val isSelectedPaired = activeConn != null &&
            activeConn.deviceId == conn.deviceId &&
            activeConn.certificateFingerprint == conn.certificateFingerprint &&
            conn.state.value.isPaired

        when {
            com.tanziro.tigershell.desk.PhoneExtrasProtocol.isFolderControlFile(filename) -> {
                if (!isSelectedPaired || !filesEnabledProvider(conn.deviceId)) return
                onDeskFolderMessage?.invoke(conn.deviceId, conn.certificateFingerprint, bytes)
            }
            com.tanziro.tigershell.desk.PhoneExtrasProtocol.isViewControlFile(filename) -> {
                if (!isSelectedPaired ||
                    !filesEnabledProvider(conn.deviceId) ||
                    !trackpadEnabledProvider(conn.deviceId)
                ) {
                    return
                }
                onDeskViewMessage?.invoke(conn.deviceId, conn.certificateFingerprint, bytes)
            }
            filename.startsWith(TigerSmallMessages.PREFIX_RECEIPT) -> {
                val receipt = TigerSmallMessages.decodeReceipt(bytes) ?: return
                if (receipt.kept) {
                    markReceiptFromDesk(receipt.sha256, receipt.name)
                    onDeskReceiptMessage?.invoke(receipt)
                }
            }
            filename.startsWith(TigerSmallMessages.PREFIX_ARRIVED) -> {
                val arrived = TigerSmallMessages.decodeArrived(bytes) ?: return
                onDeskArrivedMessage?.invoke(arrived)
            }
            filename.startsWith(TigerSmallMessages.PREFIX_WANT) -> {
                val want = TigerSmallMessages.decodeWant(bytes) ?: return
                onDeskWantMessage?.invoke(want)
            }
        }
    }

    private suspend fun receiveIncomingFile(conn: DeskConnection, rawName: String, np: NetworkPacket) {
        val payload = np.payload ?: return
        val stream = payload.inputStream ?: run {
            payload.close()
            return
        }
        val expectedSize = np.payloadSize
        val id = UUID.randomUUID().toString()
        val displayName = ReceivedFileStorage.sanitizeFilename(rawName)

        addOrUpdateTransfer(
            FileTransferItem(
                id = id,
                name = displayName,
                sizeBytes = expectedSize.coerceAtLeast(0L),
                direction = TransferDirection.FROM_DESK,
                status = TransferStatus.IN_PROGRESS,
                progress = 0,
                onPhone = false,
                onDesk = true,
            ),
        )
        showProgressNotification(id, displayName, 0, isReceiving = true)

        try {
            val saved = ReceivedFileStorage.saveStream(
                context = context,
                rawFilename = displayName,
                expectedSize = expectedSize,
                input = stream,
                onProgress = { pct ->
                    updateTransfer(id) { it.copy(progress = pct) }
                    showProgressNotification(id, displayName, pct, isReceiving = true)
                },
            )
            dismissNotification(PROGRESS_NOTIFICATION_ID)

            updateTransfer(id) {
                it.copy(
                    name = saved.finalName,
                    sizeBytes = saved.sizeBytes,
                    status = TransferStatus.DONE,
                    progress = 100,
                    uriString = saved.uri.toString(),
                    sha256 = saved.sha256,
                    onPhone = true,
                    onDesk = true,
                )
            }

            // Send tiger-receipt after every complete received file
            val receipt = TigerReceiptMessage(
                v = 1,
                name = saved.finalName,
                size = saved.sizeBytes,
                sha256 = saved.sha256,
                kept = true,
            )
            val receiptName = "${TigerSmallMessages.PREFIX_RECEIPT}${System.currentTimeMillis()}.json"
            conn.sendBytes(receiptName, TigerSmallMessages.encodeReceipt(receipt))

            onPhoneReceivedSaved?.invoke(saved)
            showReceivedNotification(id, saved)
        } catch (e: Exception) {
            Log.w(TAG, "Incoming file $displayName ended early: ${e.message}")
            dismissNotification(PROGRESS_NOTIFICATION_ID)
            updateTransfer(id) { it.copy(status = TransferStatus.FAILED) }
            showIncompleteNotification(id, displayName)
        } finally {
            payload.close()
        }
    }

    fun sendUris(uris: List<Uri>, allowOverBluetooth: Boolean = false) {
        if (uris.isEmpty()) return
        scope.launch {
            val conn = deskFinder.activeConnection() ?: return@launch
            if (!filesEnabledProvider(conn.deviceId)) return@launch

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
        removeTransfer(transferId)
        sendUris(listOf(uri), allowOverBluetooth = true)
    }

    fun retryTransfer(transferId: String) {
        val item = _transfers.value.firstOrNull { it.id == transferId } ?: return
        val uriStr = item.uriString ?: return
        removeTransfer(transferId)
        sendUris(listOf(Uri.parse(uriStr)))
    }

    fun sendSharedTextOrUrl(raw: String) {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) return
        val conn = deskFinder.activeConnection() ?: return
        if (!filesEnabledProvider(conn.deviceId)) return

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
        dismissNotification(PROGRESS_NOTIFICATION_ID)
    }

    fun deleteReceivedTransfer(transferId: String, uri: Uri) {
        ReceivedFileStorage.deleteFile(context, uri)
        dismissNotification(receivedNotifIdFor(transferId))
        removeTransfer(transferId)
    }

    fun markReceiptFromDesk(sha256: String, name: String) {
        val normalized = sha256.trim().lowercase()
        if (normalized.isEmpty()) return
        if (verifiedDeskReceipts.size > 512) {
            verifiedDeskReceipts.clear()
        }
        verifiedDeskReceipts.add(normalized)
        _transfers.update { list ->
            list.map { item ->
                if (item.direction == TransferDirection.TO_DESK &&
                    item.status == TransferStatus.DONE &&
                    item.sha256 != null &&
                    item.sha256.equals(normalized, ignoreCase = true)
                ) {
                    item.copy(onDesk = true)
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
        showProgressNotification(id, filename, 0, isReceiving = false)

        val result = conn.sendFile(
            uri = uri,
            filename = filename,
            numberOfFiles = numberOfFiles,
            totalPayloadSize = totalPayloadSize,
            allowOverBluetooth = allowOverBluetooth,
            onProgress = { pct ->
                updateTransfer(id) { it.copy(progress = pct) }
                showProgressNotification(id, filename, pct, isReceiving = false)
            },
            onHandleReady = { handle ->
                cancelHandles[id] = handle
            },
        )
        cancelHandles.remove(id)
        dismissNotification(PROGRESS_NOTIFICATION_ID)

        result.onSuccess { sha256 ->
            val normalized = sha256.lowercase()
            val alreadyVerified = verifiedDeskReceipts.contains(normalized)
            updateTransfer(id) {
                it.copy(
                    status = TransferStatus.DONE,
                    progress = 100,
                    sha256 = normalized,
                    onDesk = it.onDesk || alreadyVerified,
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
        val ignored = runCatching {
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
        ignored.exceptionOrNull()
        val finalName = name ?: uri.lastPathSegment?.substringAfterLast('/') ?: "file"
        return finalName to size
    }

    private fun showProgressNotification(
        transferId: String,
        filename: String,
        progress: Int,
        isReceiving: Boolean,
    ) {
        val now = SystemClock.elapsedRealtime()
        if (progress in 1..99 && now - lastProgressNotifyMs < PROGRESS_THROTTLE_MS) {
            return
        }
        lastProgressNotifyMs = now
        val nm = context.getSystemService<NotificationManager>() ?: return
        val openIntent = PendingIntent.getActivity(
            context,
            0,
            Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
                putExtra(MainActivity.EXTRA_OPEN_TAB, "FILES")
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val title = context.getString(
            if (isReceiving) R.string.files_notif_receiving else R.string.files_notif_sending,
            filename,
        )
        val bn = context.isBanglaLocale()
        val builder = NotificationCompat.Builder(context, CHANNEL_PROGRESS)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(title)
            .setContentText(LocaleDigits.formatPercent(progress, bn))
            .setProgress(100, progress, progress == 0)
            .setOngoing(true)
            .setSilent(true)
            .setContentIntent(openIntent)

        if (!isReceiving) {
            val cancelIntent = PendingIntent.getBroadcast(
                context,
                transferId.hashCode(),
                Intent(context, TransferActionReceiver::class.java).apply {
                    action = TransferActionReceiver.ACTION_CANCEL_TRANSFER
                    putExtra(TransferActionReceiver.EXTRA_TRANSFER_ID, transferId)
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            builder.addAction(0, context.getString(R.string.action_cancel), cancelIntent)
        }
        val ignored = runCatching { nm.notify(PROGRESS_NOTIFICATION_ID, builder.build()) }
        ignored.exceptionOrNull()
    }

    private fun showReceivedNotification(transferId: String, saved: SavedFileResult) {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val baseCode = receivedNotifIdFor(transferId)

        fun actionBroadcast(action: String, offset: Int): PendingIntent =
            PendingIntent.getBroadcast(
                context,
                baseCode + offset,
                Intent(context, TransferActionReceiver::class.java).apply {
                    this.action = action
                    putExtra(TransferActionReceiver.EXTRA_TRANSFER_ID, transferId)
                    putExtra(TransferActionReceiver.EXTRA_URI, saved.uri.toString())
                    putExtra(TransferActionReceiver.EXTRA_MIME, saved.mimeType)
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )

        val openActivityPending = PendingIntent.getActivity(
            context,
            baseCode,
            Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(saved.uri, saved.mimeType.ifBlank { "*/*" })
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val openPending = actionBroadcast(TransferActionReceiver.ACTION_OPEN_FILE, 1)
        val sharePending = actionBroadcast(TransferActionReceiver.ACTION_SHARE_FILE, 2)
        val deletePending = actionBroadcast(TransferActionReceiver.ACTION_DELETE_FILE, 3)

        val bn = context.isBanglaLocale()
        val notification = NotificationCompat.Builder(context, CHANNEL_RECEIVED)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(saved.finalName)
            .setContentText(
                context.getString(
                    R.string.files_notif_received_sub,
                    LocaleDigits.formatByteSize(saved.sizeBytes, bn),
                ),
            )
            .setAutoCancel(true)
            .setContentIntent(openActivityPending)
            .addAction(0, context.getString(R.string.files_action_open), openPending)
            .addAction(0, context.getString(R.string.files_action_share), sharePending)
            .addAction(0, context.getString(R.string.files_action_delete), deletePending)
            .build()

        val ignored = runCatching { nm.notify(baseCode, notification) }
        ignored.exceptionOrNull()
    }

    private fun showIncompleteNotification(transferId: String, filename: String) {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val notification = NotificationCompat.Builder(context, CHANNEL_RECEIVED)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(filename)
            .setContentText(context.getString(R.string.files_notif_incomplete))
            .setAutoCancel(true)
            .build()
        val ignored = runCatching { nm.notify(receivedNotifIdFor(transferId), notification) }
        ignored.exceptionOrNull()
    }

    private fun dismissNotification(id: Int) {
        context.getSystemService<NotificationManager>()?.cancel(id)
    }

    private fun notifIdFor(transferId: String): Int =
        2000 + (transferId.hashCode() and 0x3FFF)

    private fun receivedNotifIdFor(transferId: String): Int =
        20000 + (transferId.hashCode() and 0x3FFF)

    private fun ensureChannels() {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val progressChannel = NotificationChannel(
            CHANNEL_PROGRESS,
            context.getString(R.string.files_channel_name),
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = context.getString(R.string.files_channel_desc)
            setShowBadge(false)
            enableVibration(false)
            setSound(null, null)
        }
        val receivedChannel = NotificationChannel(
            CHANNEL_RECEIVED,
            context.getString(R.string.files_received_channel_name),
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = context.getString(R.string.files_received_channel_desc)
        }
        nm.createNotificationChannel(progressChannel)
        nm.createNotificationChannel(receivedChannel)
    }

    companion object {
        private const val TAG = "TigerFiles/Manager"
        const val CHANNEL_PROGRESS = "tiger_file_transfer"
        const val CHANNEL_RECEIVED = "tiger_file_received"
        private const val PROGRESS_NOTIFICATION_ID = 2001
        private const val PROGRESS_THROTTLE_MS = 250L
    }
}
