/*
 * SPDX-FileCopyrightText: 2014 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: replaced Device.SendPacketStatusCallback with SendPacketCallback.
 */
package com.tanziro.tigershell.link.kde.backends.lan

import android.content.Context
import android.os.SystemClock
import android.util.Log
import androidx.annotation.WorkerThread
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.link.kde.SendPacketCallback
import com.tanziro.tigershell.link.kde.backends.BaseLink
import com.tanziro.tigershell.link.kde.backends.BaseLinkProvider
import com.tanziro.tigershell.link.kde.backends.lan.LanLinkProvider.Companion.openServerSocketOnFreePort
import com.tanziro.tigershell.link.kde.helpers.LineTooLongException
import com.tanziro.tigershell.link.kde.helpers.ThreadHelper
import com.tanziro.tigershell.link.kde.helpers.TrustedDevices
import com.tanziro.tigershell.link.kde.helpers.closeSafe
import com.tanziro.tigershell.link.kde.helpers.readLineBounded
import com.tanziro.tigershell.link.kde.helpers.security.SslHelper.convertToSslSocket
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonPrimitive
import java.io.BufferedInputStream
import java.io.IOException
import java.io.OutputStream
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.net.SocketTimeoutException
import java.security.cert.CertificateException
import javax.net.ssl.SSLHandshakeException
import javax.net.ssl.SSLSocket

