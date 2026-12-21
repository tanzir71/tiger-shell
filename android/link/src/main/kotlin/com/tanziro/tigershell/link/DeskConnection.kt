/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import android.content.Context
import android.net.Uri
import android.os.SystemClock
import android.provider.OpenableColumns
import android.util.Log
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.link.kde.PairingFailureReason
import com.tanziro.tigershell.link.kde.PairingHandler
import com.tanziro.tigershell.link.kde.PairingPeer
import com.tanziro.tigershell.link.kde.SendPacketCallback
import com.tanziro.tigershell.link.kde.backends.BaseLink
import com.tanziro.tigershell.link.kde.backends.bluetooth.BluetoothLink
import com.tanziro.tigershell.link.kde.backends.lan.LanLink
import com.tanziro.tigershell.link.kde.helpers.ThreadHelper
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.BufferOverflow
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext
import java.io.IOException
import java.security.DigestInputStream
import java.security.MessageDigest
import java.security.cert.Certificate
import java.util.ArrayDeque
import java.util.concurrent.CopyOnWriteArrayList

class LargeFileRequiresWifiException(val sizeBytes: Long) :
    IOException("File is larger than 20 MB and waiting for Wi-Fi")

data class DeskConnectionState(
    val deviceId: String,
    val name: String,
    val deviceType: String,
    val protocolVersion: Int,
    val isReachable: Boolean,
    val transport: TransportKind,
    val pairState: PairingHandler.PairState,
    val verificationCode: String? = null,
    val lastPairingFailure: PairingFailureReason? = null,
) {
    val isPaired: Boolean
        get() = pairState == PairingHandler.PairState.Paired
}

data class FileSendHandle(
    val cancel: () -> Unit,
)

private data class QueuedPacket(
    val packet: NetworkPacket,
    val deadlineMs: Long,
    val onResult: ((Boolean) -> Unit)?,
)

