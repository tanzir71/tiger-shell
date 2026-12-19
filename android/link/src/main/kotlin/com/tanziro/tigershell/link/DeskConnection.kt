/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import android.content.Context
import android.net.Uri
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
import kotlinx.coroutines.withContext
import java.io.IOException
import java.security.cert.Certificate
import java.util.concurrent.CopyOnWriteArrayList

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

class DeskConnection(
    private val context: Context,
    initialInfo: DeviceInfo,
    private val trust: Trust,
    private val onStateChanged: () -> Unit,
) : PairingPeer, BaseLink.PacketReceiver {

    @Volatile
    private var info: DeviceInfo = initialInfo

    private val links = CopyOnWriteArrayList<BaseLink>()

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

    fun send(packet: NetworkPacket, onResult: ((Boolean) -> Unit)? = null) {
        val link = bestLink()
        if (link == null) {
            packet.payload?.close()
            onResult?.invoke(false)
            return
        }
        ThreadHelper.runOnNewThread {
            val ok = link.sendPacket(
                packet,
                object : SendPacketCallback {
                    override fun onSuccess() {
                        onResult?.invoke(true)
                    }

                    override fun onFailure(e: Throwable) {
                        onResult?.invoke(false)
                    }
                },
                sendPayloadFromSameThread = false,
            )
            if (!ok && onResult != null) {
                // onFailure already invoked by link.sendPacket
            }
        }
    }

    suspend fun sendPacketBlocking(packet: NetworkPacket): Boolean = withContext(Dispatchers.IO) {
        val link = bestLink() ?: run {
            packet.payload?.close()
            return@withContext false
        }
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
        result.await()
    }

    /**
     * Streams a content Uri to the paired desk via kdeconnect.share.request without loading it into memory.
     */
    suspend fun sendFile(
        uri: Uri,
        filename: String? = null,
        numberOfFiles: Int = 1,
        totalPayloadSize: Long? = null,
        lastModified: Long? = null,
        onProgress: (Int) -> Unit = {},
        onHandleReady: ((FileSendHandle) -> Unit)? = null,
    ): Result<Unit> = withContext(Dispatchers.IO) {
        val link = bestLink() ?: return@withContext Result.failure(IOException("Desk is not reachable"))
        val resolver = context.contentResolver

        val (resolvedName, resolvedSize) = queryUriMeta(uri)
        val finalName = filename ?: resolvedName ?: "file"
        val size = resolvedSize ?: resolver.openAssetFileDescriptor(uri, "r")?.use { it.length }
            ?.takeIf { it >= 0 } ?: -1L
        val stream = resolver.openInputStream(uri)
            ?: return@withContext Result.failure(IOException("Cannot open file stream"))

        val packet = NetworkPacket("kdeconnect.share.request")
        packet["filename"] = finalName
        packet["numberOfFiles"] = numberOfFiles
        packet["totalPayloadSize"] = totalPayloadSize ?: size.coerceAtLeast(0L)
        if (lastModified != null) {
            packet["lastModified"] = lastModified
        }
        packet.payload = NetworkPacket.Payload(stream, size)

        onHandleReady?.invoke(FileSendHandle(cancel = { packet.cancel() }))

        val outcome = CompletableDeferred<Result<Unit>>()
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
                        outcome.complete(Result.success(Unit))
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

    /**
     * Sends a small in-memory payload (such as a tiger-*.json message or voice clip).
     */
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
        runCatching {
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
        return name to size
    }

    fun bestLink(): BaseLink? = links.maxByOrNull { it.linkProvider.priority }

    fun hasWifiLink(): Boolean = links.any { it is LanLink }

    private fun currentTransport(): TransportKind {
        val hasWifi = links.any { it is LanLink }
        val hasBt = links.any { it !is LanLink }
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
    }
}
