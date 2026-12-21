/*
 * SPDX-FileCopyrightText: 2026 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: removed KDE TrustedNetworkHelper and CustomDevicesActivity UI coupling; added direct host API.
 */
package com.tanziro.tigershell.link.kde.backends.lan

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.net.Network
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.system.Os
import android.system.OsConstants
import android.util.Log
import androidx.annotation.WorkerThread
import androidx.core.content.ContextCompat
import androidx.core.content.edit
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.link.kde.backends.BaseLink
import com.tanziro.tigershell.link.kde.backends.BaseLinkProvider
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper
import com.tanziro.tigershell.link.kde.helpers.ThreadHelper
import com.tanziro.tigershell.link.kde.helpers.TrustedDevices
import com.tanziro.tigershell.link.kde.helpers.closeSafe
import com.tanziro.tigershell.link.kde.helpers.isPrivateAddress
import com.tanziro.tigershell.link.kde.helpers.readLineBounded
import com.tanziro.tigershell.link.kde.helpers.security.SslHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.serialization.SerializationException
import java.io.IOException
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.net.SocketException
import java.security.cert.CertificateException
import java.util.concurrent.ConcurrentHashMap
import javax.net.SocketFactory
import javax.net.ssl.HandshakeCompletedEvent
import javax.net.ssl.SSLSocket

class LanLinkProvider(private val context: Context) : BaseLinkProvider() {

    private val visibleDevices = ConcurrentHashMap<String, LanLink>()
    private val mdnsDiscovery = MdnsDiscovery(context, this)

    private val lastConnectionTimeByDeviceId = ConcurrentHashMap<String, Long>()
    private val lastConnectionTimeByIp = ConcurrentHashMap<InetAddress, Long>()

    private val customHostPrefs = context.getSharedPreferences(CUSTOM_HOSTS_PREFS, Context.MODE_PRIVATE)

    @Volatile
    private var customDeviceAddresses = emptyList<InetAddress>()

    @Volatile
    private var tcpServer: ServerSocket? = null

    @Volatile
    private var udpServer: DatagramSocket? = null

    private val networkChangeScope = CoroutineScope(Dispatchers.IO)
    private var networkChangeJob: Job? = null

    @Volatile
    private var isStopped = true

    fun hasDevice(id: String): Boolean = visibleDevices.containsKey(id)

    fun addCustomHost(host: String) {
        val cleaned = host.trim()
        if (cleaned.isEmpty()) return
        val current = customHostPrefs.getStringSet(KEY_HOSTS, emptySet())?.toMutableSet() ?: mutableSetOf()
        current.add(cleaned)
        customHostPrefs.edit { putStringSet(KEY_HOSTS, current) }
        ThreadHelper.runOnNewThread {
            updateCustomDevicesList()
            val resolved = runCatching { InetAddress.getAllByName(cleaned).toList() }.getOrDefault(emptyList())
            if (resolved.isNotEmpty()) {
                sendUdpIdentityPacket(resolved, null)
            }
        }
    }

    fun getCustomHosts(): List<String> =
        customHostPrefs.getStringSet(KEY_HOSTS, emptySet())?.sorted() ?: emptyList()

    fun updateCustomDevicesList() {
        val hosts = customHostPrefs.getStringSet(KEY_HOSTS, emptySet()) ?: emptySet()
        customDeviceAddresses = hosts.flatMap { host ->
            runCatching { InetAddress.getAllByName(host).toList() }.getOrDefault(emptyList())
        }
    }

    override fun onConnectionLost(link: BaseLink) {
        val deviceId = link.deviceId
        if (visibleDevices.remove(deviceId, link)) {
            super.onConnectionLost(link)
        }
    }

    fun unserializeReceivedIdentityPacket(message: String): Pair<NetworkPacket, Boolean>? {
        val identityPacket = try {
            NetworkPacket.unserialize(message)
        } catch (e: SerializationException) {
            Log.w(TAG, "Invalid identity packet received: ${e.message}")
            return null
        }

        if (!DeviceInfo.isValidIdentityPacket(identityPacket)) {
            Log.w(TAG, "Invalid identity packet received.")
            return null
        }

        val deviceId = identityPacket.getString("deviceId")
        val myId = DeviceHelper.getDeviceId(context)
        if (deviceId == myId) {
            return null
        }

        if (rateLimitByDeviceId(deviceId)) {
            Log.i(TAG, "Rate-limiting second packet from device $deviceId")
            return null
        }

        val deviceTrusted = TrustedDevices.isTrustedDevice(context, deviceId)
        return Pair(identityPacket, deviceTrusted)
    }