class DeskConnection(
    private val context: Context,
    initialInfo: DeviceInfo,
    private val trust: Trust,
    private val onStateChanged: () -> Unit,
) : PairingPeer, BaseLink.PacketReceiver {

    @Volatile
    private var info: DeviceInfo = initialInfo

    private val links = CopyOnWriteArrayList<BaseLink>()
    private val pendingLock = Any()
    private val pendingPackets = ArrayDeque<QueuedPacket>()

    private val _packets = MutableSharedFlow<NetworkPacket>(
        replay = 0,
        extraBufferCapacity = 128,
        onBufferOverflow = BufferOverflow.DROP_OLDEST,
    )
    val packets: SharedFlow<NetworkPacket> = _packets.asSharedFlow()

    private val pairingHandler: PairingHandler = PairingHandler(
        peer = this,
        callback = object : PairingHandler.PairingCallback {
            override fun incomingPairRequest() {
                updateState(lastFailure = null)
            }

            override fun pairingFailed(reason: PairingFailureReason) {
                updateState(lastFailure = reason)
            }

            override fun pairingSuccessful() {
                trust.trust(info)
                updateState(lastFailure = null)
            }

            override fun unpaired() {
                trust.forget(info.id)
                updateState(lastFailure = null)
            }
        },
        state = if (trust.isPaired(initialInfo.id)) {
            PairingHandler.PairState.Paired
        } else {
            PairingHandler.PairState.NotPaired
        },
    )

    private val _state = MutableStateFlow(buildState(null))
    val state: StateFlow<DeskConnectionState> = _state.asStateFlow()

    val deviceId: String get() = info.id
    val currentInfo: DeviceInfo get() = info
    val certificateFingerprint: String
        get() = runCatching {
            val md = MessageDigest.getInstance("SHA-256")
            md.digest(info.certificate.encoded).joinToString("") { "%02x".format(it) }
        }.getOrDefault("")

    override val protocolVersion: Int get() = info.protocolVersion
    override val certificate: Certificate get() = info.certificate
    override val isReachable: Boolean get() = links.isNotEmpty()

    @Synchronized
    fun addLink(link: BaseLink) {
        info = link.deviceInfo
        if (trust.isPaired(info.id)) {
            info.saveInSettings(context)
        }
        link.addPacketReceiver(this)
        links.removeAll { it.linkProvider === link.linkProvider && it !== link }
        if (!links.contains(link)) {
            links.add(link)
        }
        links.sortByDescending { it.linkProvider.priority }
        updateState(lastFailure = _state.value.lastPairingFailure)
        flushPendingPackets()
    }

    @Synchronized
    fun updateDeviceInfo(newInfo: DeviceInfo) {
        info = newInfo
        if (trust.isPaired(info.id)) {
            info.saveInSettings(context)
        }
        updateState(lastFailure = _state.value.lastPairingFailure)
    }

    @Synchronized
    fun removeLink(link: BaseLink) {
        link.removePacketReceiver(this)
        links.remove(link)
        updateState(lastFailure = _state.value.lastPairingFailure)
    }

    fun disconnectAll() {
        for (link in links.toList()) {
            link.disconnect()
        }
        links.clear()
        clearExpiredPending(forceClearAll = true)
        updateState(lastFailure = null)
    }

    fun requestPairing() {
        pairingHandler.requestPairing()
        updateState(lastFailure = null)
    }

    fun acceptPairing() {
        pairingHandler.acceptPairing()
        updateState(lastFailure = null)
    }

    fun cancelPairing() {
        pairingHandler.cancelPairing()
        updateState(lastFailure = _state.value.lastPairingFailure)
    }

    fun unpair() {
        pairingHandler.unpair()
        updateState(lastFailure = null)
    }

    override fun onPacketReceived(np: NetworkPacket) {
        if (np.type == NetworkPacket.PACKET_TYPE_PAIR) {
            pairingHandler.packetReceived(np)
            updateState(lastFailure = _state.value.lastPairingFailure)
            return
        }
        if (pairingHandler.state != PairingHandler.PairState.Paired) {
            Log.w(TAG, "Dropping ${np.type} from unpaired device ${info.id}")
            np.payload?.close()
            return
        }
        _packets.tryEmit(np)
    }

    override fun sendPairingPacket(np: NetworkPacket, callback: SendPacketCallback?) {
        val link = bestLink()
        if (link == null) {
            callback?.onFailure(IOException("No active link"))
            return
        }
        ThreadHelper.runOnNewThread {
            link.sendPacket(np, callback ?: object : SendPacketCallback {}, sendPayloadFromSameThread = false)
        }
    }

    /**
     * Sends a packet over the highest-priority link (Wi-Fi before Bluetooth).
     * If a link drops mid-send and another link is up, fails over cleanly.
     * If no link is momentarily up, holds the packet for up to 5 seconds waiting for one.
     */
    fun send(packet: NetworkPacket, onResult: ((Boolean) -> Unit)? = null) {
        val orderedLinks = sortedLinks()
        if (orderedLinks.isEmpty()) {
            enqueuePending(packet, onResult)
            return
        }
        ThreadHelper.runOnNewThread {
            sendWithFailover(packet, orderedLinks, onResult)
        }
    }

    private fun sendWithFailover(
        packet: NetworkPacket,
        candidates: List<BaseLink>,
        onResult: ((Boolean) -> Unit)?,
    ) {
        for (link in candidates) {
            var succeeded = false
            val ok = link.sendPacket(
                packet,
                object : SendPacketCallback {
                    override fun onSuccess() {
                        succeeded = true
                    }
                },
                sendPayloadFromSameThread = false,
            )
            if (ok && succeeded) {
                onResult?.invoke(true)
                return
            }
        }
        // Check if another link became available while trying
        val fresh = sortedLinks().filterNot { it in candidates }
        if (fresh.isNotEmpty()) {
            sendWithFailover(packet, fresh, onResult)
            return
        }
        if (!packet.hasPayload()) {
            enqueuePending(packet, onResult)
        } else {
            packet.payload?.close()
            onResult?.invoke(false)
        }
    }

    private fun enqueuePending(packet: NetworkPacket, onResult: ((Boolean) -> Unit)?) {
        val now = SystemClock.elapsedRealtime()
        synchronized(pendingLock) {
            pruneExpiredLocked(now)
            if (pendingPackets.size >= MAX_PENDING_PACKETS) {
                val dropped = pendingPackets.removeFirst()
                dropped.packet.payload?.close()
                dropped.onResult?.invoke(false)
            }
            pendingPackets.addLast(
                QueuedPacket(
                    packet = packet,
                    deadlineMs = now + PENDING_PACKET_WAIT_MS,
                    onResult = onResult,
                ),
            )
        }
    }

    private fun flushPendingPackets() {
        val now = SystemClock.elapsedRealtime()
        val toSend = mutableListOf<QueuedPacket>()
        synchronized(pendingLock) {
            pruneExpiredLocked(now)
            while (pendingPackets.isNotEmpty()) {
                toSend.add(pendingPackets.removeFirst())
            }
        }
        if (toSend.isEmpty()) return
        val candidates = sortedLinks()
        if (candidates.isEmpty()) return
        ThreadHelper.runOnNewThread {
            for (item in toSend) {
                if (SystemClock.elapsedRealtime() > item.deadlineMs) {
                    item.packet.payload?.close()
                    item.onResult?.invoke(false)
                    continue
                }
                sendWithFailover(item.packet, candidates, item.onResult)
            }
        }
    }

    private fun clearExpiredPending(forceClearAll: Boolean) {
        val now = SystemClock.elapsedRealtime()
        synchronized(pendingLock) {
            if (forceClearAll) {
                while (pendingPackets.isNotEmpty()) {
                    val item = pendingPackets.removeFirst()
                    item.packet.payload?.close()
                    item.onResult?.invoke(false)
                }
            } else {
                pruneExpiredLocked(now)
            }
        }
    }

    private fun pruneExpiredLocked(now: Long) {
        while (pendingPackets.isNotEmpty() && pendingPackets.peekFirst()!!.deadlineMs < now) {
            val expired = pendingPackets.removeFirst()
            expired.packet.payload?.close()
            expired.onResult?.invoke(false)
        }
    }

    suspend fun sendPacketBlocking(packet: NetworkPacket): Boolean = withContext(Dispatchers.IO) {
        val candidates = sortedLinks()
        if (candidates.isEmpty()) {
            packet.payload?.close()
            return@withContext false
        }
        for (link in candidates) {
            val result = CompletableDeferred<Boolean>()
            link.sendPacket(
                packet,
                object : SendPacketCallback {
                    override fun onSuccess() {
                        result.complete(true)
                    }

                    override fun onFailure(e: Throwable) {
                        result.complete(false)
                    }
                },
                sendPayloadFromSameThread = true,
            )
            if (result.await()) return@withContext true
        }
        false
    }

    fun needsWifiForSize(sizeBytes: Long): Boolean =
        sizeBytes > LARGE_FILE_THRESHOLD_BYTES && !hasWifiLink()

    /**
     * Streams a content Uri to the paired desk via kdeconnect.share.request without loading it into memory,
     * computing its SHA-256 digest in the same single pass.
     * Files above 20 MB wait for Wi-Fi unless [allowOverBluetooth] is true.
     */
    suspend fun sendFile(
        uri: Uri,
        filename: String? = null,
        numberOfFiles: Int = 1,
        totalPayloadSize: Long? = null,
        lastModified: Long? = null,
        allowOverBluetooth: Boolean = false,
        waitForWifi: Boolean = false,
        onProgress: (Int) -> Unit = {},
        onHandleReady: ((FileSendHandle) -> Unit)? = null,
    ): Result<String> = withContext(Dispatchers.IO) {
        val resolver = context.contentResolver
        val (resolvedName, resolvedSize) = queryUriMeta(uri)
        val finalName = filename ?: resolvedName ?: "file"
        val size = resolvedSize ?: resolver.openAssetFileDescriptor(uri, "r")?.use { it.length }
            ?.takeIf { it >= 0 } ?: -1L

        val effectiveSize = totalPayloadSize ?: size
        if (effectiveSize > LARGE_FILE_THRESHOLD_BYTES && !hasWifiLink() && !allowOverBluetooth) {
            if (!waitForWifi) {
                return@withContext Result.failure(LargeFileRequiresWifiException(effectiveSize))
            }
            // Wait until Wi-Fi comes up on this desk
            state.first { it.transport == TransportKind.WIFI || it.transport == TransportKind.BOTH }
        }

        val link = if (effectiveSize > LARGE_FILE_THRESHOLD_BYTES && !allowOverBluetooth) {
            wifiLink() ?: return@withContext Result.failure(LargeFileRequiresWifiException(effectiveSize))
        } else {
            bestLink() ?: return@withContext Result.failure(IOException("Desk is not reachable"))
        }

        val rawStream = resolver.openInputStream(uri)
            ?: return@withContext Result.failure(IOException("Cannot open file stream"))
        val digest = MessageDigest.getInstance("SHA-256")
        val stream = DigestInputStream(rawStream, digest)

        val packet = NetworkPacket("kdeconnect.share.request")
        packet["filename"] = finalName
        packet["numberOfFiles"] = numberOfFiles
        packet["totalPayloadSize"] = totalPayloadSize ?: size.coerceAtLeast(0L)
        if (lastModified != null) {
            packet["lastModified"] = lastModified
        }
        packet.payload = NetworkPacket.Payload(stream, size)

        onHandleReady?.invoke(FileSendHandle(cancel = { packet.cancel() }))

        val outcome = CompletableDeferred<Result<String>>()
        link.sendPacket(
            packet,
            object : SendPacketCallback {
                override fun onPayloadProgressChanged(percent: Int) {
                    onProgress(percent)
                }

                override fun onSuccess() {
                    if (packet.isCanceled) {
                        outcome.complete(Result.failure(IOException("Canceled")))
                    } else {
                        val sha256 = digest.digest().joinToString("") { "%02x".format(it) }
                        outcome.complete(Result.success(sha256))
                    }
                }

                override fun onFailure(e: Throwable) {
                    outcome.complete(Result.failure(e))
                }
            },
            sendPayloadFromSameThread = true,
        )
        outcome.await()
    }

    suspend fun sendBytes(
        filename: String,
        bytes: ByteArray,
        onProgress: (Int) -> Unit = {},
    ): Result<Unit> = withContext(Dispatchers.IO) {
        val link = bestLink() ?: return@withContext Result.failure(IOException("Desk is not reachable"))
        val packet = NetworkPacket("kdeconnect.share.request")
        packet["filename"] = filename
        packet["numberOfFiles"] = 1
        packet["totalPayloadSize"] = bytes.size.toLong()
        packet.payload = NetworkPacket.Payload(bytes)

        val outcome = CompletableDeferred<Result<Unit>>()
        link.sendPacket(
            packet,
            object : SendPacketCallback {
                override fun onPayloadProgressChanged(percent: Int) {
                    onProgress(percent)
                }

                override fun onSuccess() {
                    outcome.complete(Result.success(Unit))
                }

                override fun onFailure(e: Throwable) {
                    outcome.complete(Result.failure(e))
                }
            },
            sendPayloadFromSameThread = true,
        )
        outcome.await()
    }

    private fun queryUriMeta(uri: Uri): Pair<String?, Long?> {
        var name: String? = null
        var size: Long? = null
        val ignored = runCatching {
            context.contentResolver.query(
                uri,
                arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE),
                null,
                null,
                null,
            )?.use { cursor ->
                if (cursor.moveToFirst()) {
                    val nameIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    val sizeIdx = cursor.getColumnIndex(OpenableColumns.SIZE)
                    if (nameIdx >= 0 && !cursor.isNull(nameIdx)) name = cursor.getString(nameIdx)
                    if (sizeIdx >= 0 && !cursor.isNull(sizeIdx)) size = cursor.getLong(sizeIdx)
                }
            }
        }
        ignored.exceptionOrNull()?.let { Log.d(TAG, "Metadata lookup skipped: ${it.message}") }
        return name to size
    }

    private fun sortedLinks(): List<BaseLink> =
        links.sortedByDescending { it.linkProvider.priority }

    fun bestLink(): BaseLink? = sortedLinks().firstOrNull()

    fun wifiLink(): BaseLink? = links.firstOrNull { it is LanLink }

    fun hasWifiLink(): Boolean = wifiLink() != null

    fun hasBluetoothLink(): Boolean = links.any { it is BluetoothLink }

    private fun currentTransport(): TransportKind {
        val hasWifi = hasWifiLink()
        val hasBt = hasBluetoothLink()
        return when {
            hasWifi && hasBt -> TransportKind.BOTH
            hasWifi -> TransportKind.WIFI
            hasBt -> TransportKind.BLUETOOTH
            else -> TransportKind.NONE
        }
    }

    private fun buildState(lastFailure: PairingFailureReason?): DeskConnectionState =
        DeskConnectionState(
            deviceId = info.id,
            name = info.name,
            deviceType = info.type.toString(),
            protocolVersion = info.protocolVersion,
            isReachable = links.isNotEmpty(),
            transport = currentTransport(),
            pairState = pairingHandler.state,
            verificationCode = pairingHandler.verificationKey(),
            lastPairingFailure = lastFailure,
        )

    private fun updateState(lastFailure: PairingFailureReason?) {
        _state.value = buildState(lastFailure)
        onStateChanged()
    }

    companion object {
        private const val TAG = "TigerLink/DeskConn"
        const val PENDING_PACKET_WAIT_MS: Long = 5_000L
        const val LARGE_FILE_THRESHOLD_BYTES: Long = 20L * 1024L * 1024L
        private const val MAX_PENDING_PACKETS: Int = 64
    }
}
