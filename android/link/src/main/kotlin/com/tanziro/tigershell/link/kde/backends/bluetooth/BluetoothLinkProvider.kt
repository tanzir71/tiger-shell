/*
 * SPDX-FileCopyrightText: 2016 Saikrishna Arcot <saiarcot895@gmail.com>
 * SPDX-FileCopyrightText: 2024 Rob Emery <git@mintsoft.net>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: enabled by default, uses BluetoothManager adapter, checks Android 12+ permissions, tracks Wi-Fi-only desks when SDP finds no RFCOMM service.
 */
package com.tanziro.tigershell.link.kde.backends.bluetooth

import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothClass
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothServerSocket
import android.bluetooth.BluetoothSocket
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.net.Network
import android.os.Build
import android.os.ParcelUuid
import android.os.Parcelable
import android.util.Base64
import android.util.Log
import androidx.core.content.ContextCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.link.BluetoothPermissions
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.link.kde.SendPacketCallback
import com.tanziro.tigershell.link.kde.backends.BaseLinkProvider
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper
import com.tanziro.tigershell.link.kde.helpers.ThreadHelper
import com.tanziro.tigershell.link.kde.helpers.TrustedDevices
import com.tanziro.tigershell.link.kde.helpers.closeSafe
import com.tanziro.tigershell.link.kde.helpers.security.SslHelper
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.io.Closeable
import java.io.IOException
import java.io.InputStreamReader
import java.io.Reader
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import java.util.UUID
import kotlin.text.Charsets.UTF_8

class BluetoothLinkProvider(private val context: Context) : BaseLinkProvider() {
    private val visibleDevices: MutableMap<String, BluetoothLink> = HashMap()
    private val sockets: MutableMap<BluetoothDevice?, BluetoothSocket> = HashMap()
    private val bluetoothAdapter: BluetoothAdapter? =
        context.getSystemService<BluetoothManager>()?.adapter

    private var serverRunnable: ServerRunnable? = null
    private var clientRunnable: ClientRunnable? = null

    private val _serviceNotFoundOnDesk = MutableStateFlow(false)
    val serviceNotFoundOnDesk: StateFlow<Boolean> = _serviceNotFoundOnDesk.asStateFlow()

    @Throws(CertificateException::class)
    private fun addLink(identityPacket: NetworkPacket, link: BluetoothLink) {
        val deviceId = identityPacket.getString("deviceId")
        val oldLink = synchronized(visibleDevices) {
            val prev = visibleDevices[deviceId]
            if (prev === link) return
            visibleDevices[deviceId] = link
            prev
        }
        _serviceNotFoundOnDesk.value = false
        onConnectionReceived(link)
        link.startListening()
        oldLink?.disconnect()
    }

    @Synchronized
    override fun onStart() {
        if (clientRunnable != null || serverRunnable != null) return
        if (!BluetoothPermissions.isGranted(context)) return
        val adapter = bluetoothAdapter ?: return
        if (!adapter.isEnabled) return

        clientRunnable = ClientRunnable()
        ThreadHelper.runOnNewThread(clientRunnable!!)

        serverRunnable = ServerRunnable()
        ThreadHelper.runOnNewThread(serverRunnable!!)
    }

    @Synchronized
    override fun onNetworkChange(network: Network?) {
        onStop()
        onStart()
    }

    @Synchronized
    override fun onStop() {
        if (clientRunnable == null && serverRunnable == null) return
        clientRunnable?.stopProcessing()
        serverRunnable?.stopProcessing()
        clientRunnable = null
        serverRunnable = null
    }

    override val name: String = "BluetoothLinkProvider"
    override val priority: Int = 10

    fun disconnectedLink(link: BluetoothLink, remoteAddress: BluetoothDevice?) {
        synchronized(sockets) { sockets.remove(remoteAddress) }
        synchronized(visibleDevices) { visibleDevices.remove(link.deviceId) }
        onConnectionLost(link)
    }