    @WorkerThread
    @Throws(IOException::class, CertificateException::class)
    private fun tcpPacketReceived(socket: Socket) {
        val address = socket.inetAddress

        if (rateLimitByIp(address)) {
            socket.closeSafe()
            return
        }

        if (!isAllowedAddress(address)) {
            Log.i(TAG, "Discarding TCP packet from non-local IP: $address")
            socket.closeSafe()
            return
        }

        val message = try {
            readLineBounded(socket.getInputStream(), MAX_IDENTITY_PACKET_SIZE)
        } catch (e: Exception) {
            Log.e(TAG, "Exception reading initial TCP identity", e)
            socket.closeSafe()
            return
        }

        val (identityPacket, deviceTrusted) = unserializeReceivedIdentityPacket(message) ?: run {
            socket.closeSafe()
            return
        }

        val targetDeviceId = identityPacket.getStringOrNull("targetDeviceId")
        val targetProtocolVersion = identityPacket.getIntOrNull("targetProtocolVersion")
        if (targetDeviceId != null && targetDeviceId != DeviceHelper.getDeviceId(context)) {
            socket.closeSafe()
            return
        }
        if (targetProtocolVersion != null && targetProtocolVersion != DeviceHelper.PROTOCOL_VERSION) {
            socket.closeSafe()
            return
        }

        identityPacketReceived(identityPacket, socket, ConnectionStarted.Locally, deviceTrusted)
    }

    private fun isAllowedAddress(address: InetAddress): Boolean =
        isPrivateAddress(address) || customDeviceAddresses.contains(address)

    fun rateLimitByIp(address: InetAddress): Boolean {
        val now = SystemClock.elapsedRealtime()
        val last = lastConnectionTimeByIp[address]
        if (last != null && (last + MILLIS_DELAY_BETWEEN_CONNECTIONS_TO_SAME_DEVICE > now)) {
            return true
        }
        lastConnectionTimeByIp[address] = now
        if (lastConnectionTimeByIp.size > MAX_RATE_LIMIT_ENTRIES) {
            lastConnectionTimeByIp.entries.removeIf { it.value + MILLIS_DELAY_BETWEEN_CONNECTIONS_TO_SAME_DEVICE < now }
        }
        return false
    }

    fun rateLimitByDeviceId(deviceId: String): Boolean {
        val now = SystemClock.elapsedRealtime()
        val last = lastConnectionTimeByDeviceId[deviceId]
        if (last != null && (last + MILLIS_DELAY_BETWEEN_CONNECTIONS_TO_SAME_DEVICE > now)) {
            return true
        }
        lastConnectionTimeByDeviceId[deviceId] = now
        if (lastConnectionTimeByDeviceId.size > MAX_RATE_LIMIT_ENTRIES) {
            lastConnectionTimeByDeviceId.entries.removeIf { it.value + MILLIS_DELAY_BETWEEN_CONNECTIONS_TO_SAME_DEVICE < now }
        }
        return false
    }

    @WorkerThread
    private fun udpPacketReceived(packet: DatagramPacket) {
        val address = packet.address

        if (rateLimitByIp(address)) return
        if (!isAllowedAddress(address)) return

        val message = String(packet.data, 0, packet.length, Charsets.UTF_8)
        val (identityPacket, deviceTrusted) = unserializeReceivedIdentityPacket(message) ?: return

        val tcpPort = identityPacket.getInt("tcpPort", MIN_PORT)
        if (tcpPort !in MIN_PORT..MAX_PORT) {
            Log.e(TAG, "TCP port outside KDE Connect range: $tcpPort")
            return
        }

        var socket: Socket? = null
        try {
            socket = SocketFactory.getDefault().createSocket(address, tcpPort)
            configureSocket(socket)

            val myDeviceInfo = DeviceHelper.getDeviceInfo(context)
            val myIdentity = myDeviceInfo.toIdentityPacket()
            myIdentity["targetDeviceId"] = identityPacket.getString("deviceId")
            myIdentity["targetProtocolVersion"] = identityPacket.getInt("protocolVersion", DeviceHelper.PROTOCOL_VERSION)

            val out = socket.getOutputStream()
            out.write(myIdentity.serialize().toByteArray(Charsets.UTF_8))
            out.flush()

            identityPacketReceived(identityPacket, socket, ConnectionStarted.Remotely, deviceTrusted)
            socket = null
        } catch (e: Exception) {
            Log.e(TAG, "Exception handling UDP broadcast from $address", e)
        } finally {
            socket?.closeSafe()
        }
    }