class LanLink(
    context: Context,
    linkProvider: BaseLinkProvider,
    override var deviceInfo: DeviceInfo,
    @Volatile private var socket: SSLSocket,
) : BaseLink(context, linkProvider) {

    override val name = "LanLink"

    private val writeLock = Any()

    override fun disconnect() {
        Log.i(TAG, "Disconnect socket: ${socket.hashCode()}")
        try {
            socket.close()
        } catch (e: IOException) {
            Log.e(TAG, "Disconnect error", e)
        }
    }

    fun reset(newSocket: SSLSocket, newDeviceInfo: DeviceInfo) {
        deviceInfo = newDeviceInfo
        val oldSocket = socket
        socket = newSocket
        oldSocket.closeSafe()
        startListening()
    }

    fun startListening() {
        val currentSocket = socket
        ThreadHelper.runOnNewThread {
            try {
                val stream = BufferedInputStream(currentSocket.inputStream)
                while (true) {
                    val isTrusted = TrustedDevices.isTrustedDevice(context, deviceId)
                    val maxSize = if (isTrusted) MAX_PACKET_SIZE else MAX_UNPAIRED_PACKET_SIZE
                    val packet: String = try {
                        readLineBounded(stream, maxSize)
                    } catch (e: LineTooLongException) {
                        if (!isTrusted) {
                            throw e
                        }
                        continue
                    } catch (_: SocketTimeoutException) {
                        continue
                    }
                    if (packet.isEmpty()) {
                        continue
                    }
                    val np = NetworkPacket.unserialize(packet)
                    receivedNetworkPacket(np)
                }
            } catch (e: Exception) {
                Log.i(TAG, "Socket closed: ${currentSocket.hashCode()}. Reason: ${e.message}")
                currentSocket.closeSafe()

                try {
                    Thread.sleep(300)
                } catch (_: InterruptedException) {
                }

                val thereIsANewSocket = (currentSocket !== socket)
                if (!thereIsANewSocket) {
                    Log.i(TAG, "Socket closed and there's no new socket, disconnecting device")
                    linkProvider.onConnectionLost(this@LanLink)
                }
            }
        }
    }

    @WorkerThread
    override fun sendPacket(
        np: NetworkPacket,
        callback: SendPacketCallback,
        sendPayloadFromSameThread: Boolean,
    ): Boolean {
        var payloadTransferStarted = false
        try {
            val server: ServerSocket? = if (np.hasPayload()) {
                openServerSocketOnFreePort(LanLinkProvider.PAYLOAD_TRANSFER_MIN_PORT).also {
                    np.payloadTransferInfo = buildJsonObject {
                        put("port", JsonPrimitive(it.localPort))
                    }
                }
            } else {
                null
            }

            try {
                val data = np.serialize().toByteArray(Charsets.UTF_8)
                synchronized(writeLock) {
                    val writer: OutputStream = socket.outputStream
                    writer.write(data)
                    writer.flush()
                }
            } catch (e: Exception) {
                disconnect()
                server?.closeSafe()
                throw e
            }

            if (server != null) {
                if (sendPayloadFromSameThread) {
                    payloadTransferStarted = true
                    sendPayload(np, callback, server)
                } else {
                    ThreadHelper.runOnNewThread {
                        try {
                            sendPayload(np, callback, server)
                        } catch (e: IOException) {
                            Log.e(TAG, "Async sendPayload failed for packet ${np.type}", e)
                        }
                    }
                    payloadTransferStarted = true
                }
            }

            if (!np.isCanceled) {
                callback.onSuccess()
            }
            return true
        } catch (e: Exception) {
            callback.onFailure(e)
            return false
        } finally {
            if (!payloadTransferStarted) {
                np.payload?.close()
            }
        }
    }

    @Throws(IOException::class)
    private fun sendPayload(
        np: NetworkPacket,
        callback: SendPacketCallback,
        server: ServerSocket,
    ) {
        val payload = np.payload!!
        var payloadSocket: Socket? = null
        try {
            if (np.isCanceled) {
                return
            }

            val inputStream = payload.inputStream
                ?: throw IOException("Payload for packet ${np.type} has no InputStream")

            server.soTimeout = 10 * 1000

            payloadSocket = server.accept()
            LanLinkProvider.enableKeepAlive(payloadSocket)

            payloadSocket = convertToSslSocket(
                context,
                payloadSocket,
                deviceId,
                isDeviceTrusted = true,
                clientMode = false,
            )

            val outputStream = payloadSocket.outputStream

            Log.i(TAG, "Beginning to send payload for ${np.type}")
            val buffer = ByteArray(PAYLOAD_BUFFER_SIZE)
            val size = np.payloadSize
            var bytesRead = 0
            var progress: Long = 0
            var timeSinceLastUpdate: Long = -1
            while (!np.isCanceled && (inputStream.read(buffer).also { bytesRead = it }) != -1) {
                progress += bytesRead
                outputStream.write(buffer, 0, bytesRead)
                if (size > 0) {
                    if (timeSinceLastUpdate + 250 < SystemClock.elapsedRealtime()) {
                        val percent = ((100 * progress) / size).toInt().coerceIn(0, 100)
                        callback.onPayloadProgressChanged(percent)
                        timeSinceLastUpdate = SystemClock.elapsedRealtime()
                    }
                }
            }
            outputStream.flush()
            if (!np.isCanceled && size > 0 && progress != size) {
                throw IOException("Payload ended early ($progress of $size bytes)")
            }
            if (!np.isCanceled) {
                callback.onPayloadProgressChanged(100)
            }
            Log.i(TAG, "Finished sending payload ($progress bytes written)")
        } catch (e: SocketTimeoutException) {
            Log.e(TAG, "Socket for payload in packet ${np.type} timed out.")
            throw e
        } catch (e: CertificateException) {
            Log.e(TAG, "Payload SSLSocket failed", e)
            throw IOException("Payload SSL socket failed", e)
        } catch (e: SSLHandshakeException) {
            Log.e(TAG, "Payload SSLSocket failed", e)
            throw IOException("Payload SSL socket failed", e)
        } finally {
            server.closeSafe()
            payloadSocket?.closeSafe()
            payload.close()
        }
    }

    private fun receivedNetworkPacket(np: NetworkPacket) {
        if (np.hasPayloadTransferInfo()) {
            var payloadSocket = Socket()
            try {
                val tcpPort = np.payloadTransferInfo.getValue("port").jsonPrimitive.int
                val deviceAddress = socket.remoteSocketAddress as InetSocketAddress
                payloadSocket.connect(InetSocketAddress(deviceAddress.address, tcpPort), 10_000)
                LanLinkProvider.enableKeepAlive(payloadSocket)
                payloadSocket = convertToSslSocket(
                    context,
                    payloadSocket,
                    deviceId,
                    isDeviceTrusted = true,
                    clientMode = true,
                )
                np.payload = NetworkPacket.Payload(payloadSocket, np.payloadSize)
            } catch (e: Exception) {
                payloadSocket.closeSafe()
                Log.e(TAG, "Exception connecting to payload remote socket", e)
            }
        }

        packetReceived(np)
    }

    companion object {
        private const val TAG = "TigerLink/LanLink"
        private const val MAX_PACKET_SIZE: Int = 32 * 1024 * 1024
        private const val MAX_UNPAIRED_PACKET_SIZE: Int = 64 * 1024
        private const val PAYLOAD_BUFFER_SIZE: Int = 256 * 1024
    }
}