    private fun isCertificateValid(deviceInfo: DeviceInfo): Boolean {
        val certDeviceId = SslHelper.getCommonNameFromCertificate(deviceInfo.certificate as X509Certificate)
        if (certDeviceId != deviceInfo.id) {
            Log.w(TAG, "DeviceID in cert doesn't match identity packet: ${deviceInfo.id} vs $certDeviceId")
            return false
        }
        if (TrustedDevices.isTrustedDevice(context, deviceInfo.id) &&
            deviceInfo.certificate != TrustedDevices.getDeviceCertificate(context, deviceInfo.id)
        ) {
            Log.w(TAG, "Certificate mismatch for trusted device ${deviceInfo.id}")
            return false
        }
        return true
    }

    private fun rejectConnection(device: BluetoothDevice?, socket: BluetoothSocket, connection: Closeable) {
        connection.closeSafe()
        synchronized(sockets) { sockets.remove(device, socket) }
    }

    private inner class ServerRunnable : Runnable {
        @Volatile
        private var continueProcessing = true
        private var serverSocket: BluetoothServerSocket? = null

        @Synchronized
        fun stopProcessing() {
            continueProcessing = false
            serverSocket?.closeSafe()
        }

        @SuppressLint("MissingPermission")
        override fun run() {
            val adapter = bluetoothAdapter ?: return
            val socket = try {
                adapter.listenUsingRfcommWithServiceRecord("KDE Connect", SERVICE_UUID)
            } catch (e: IOException) {
                Log.e(TAG, "RFCOMM server listen failed", e)
                return
            } catch (e: SecurityException) {
                Log.w(TAG, "Missing BLUETOOTH_CONNECT permission for server socket", e)
                return
            }
            synchronized(this) {
                if (!continueProcessing) {
                    socket.closeSafe()
                    return
                }
                serverSocket = socket
            }
            try {
                while (continueProcessing) {
                    val clientSocket = socket.accept()
                    try {
                        connect(clientSocket)
                    } catch (_: Exception) {
                    }
                }
            } catch (e: Exception) {
                if (continueProcessing) {
                    Log.d(TAG, "Bluetooth server accept ended: ${e.message}")
                }
            } finally {
                socket.closeSafe()
            }
        }

        @Throws(Exception::class)
        private fun connect(socket: BluetoothSocket) {
            synchronized(sockets) {
                if (sockets.containsKey(socket.remoteDevice)) {
                    socket.closeSafe()
                    return
                }
                sockets[socket.remoteDevice] = socket
            }
            try {
                Thread.sleep(500)
            } catch (e: Exception) {
                rejectConnection(socket.remoteDevice, socket, socket)
                throw e
            }
            var connection: ConnectionMultiplexer? = null
            try {
                connection = ConnectionMultiplexer(socket)
                val outputStream = connection.defaultOutputStream
                val inputStream = connection.defaultInputStream

                val np = DeviceHelper.getDeviceInfo(context).toIdentityPacket()
                val myCertificate = Base64.encodeToString(SslHelper.certificate.encoded, 0)
                np["certificate"] = "-----BEGIN CERTIFICATE-----\n$myCertificate\n-----END CERTIFICATE-----\n"

                outputStream.write(np.serialize().toByteArray(UTF_8))
                outputStream.flush()

                val sb = StringBuilder()
                val reader: Reader = InputStreamReader(inputStream, UTF_8)
                var charsRead = 0
                val buf = CharArray(512)
                while (sb.lastIndexOf("\n") == -1 && reader.read(buf).also { charsRead = it } != -1) {
                    sb.append(buf, 0, charsRead)
                }
                val response = sb.toString().substringBefore('\n')
                val identityPacket = NetworkPacket.unserialize(response)
                if (!DeviceInfo.isValidIdentityPacket(identityPacket)) {
                    rejectConnection(socket.remoteDevice, socket, connection)
                    return
                }
                val pem = identityPacket.getString("certificate")
                val base64 = pem
                    .replace("-----BEGIN CERTIFICATE-----\n", "")
                    .replace("-----END CERTIFICATE-----\n", "")
                val certificate = SslHelper.parseCertificate(Base64.decode(base64, 0))
                val deviceInfo = DeviceInfo.fromIdentityPacketAndCert(identityPacket, certificate)
                if (!isCertificateValid(deviceInfo)) {
                    rejectConnection(socket.remoteDevice, socket, connection)
                    return
                }
                val link = BluetoothLink(
                    context,
                    connection,
                    inputStream,
                    outputStream,
                    socket.remoteDevice,
                    deviceInfo,
                    this@BluetoothLinkProvider,
                )
                addLink(identityPacket, link)
            } catch (e: Exception) {
                Log.i(TAG, "Bluetooth server handshake failed: ${e.message}")
                rejectConnection(socket.remoteDevice, socket, connection ?: socket)
                throw e
            }
        }
    }