    private fun configureSocket(socket: Socket) {
        try {
            socket.tcpNoDelay = true
            socket.soTimeout = 10 * 1000
        } catch (e: SocketException) {
            Log.e(TAG, "Socket configuration error", e)
        }
        enableKeepAlive(socket)
    }

    @WorkerThread
    @Throws(IOException::class, CertificateException::class)
    private fun identityPacketReceived(
        identityPacket: NetworkPacket,
        socket: Socket,
        connectionStarted: ConnectionStarted,
        deviceTrusted: Boolean,
    ) {
        val deviceId = identityPacket.getString("deviceId")
        val protocolVersion = identityPacket.getInt("protocolVersion")

        if (deviceTrusted && isProtocolDowngrade(deviceId, protocolVersion)) {
            Log.w(TAG, "Refusing protocol downgrade to version $protocolVersion")
            socket.closeSafe()
            return
        }

        if (deviceTrusted && !TrustedDevices.isCertificateStored(context, deviceId)) {
            Log.e(TAG, "Device trusted but no certificate stored.")
            socket.closeSafe()
            return
        }

        if (!deviceTrusted && visibleDevices.size >= MAX_UNPAIRED_CONNECTIONS) {
            socket.closeSafe()
            return
        }

        // The side that accepted TCP is the TLS client; the side that opened TCP is the TLS server.
        val clientMode = (connectionStarted == ConnectionStarted.Locally)
        val sslSocket = SslHelper.convertToSslSocket(context, socket, deviceId, deviceTrusted, clientMode)
        sslSocket.addHandshakeCompletedListener { event: HandshakeCompletedEvent ->
            ThreadHelper.runOnNewThread {
                val mode = if (clientMode) "client" else "server"
                try {
                    val secureIdentityPacket: NetworkPacket = if (protocolVersion >= 8) {
                        val myIdentity = DeviceHelper.getDeviceInfo(context).toIdentityPacket()
                        val writer = sslSocket.getOutputStream()
                        writer.write(myIdentity.serialize().toByteArray(Charsets.UTF_8))
                        writer.flush()

                        val line = readLineBounded(sslSocket.getInputStream(), MAX_IDENTITY_PACKET_SIZE)
                        val encryptedId = NetworkPacket.unserialize(line)
                        if (!DeviceInfo.isValidIdentityPacket(encryptedId)) {
                            sslSocket.closeSafe()
                            return@runOnNewThread
                        }
                        if (encryptedId.getInt("protocolVersion") != protocolVersion) {
                            sslSocket.closeSafe()
                            return@runOnNewThread
                        }
                        if (encryptedId.getString("deviceId") != deviceId) {
                            sslSocket.closeSafe()
                            return@runOnNewThread
                        }
                        encryptedId
                    } else {
                        identityPacket
                    }

                    val certificate = event.peerCertificates[0]
                    val deviceInfo = DeviceInfo.fromIdentityPacketAndCert(secureIdentityPacket, certificate)
                    Log.i(TAG, "TLS handshake ($mode) succeeded with ${deviceInfo.name}")
                    addOrUpdateLink(sslSocket, deviceInfo)
                } catch (e: Exception) {
                    Log.e(TAG, "Post-handshake ($mode) failed with $deviceId", e)
                    sslSocket.closeSafe()
                }
            }
        }

        sslSocket.startHandshake()
    }

    private fun isProtocolDowngrade(deviceId: String, protocolVersion: Int): Boolean {
        val lastKnown = DeviceInfo.loadProtocolVersionFromSettings(context, deviceId)
        return lastKnown > protocolVersion
    }

    @WorkerThread
    @Synchronized
    private fun addOrUpdateLink(socket: SSLSocket, deviceInfo: DeviceInfo) {
        var linkCreated = false
        val link = visibleDevices.computeIfAbsent(deviceInfo.id) {
            linkCreated = true
            LanLink(context, this, deviceInfo, socket)
        }

        if (linkCreated) {
            onConnectionReceived(link)
            link.startListening()
        } else {
            if (link.deviceInfo.certificate != deviceInfo.certificate) {
                Log.e(TAG, "Refusing socket replacement with mismatched certificate")
                socket.closeSafe()
                return
            }
            link.reset(socket, deviceInfo)
            onDeviceInfoUpdated(deviceInfo)
        }
    }

