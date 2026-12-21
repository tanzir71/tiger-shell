/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.files

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.ContentUris
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.database.ContentObserver
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.R
import com.tanziro.tigershell.data.ThemeRepository
import com.tanziro.tigershell.desk.ArrivalEntry
import com.tanziro.tigershell.desk.ArrivalKind
import com.tanziro.tigershell.desk.ArrivalOrigin
import com.tanziro.tigershell.desk.TigerArrivedMessage
import com.tanziro.tigershell.desk.TigerReceiptMessage
import com.tanziro.tigershell.desk.TigerSmallMessages
import com.tanziro.tigershell.desk.TigerWantMessage
import com.tanziro.tigershell.link.DeskFinder
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap

class ArrivalsManager(
    private val context: Context,
    private val deskFinder: DeskFinder,
    private val fileTransferManager: FileTransferManager,
    private val themeRepository: ThemeRepository,
) {
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private val seenMediaIds = ConcurrentHashMap.newKeySet<String>()

    private val _arrivals = MutableStateFlow<List<ArrivalEntry>>(emptyList())
    val arrivals: StateFlow<List<ArrivalEntry>> = _arrivals.asStateFlow()

    @Volatile
    private var autoKeepKinds: Set<ArrivalKind> = emptySet()

    @Volatile
    private var observing = false

    private val mediaObserver = object : ContentObserver(Handler(Looper.getMainLooper())) {
        override fun onChange(selfChange: Boolean, uri: Uri?) {
            scope.launch {
                scanRecentDownloads()
                if (hasPhotoPermission()) {
                    scanRecentImages()
                }
            }
        }
    }

    init {
        ensureChannel()
        fileTransferManager.onDeskArrivedMessage = { msg -> handleDeskArrived(msg) }
        fileTransferManager.onDeskReceiptMessage = { receipt -> handleDeskReceipt(receipt) }
        fileTransferManager.onDeskWantMessage = { want -> handleDeskWant(want) }
        fileTransferManager.onPhoneReceivedSaved = { saved -> handlePhoneSaved(saved) }

        scope.launch {
            themeRepository.autoKeepKinds.collectLatest { kinds ->
                autoKeepKinds = kinds
            }
        }
    }

    fun hasPhotoPermission(): Boolean {
        return when {
            Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE -> {
                ContextCompat.checkSelfPermission(
                    context,
                    Manifest.permission.READ_MEDIA_IMAGES,
                ) == PackageManager.PERMISSION_GRANTED ||
                    ContextCompat.checkSelfPermission(
                        context,
                        Manifest.permission.READ_MEDIA_VISUAL_USER_SELECTED,
                    ) == PackageManager.PERMISSION_GRANTED
            }
            Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU -> {
                ContextCompat.checkSelfPermission(
                    context,
                    Manifest.permission.READ_MEDIA_IMAGES,
                ) == PackageManager.PERMISSION_GRANTED
            }
            else -> {
                ContextCompat.checkSelfPermission(
                    context,
                    Manifest.permission.READ_EXTERNAL_STORAGE,
                ) == PackageManager.PERMISSION_GRANTED
            }
        }
    }

    @Synchronized
    fun startObserving() {
        if (observing) return
        observing = true
        val resolver = context.contentResolver
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            runCatching {
                resolver.registerContentObserver(
                    MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                    true,
                    mediaObserver,
                )
            }
        }
        runCatching {
            resolver.registerContentObserver(
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI,
                true,
                mediaObserver,
            )
        }
    }

    fun keepOnDesk(arrivalId: String) {
        val entry = _arrivals.value.firstOrNull { it.id == arrivalId } ?: return
        val uriString = entry.uriString ?: return
        dismissNotification(notifIdFor(arrivalId))
        fileTransferManager.sendUris(listOf(Uri.parse(uriString)))
    }

    fun enableAutoKeepForKind(kind: ArrivalKind, alsoSendArrivalId: String? = null) {
        scope.launch {
            val updated = autoKeepKinds + kind
            themeRepository.setAutoKeepKinds(updated)
            if (alsoSendArrivalId != null) {
                keepOnDesk(alsoSendArrivalId)
            }
        }
    }

    fun toggleAutoKeepKind(kind: ArrivalKind) {
        scope.launch {
            val updated = if (kind in autoKeepKinds) autoKeepKinds - kind else autoKeepKinds + kind
            themeRepository.setAutoKeepKinds(updated)
        }
    }

    fun fetchFromDesk(arrivalId: String) {
        val entry = _arrivals.value.firstOrNull { it.id == arrivalId } ?: return
        if (entry.sha256.isBlank()) return
        scope.launch {
            val conn = deskFinder.activeConnection() ?: return@launch
            _arrivals.update { list ->
                list.map { if (it.id == arrivalId) it.copy(fetching = true) else it }
            }
            val want = TigerWantMessage(v = 1, sha256 = entry.sha256)
            val filename = "${TigerSmallMessages.PREFIX_WANT}${System.currentTimeMillis()}.json"
            val result = conn.sendBytes(filename, TigerSmallMessages.encodeWant(want))
            if (result.isFailure) {
                _arrivals.update { list ->
                    list.map { if (it.id == arrivalId) it.copy(fetching = false) else it }
                }
            }
        }
    }

    private fun handleDeskArrived(msg: TigerArrivedMessage) {
        val kind = ArrivalKind.fromFilenameOrKind(msg.name, msg.kind)
        val entry = ArrivalEntry(
            id = "desk-${msg.sha256.ifBlank { UUID.randomUUID().toString() }}",
            name = msg.name,
            sizeBytes = msg.size,
            kind = kind,
            sha256 = msg.sha256,
            origin = ArrivalOrigin.DESK,
            onPhone = false,
            onDesk = true,
        )
        upsertArrival(entry)
    }

    private fun handleDeskReceipt(receipt: TigerReceiptMessage) {
        if (!receipt.kept || receipt.sha256.isBlank()) return
        _arrivals.update { list ->
            list.map { item ->
                if (item.sha256.equals(receipt.sha256, ignoreCase = true)) {
                    item.copy(onDesk = true)
                } else {
                    item
                }
            }
        }
    }

    private fun handlePhoneSaved(saved: SavedFileResult) {
        _arrivals.update { list ->
            list.map { item ->
                if (item.sha256.equals(saved.sha256, ignoreCase = true)) {
                    item.copy(
                        onPhone = true,
                        uriString = saved.uri.toString(),
                        fetching = false,
                    )
                } else {
                    item
                }
            }
        }
    }

    private fun handleDeskWant(want: TigerWantMessage) {
        val match = _arrivals.value.firstOrNull {
            it.onPhone && it.sha256.equals(want.sha256, ignoreCase = true) && it.uriString != null
        } ?: return
        fileTransferManager.sendUris(listOf(Uri.parse(match.uriString!!)))
    }

    private fun scanRecentDownloads() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return
        val cutoffSeconds = (System.currentTimeMillis() / 1000L) - 120L
        val projection = arrayOf(
            MediaStore.MediaColumns._ID,
            MediaStore.MediaColumns.DISPLAY_NAME,
            MediaStore.MediaColumns.SIZE,
            MediaStore.MediaColumns.RELATIVE_PATH,
            MediaStore.MediaColumns.IS_PENDING,
        )
        val selection = "${MediaStore.MediaColumns.DATE_ADDED} >= ? AND ${MediaStore.MediaColumns.IS_PENDING} = 0"
        val args = arrayOf(cutoffSeconds.toString())

        runCatching {
            context.contentResolver.query(
                MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                projection,
                selection,
                args,
                "${MediaStore.MediaColumns.DATE_ADDED} DESC",
            )?.use { cursor ->
                val idIdx = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns._ID)
                val nameIdx = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns.DISPLAY_NAME)
                val sizeIdx = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns.SIZE)
                val pathIdx = cursor.getColumnIndex(MediaStore.MediaColumns.RELATIVE_PATH)
                var checked = 0
                while (cursor.moveToNext() && checked < 5) {
                    checked++
                    val relPath = if (pathIdx >= 0 && !cursor.isNull(pathIdx)) cursor.getString(pathIdx) else ""
                    // Ignore files we ourselves just saved from the desk into Downloads/Tiger Shell
                    if (relPath.contains("Tiger Shell", ignoreCase = true)) continue
                    val id = cursor.getLong(idIdx)
                    val key = "dl-$id"
                    if (!seenMediaIds.add(key)) continue
                    val name = cursor.getString(nameIdx) ?: continue
                    val size = cursor.getLong(sizeIdx)
                    if (size <= 0L) continue
                    val uri = ContentUris.withAppendedId(MediaStore.Downloads.EXTERNAL_CONTENT_URI, id)
                    onPhoneArrivalDetected(uri, name, size)
                }
            }
        }.onFailure { Log.d(TAG, "Downloads scan skipped: ${it.message}") }
    }

    private fun scanRecentImages() {
        val cutoffSeconds = (System.currentTimeMillis() / 1000L) - 120L
        val projection = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            arrayOf(
                MediaStore.MediaColumns._ID,
                MediaStore.MediaColumns.DISPLAY_NAME,
                MediaStore.MediaColumns.SIZE,
                MediaStore.MediaColumns.IS_PENDING,
            )
        } else {
            arrayOf(
                MediaStore.MediaColumns._ID,
                MediaStore.MediaColumns.DISPLAY_NAME,
                MediaStore.MediaColumns.SIZE,
            )
        }
        val selection = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            "${MediaStore.MediaColumns.DATE_ADDED} >= ? AND ${MediaStore.MediaColumns.IS_PENDING} = 0"
        } else {
            "${MediaStore.MediaColumns.DATE_ADDED} >= ?"
        }
        val args = arrayOf(cutoffSeconds.toString())

        runCatching {
            context.contentResolver.query(
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI,
                projection,
                selection,
                args,
                "${MediaStore.MediaColumns.DATE_ADDED} DESC",
            )?.use { cursor ->
                val idIdx = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns._ID)
                val nameIdx = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns.DISPLAY_NAME)
                val sizeIdx = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns.SIZE)
                var checked = 0
                while (cursor.moveToNext() && checked < 5) {
                    checked++
                    val id = cursor.getLong(idIdx)
                    val key = "img-$id"
                    if (!seenMediaIds.add(key)) continue
                    val name = cursor.getString(nameIdx) ?: continue
                    val size = cursor.getLong(sizeIdx)
                    if (size <= 0L) continue
                    val uri = ContentUris.withAppendedId(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, id)
                    onPhoneArrivalDetected(uri, name, size)
                }
            }
        }.onFailure { Log.d(TAG, "Images scan skipped: ${it.message}") }
    }

    private fun onPhoneArrivalDetected(uri: Uri, name: String, sizeBytes: Long) {
        val sha256 = ReceivedFileStorage.sha256OfUri(context, uri) ?: return
        val kind = ArrivalKind.fromFilenameOrKind(name)
        val entryId = "phone-$sha256"
        val entry = ArrivalEntry(
            id = entryId,
            name = name,
            sizeBytes = sizeBytes,
            kind = kind,
            sha256 = sha256,
            origin = ArrivalOrigin.PHONE,
            uriString = uri.toString(),
            onPhone = true,
            onDesk = false,
        )
        upsertArrival(entry)

        // Announce arrival to desk so both sides stay in step
        scope.launch {
            val conn = deskFinder.activeConnection() ?: return@launch
            val msg = TigerArrivedMessage(
                v = 1,
                name = name,
                size = sizeBytes,
                kind = kind.wireName,
                sha256 = sha256,
            )
            val msgName = "${TigerSmallMessages.PREFIX_ARRIVED}${System.currentTimeMillis()}.json"
            conn.sendBytes(msgName, TigerSmallMessages.encodeArrived(msg))
        }

        // Auto-keep rule copies without ever deleting
        if (kind in autoKeepKinds && deskFinder.activeConnection() != null) {
            keepOnDesk(entryId)
        } else if (deskFinder.activeConnection() != null) {
            showPhoneArrivalNotification(entry)
        }
    }

    private fun upsertArrival(entry: ArrivalEntry) {
        _arrivals.update { list ->
            val idx = list.indexOfFirst { it.sha256.equals(entry.sha256, ignoreCase = true) }
            if (idx >= 0) {
                val old = list[idx]
                list.toMutableList().apply {
                    this[idx] = old.copy(
                        onPhone = old.onPhone || entry.onPhone,
                        onDesk = old.onDesk || entry.onDesk,
                        uriString = entry.uriString ?: old.uriString,
                    )
                }
            } else {
                (listOf(entry) + list).take(30)
            }
        }
    }

    private fun showPhoneArrivalNotification(entry: ArrivalEntry) {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val baseId = notifIdFor(entry.id)
        val keepPending = PendingIntent.getBroadcast(
            context,
            baseId + 1,
            Intent(context, TransferActionReceiver::class.java).apply {
                action = TransferActionReceiver.ACTION_ARRIVAL_KEEP_ON_DESK
                putExtra(TransferActionReceiver.EXTRA_ARRIVAL_ID, entry.id)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val alwaysPending = PendingIntent.getBroadcast(
            context,
            baseId + 2,
            Intent(context, TransferActionReceiver::class.java).apply {
                action = TransferActionReceiver.ACTION_ARRIVAL_ALWAYS_KIND
                putExtra(TransferActionReceiver.EXTRA_ARRIVAL_ID, entry.id)
                putExtra(TransferActionReceiver.EXTRA_ARRIVAL_KIND, entry.kind.name)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_tiger_shell)
            .setContentTitle(entry.name)
            .setContentText(context.getString(R.string.arrivals_notif_phone_body))
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setSilent(true)
            .setAutoCancel(true)
            .addAction(0, context.getString(R.string.arrivals_keep_on_desk), keepPending)
            .addAction(0, context.getString(R.string.arrivals_always_this_kind), alwaysPending)
            .build()

        val ignored = runCatching { nm.notify(baseId, notification) }
        ignored.exceptionOrNull()
    }

    private fun dismissNotification(id: Int) {
        context.getSystemService<NotificationManager>()?.cancel(id)
    }

    private fun notifIdFor(arrivalId: String): Int =
        30000 + (arrivalId.hashCode() and 0x3FFF)

    private fun ensureChannel() {
        val nm = context.getSystemService<NotificationManager>() ?: return
        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.arrivals_channel_name),
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = context.getString(R.string.arrivals_channel_desc)
            setShowBadge(false)
            enableVibration(false)
            setSound(null, null)
        }
        nm.createNotificationChannel(channel)
    }

    companion object {
        private const val TAG = "TigerFiles/Arrivals"
        const val CHANNEL_ID = "tiger_arrivals"
    }
}