    private val connectionThreads: MutableMap<BluetoothDevice?, Thread> = HashMap()

    private inner class ClientRunnable : BroadcastReceiver(), Runnable {
        @Volatile
        private var continueProcessing = true

        fun stopProcessing() {
            continueProcessing = false
        }

        override fun run() {
            try {
                val filter = IntentFilter(BluetoothDevice.ACTION_UUID)
                ContextCompat.registerReceiver(context, this, filter, ContextCompat.RECEIVER_EXPORTED)
                if (continueProcessing) {
                    discoverDeviceServices()
                    try {
                        Thread.sleep(15_000)
                    } catch (_: InterruptedException) {
                    }
                }
                context.unregisterReceiver(this)
            } catch (se: SecurityException) {
                Log.w(TAG, "Bluetooth permission error during SDP discovery", se)
            } catch (_: IllegalArgumentException) {
            }
        }

        @SuppressLint("MissingPermission")
        private fun discoverDeviceServices() {
            val pairedDevices = bluetoothAdapter?.bondedDevices ?: return
            for (device in pairedDevices) {
                if (synchronized(sockets) { sockets.containsKey(device) }) continue
                if (!canRunKdeConnect(device)) continue
                device.fetchUuidsWithSdp()
            }
        }

        @SuppressLint("MissingPermission")
        private fun canRunKdeConnect(device: BluetoothDevice): Boolean {
            if (device.type == BluetoothDevice.DEVICE_TYPE_LE) return false
            return when (device.bluetoothClass?.majorDeviceClass) {
                BluetoothClass.Device.Major.AUDIO_VIDEO,
                BluetoothClass.Device.Major.PERIPHERAL,
                BluetoothClass.Device.Major.IMAGING,
                BluetoothClass.Device.Major.WEARABLE,
                BluetoothClass.Device.Major.TOY,
                BluetoothClass.Device.Major.HEALTH,
                -> false
                else -> true
            }
        }

        @SuppressLint("MissingPermission")
        @Suppress("DEPRECATION")
        override fun onReceive(context: Context, intent: Intent) {
            if (BluetoothDevice.ACTION_UUID != intent.action) return
            val device: BluetoothDevice? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE, BluetoothDevice::class.java)
            } else {
                intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE)
            }
            val activeUuids: Array<out Parcelable>? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                intent.getParcelableArrayExtra(BluetoothDevice.EXTRA_UUID, ParcelUuid::class.java)
            } else {
                intent.getParcelableArrayExtra(BluetoothDevice.EXTRA_UUID)
            }
            if (device == null || synchronized(sockets) { sockets.containsKey(device) }) return
            if (activeUuids == null) return

            var found = false
            for (uuid in activeUuids) {
                val s = uuid.toString()
                if (s.equals(SERVICE_UUID.toString(), ignoreCase = true) ||
                    s.equals(BYTE_REVERSED_SERVICE_UUID.toString(), ignoreCase = true)
                ) {
                    found = true
                    connectToDevice(device)
                    break
                }
            }
            if (!found && device.bluetoothClass?.majorDeviceClass == BluetoothClass.Device.Major.COMPUTER) {
                if (synchronized(visibleDevices) { visibleDevices.isEmpty() }) {
                    _serviceNotFoundOnDesk.value = true
                }
            }
        }

        private fun connectToDevice(device: BluetoothDevice) {
            synchronized(connectionThreads) {
                val existing = connectionThreads[device]
                if (existing == null || !existing.isAlive) {
                    val t = Thread(ClientConnect(device), "TigerBluetoothConnect")
                    t.start()
                    connectionThreads[device] = t
                }
            }
        }
    }

    private inner class ClientConnect(private val device: BluetoothDevice) : Runnable {
        @SuppressLint("MissingPermission")
        override fun run() {
            if (synchronized(sockets) { sockets.containsKey(device) }) return
            var socket: BluetoothSocket? = null
            try {
                bluetoothAdapter?.cancelDiscovery()
                socket = device.createRfcommSocketToServiceRecord(SERVICE_UUID)
                socket.connect()
            } catch (e: Exception) {
                Log.i(TAG, "RFCOMM connect failed for ${device.address}: ${e.message}")
                socket?.closeSafe()
                return
            }
            synchronized(sockets) {
                if (sockets.containsKey(device)) {
                    socket.closeSafe()
                    return
                }
                sockets[device] = socket
            }
            var connection: ConnectionMultiplexer? = null
            try {
                Thread.sleep(500)
                connection = ConnectionMultiplexer(socket)
                val outputStream = connection.defaultOutputStream
                val inputStream = connection.defaultInputStream

                var character = 0
                val sb = StringBuilder()
                while (sb.lastIndexOf("\n") == -1 && inputStream.read().also { character = it } != -1) {
                    sb.append(character.toChar())
                }
                val identityPacket = NetworkPacket.unserialize(sb.toString())
                if (!DeviceInfo.isValidIdentityPacket(identityPacket)) {
                    rejectConnection(device, socket, connection)
                    return
                }
                val myId = DeviceHelper.getDeviceId(context)
                val peerId = identityPacket.getString("deviceId")
                if (peerId == myId || synchronized(visibleDevices) { visibleDevices.containsKey(peerId) }) {
                    rejectConnection(device, socket, connection)
                    return
                }
                val pem = identityPacket.getString("certificate")
                val base64 = pem
                    .replace("-----BEGIN CERTIFICATE-----\n", "")
                    .replace("-----END CERTIFICATE-----\n", "")
                val certificate = SslHelper.parseCertificate(Base64.decode(base64, 0))
                val deviceInfo = DeviceInfo.fromIdentityPacketAndCert(identityPacket, certificate)
                if (!isCertificateValid(deviceInfo)) {
                    rejectConnection(device, socket, connection)
                    return
                }
                val link = BluetoothLink(
                    context,
                    connection,
                    inputStream,
                    outputStream,
                    socket.remoteDevice,
                    deviceInfo,
                    this@BluetoothLinkProvider,
                )
                val np2 = DeviceHelper.getDeviceInfo(context).toIdentityPacket()
                val myCertificate = Base64.encodeToString(SslHelper.certificate.encoded, 0)
                np2["certificate"] = "-----BEGIN CERTIFICATE-----\n$myCertificate\n-----END CERTIFICATE-----\n"

                link.sendPacket(
                    np2,
                    object : SendPacketCallback {
                        override fun onSuccess() {
                            try {
                                addLink(identityPacket, link)
                            } catch (e: CertificateException) {
                                Log.e(TAG, "Certificate error adding BT link", e)
                            }
                        }
                    },
                    sendPayloadFromSameThread = true,
                )
            } catch (e: Exception) {
                Log.e(TAG, "Bluetooth client handshake failed", e)
                rejectConnection(device, socket, connection ?: socket)
            }
        }
    }

    companion object {
        private const val TAG = "TigerLink/BtProvider"
        val SERVICE_UUID: UUID = UUID.fromString("185f3df4-3268-4e3f-9fca-d4d5059915bd")
        val BYTE_REVERSED_SERVICE_UUID: UUID = UUID(
            java.lang.Long.reverseBytes(SERVICE_UUID.leastSignificantBits),
            java.lang.Long.reverseBytes(SERVICE_UUID.mostSignificantBits),
        )
    }
}