    @Synchronized
    private fun setupUdpListener() {
        if (udpServer != null) return
        var newUdpServer: DatagramSocket? = null
        try {
            newUdpServer = DatagramSocket(null)
            newUdpServer.reuseAddress = true
            newUdpServer.broadcast = true
            newUdpServer.bind(InetSocketAddress(UDP_PORT))
            udpServer = newUdpServer
        } catch (e: SocketException) {
            Log.e(TAG, "Error binding UDP server", e)
            newUdpServer?.closeSafe()
            return
        }
        ThreadHelper.runOnNewThread {
            while (!isStopped) {
                try {
                    val packet = DatagramPacket(ByteArray(MAX_UDP_PACKET_SIZE), MAX_UDP_PACKET_SIZE)
                    newUdpServer.receive(packet)
                    ThreadHelper.runOnNewThread {
                        try {
                            udpPacketReceived(packet)
                        } catch (e: Exception) {
                            Log.e(TAG, "Unhandled exception receiving UDP packet", e)
                        }
                    }
                } catch (e: IOException) {
                    if (!isStopped) {
                        Log.e(TAG, "UDP receive exception", e)
                    }
                }
            }
        }
    }

    @Synchronized
    private fun setupTcpListener() {
        if (tcpServer != null) return
        val newTcpServer = try {
            openServerSocketOnFreePort(MIN_PORT)
        } catch (e: IOException) {
            Log.e(TAG, "Error opening TCP server", e)
            return
        }
        tcpServer = newTcpServer
        ThreadHelper.runOnNewThread {
            while (!isStopped) {
                try {
                    val socket = newTcpServer.accept()
                    configureSocket(socket)
                    ThreadHelper.runOnNewThread {
                        try {
                            tcpPacketReceived(socket)
                        } catch (e: Exception) {
                            socket.closeSafe()
                            Log.e(TAG, "Exception receiving TCP connection", e)
                        }
                    }
                } catch (e: Exception) {
                    if (!isStopped) {
                        Log.e(TAG, "TCP accept exception", e)
                    }
                }
            }
        }
    }

    fun hasLocalNetworkPermission(): Boolean {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.CINNAMON_BUN ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_LOCAL_NETWORK) == PackageManager.PERMISSION_GRANTED
    }

    private fun broadcastUdpIdentityPacket(network: Network?) {
        if (!hasLocalNetworkPermission()) {
            Log.w(TAG, "Skipping UDP broadcast: missing ACCESS_LOCAL_NETWORK permission")
            return
        }
        ThreadHelper.runOnNewThread {
            val ipList = ArrayList<InetAddress>()
            runCatching { ipList.add(InetAddress.getByName("255.255.255.255")) }
            updateCustomDevicesList()
            ipList.addAll(customDeviceAddresses)
            if (ipList.isNotEmpty()) {
                sendUdpIdentityPacket(ipList, network)
            }
        }
    }

    @WorkerThread
    fun sendUdpIdentityPacket(ipList: List<InetAddress>, network: Network?) {
        val currentTcpServer = tcpServer
        if (currentTcpServer?.isBound != true) return

        val identity = DeviceHelper.getDeviceInfo(context).toIdentityPacket()
        identity["tcpPort"] = currentTcpServer.localPort

        val bytes = try {
            identity.serialize().toByteArray(Charsets.UTF_8)
        } catch (e: SerializationException) {
            Log.e(TAG, "Failed to serialize identity packet", e)
            return
        }

        var socket: DatagramSocket? = null
        try {
            socket = DatagramSocket()
            if (network != null) {
                runCatching { network.bindSocket(socket) }
            }
            socket.reuseAddress = true
            socket.broadcast = true
        } catch (e: SocketException) {
            Log.e(TAG, "Failed to create DatagramSocket", e)
            socket?.closeSafe()
            return
        }

        for (ip in ipList) {
            try {
                socket.send(DatagramPacket(bytes, bytes.size, ip, MIN_PORT))
            } catch (e: IOException) {
                Log.w(TAG, "Sending UDP identity failed for $ip: ${e.message}")
            }
        }
        socket.closeSafe()
    }

    override fun onStart() {
        isStopped = false
        ThreadHelper.runOnNewThread { updateCustomDevicesList() }
        setupUdpListener()
        setupTcpListener()

        synchronized(mdnsDiscovery) {
            mdnsDiscovery.startDiscovering()
            mdnsDiscovery.startAnnouncing()
        }

        broadcastUdpIdentityPacket(null)
    }

    @Synchronized
    override fun onNetworkChange(network: Network?) {
        if (network != null) {
            handleNetworkChange(network)
        } else {
            networkChangeJob?.cancel()
            networkChangeJob = networkChangeScope.launch {
                delay(NETWORK_CHANGE_DEBOUNCE_MS)
                handleNetworkChange(null)
            }
        }
    }

    private fun handleNetworkChange(network: Network?) {
        if (isStopped) return
        setupUdpListener()
        setupTcpListener()
        broadcastUdpIdentityPacket(network)
        synchronized(mdnsDiscovery) {
            mdnsDiscovery.startAnnouncing()
            mdnsDiscovery.stopDiscovering()
            mdnsDiscovery.startDiscovering()
        }
    }

    override fun onStop() {
        isStopped = true
        networkChangeJob?.cancel()
        synchronized(mdnsDiscovery) {
            mdnsDiscovery.stopAnnouncing()
            mdnsDiscovery.stopDiscovering()
        }
        tcpServer?.closeSafe()
        udpServer?.closeSafe()
        tcpServer = null
        udpServer = null
        for (link in visibleDevices.values.toList()) {
            link.disconnect()
        }
        visibleDevices.clear()
    }

    override val name: String = "LanLinkProvider"
    override val priority: Int = 20

    val tcpPort: Int?
        get() = tcpServer?.localPort

    private enum class ConnectionStarted {
        Locally,
        Remotely,
    }

    companion object {
        private const val TAG = "TigerLink/LanProvider"
        private const val CUSTOM_HOSTS_PREFS = "tiger_custom_hosts"
        private const val KEY_HOSTS = "hosts"

        private const val UDP_PORT: Int = 1716
        private const val MIN_PORT: Int = 1716
        private const val MAX_PORT: Int = 1764
        const val PAYLOAD_TRANSFER_MIN_PORT: Int = 1739

        private const val MAX_IDENTITY_PACKET_SIZE: Int = 1024 * 512
        private const val MAX_UDP_PACKET_SIZE: Int = 1024 * 512
        const val MILLIS_DELAY_BETWEEN_CONNECTIONS_TO_SAME_DEVICE: Long = 1000L

        private const val MAX_RATE_LIMIT_ENTRIES: Int = 255
        private const val MAX_UNPAIRED_CONNECTIONS: Int = 42
        private const val NETWORK_CHANGE_DEBOUNCE_MS: Long = 200

        private const val TCP_KEEPIDLE = 4
        private const val TCP_KEEPINTVL = 5
        private const val TCP_KEEPCNT = 6
        private const val TCP_USER_TIMEOUT = 18

        fun enableKeepAlive(socket: Socket) {
            try {
                socket.keepAlive = true
                if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return
                ParcelFileDescriptor.fromSocket(socket).use { pfd ->
                    val fd = pfd.fileDescriptor
                    Os.setsockoptInt(fd, OsConstants.IPPROTO_TCP, TCP_KEEPIDLE, 30)
                    Os.setsockoptInt(fd, OsConstants.IPPROTO_TCP, TCP_KEEPINTVL, 10)
                    Os.setsockoptInt(fd, OsConstants.IPPROTO_TCP, TCP_KEEPCNT, 3)
                    Os.setsockoptInt(fd, OsConstants.IPPROTO_TCP, TCP_USER_TIMEOUT, 60 * 1000)
                }
            } catch (e: Exception) {
                Log.w(TAG, "Failed to configure keepalive: ${e.message}")
            }
        }

        @Throws(IOException::class)
        fun openServerSocketOnFreePort(minPort: Int): ServerSocket {
            var tcpPort = minPort
            while (tcpPort <= MAX_PORT) {
                try {
                    val candidateServer = ServerSocket(tcpPort)
                    Log.i(TAG, "Using TCP port $tcpPort")
                    return candidateServer
                } catch (e: IOException) {
                    if (tcpPort == MAX_PORT) {
                        throw e
                    }
                    tcpPort++
                }
            }
            throw IOException("No free ports between $minPort and $MAX_PORT")
        }
    }
}
