/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.util.Log
import androidx.core.content.getSystemService
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.backends.BaseLink
import com.tanziro.tigershell.link.kde.backends.BaseLinkProvider
import com.tanziro.tigershell.link.kde.backends.bluetooth.BluetoothLinkProvider
import com.tanziro.tigershell.link.kde.backends.lan.LanLinkProvider
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper
import com.tanziro.tigershell.link.kde.helpers.security.RsaHelper
import com.tanziro.tigershell.link.kde.helpers.security.SslHelper
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.concurrent.ConcurrentHashMap

class DeskFinder(private val context: Context) {
    val trust: Trust = Trust(context)

    private val providers = mutableListOf<BaseLinkProvider>()
    private val lanProvider: LanLinkProvider
    private val bluetoothProvider: BluetoothLinkProvider

    private val connectionsMap = ConcurrentHashMap<String, DeskConnection>()

    private val _desks = MutableStateFlow<List<DeskConnectionState>>(emptyList())
    val desks: StateFlow<List<DeskConnectionState>> = _desks.asStateFlow()

    private val _activeDeskId = MutableStateFlow<String?>(null)
    val activeDeskId: StateFlow<String?> = _activeDeskId.asStateFlow()

    val deskIsWifiOnly: StateFlow<Boolean>
        get() = bluetoothProvider.serviceNotFoundOnDesk

    @Volatile
    private var started = false

    private val connectivityManager: ConnectivityManager? = context.getSystemService()
    private var networkCallback: ConnectivityManager.NetworkCallback? = null

    private val receiver = object : BaseLinkProvider.ConnectionReceiver {
        override fun onConnectionReceived(link: BaseLink) {
            val conn = connectionsMap.computeIfAbsent(link.deviceId) {
                DeskConnection(context, link.deviceInfo, trust) { publishDesks() }
            }
            conn.addLink(link)
            autoSelectIfPaired(conn)
            publishDesks()
        }

        override fun onDeviceInfoUpdated(deviceInfo: DeviceInfo) {
            connectionsMap[deviceInfo.id]?.updateDeviceInfo(deviceInfo)
            publishDesks()
        }

        override fun onConnectionLost(link: BaseLink) {
            val conn = connectionsMap[link.deviceId] ?: return
            conn.removeLink(link)
            if (!conn.isReachable && !trust.isPaired(conn.deviceId)) {
                connectionsMap.remove(conn.deviceId)
            }
            publishDesks()
        }
    }

    init {
        DeviceHelper.initializeDeviceId(context)
        RsaHelper.initialiseRsaKeys(context)
        SslHelper.initialiseCertificate(context)

        for (paired in trust.pairedDesks.value) {
            val info = trust.loadDeviceInfo(paired.deviceId) ?: continue
            connectionsMap[info.id] = DeskConnection(context, info, trust) { publishDesks() }
        }

        lanProvider = LanLinkProvider(context)
        bluetoothProvider = BluetoothLinkProvider(context)
        registerProvider(lanProvider)
        registerProvider(bluetoothProvider)
        publishDesks()
    }

    fun registerProvider(provider: BaseLinkProvider) {
        if (providers.contains(provider)) return
        provider.addConnectionReceiver(receiver)
        providers.add(provider)
        if (started) {
            provider.onStart()
        }
    }

    @Synchronized
    fun start() {
        if (started) {
            refresh()
            return
        }
        started = true
        for (provider in providers) {
            runCatching { provider.onStart() }
                .onFailure { Log.e(TAG, "Failed starting ${provider.name}", it) }
        }
        registerNetworkCallback()
        publishDesks()
    }

    @Synchronized
    fun stop() {
        if (!started) return
        started = false
        unregisterNetworkCallback()
        for (provider in providers) {
            runCatching { provider.onStop() }
                .onFailure { Log.e(TAG, "Failed stopping ${provider.name}", it) }
        }
        publishDesks()
    }

    fun refresh(network: Network? = null) {
        if (!started) {
            start()
            return
        }
        for (provider in providers) {
            runCatching { provider.onNetworkChange(network) }
                .onFailure { Log.e(TAG, "Refresh failed for ${provider.name}", it) }
        }
    }

    fun connectByAddress(host: String) {
        lanProvider.addCustomHost(host)
    }

    fun connectionFor(deviceId: String): DeskConnection? = connectionsMap[deviceId]

    fun activeConnection(): DeskConnection? {
        val chosen = _activeDeskId.value?.let { connectionsMap[it] }
        if (chosen != null && chosen.state.value.isPaired && chosen.isReachable) {
            return chosen
        }
        val firstReachablePaired = connectionsMap.values.firstOrNull {
            it.state.value.isPaired && it.isReachable
        }
        if (firstReachablePaired != null) {
            _activeDeskId.value = firstReachablePaired.deviceId
            return firstReachablePaired
        }
        return chosen
    }

    fun selectDesk(deviceId: String) {
        _activeDeskId.value = deviceId
        publishDesks()
    }

    fun forgetDesk(deviceId: String) {
        val conn = connectionsMap[deviceId]
        conn?.unpair()
        trust.forget(deviceId)
        if (conn != null && !conn.isReachable) {
            connectionsMap.remove(deviceId)
        }
        if (_activeDeskId.value == deviceId) {
            _activeDeskId.value = null
        }
        publishDesks()
    }

    fun hasLocalNetworkPermission(): Boolean = LocalNetworkPermission.isGranted(context)
    fun hasBluetoothPermissions(): Boolean = BluetoothPermissions.isGranted(context)

    private fun autoSelectIfPaired(conn: DeskConnection) {
        if (conn.state.value.isPaired && _activeDeskId.value == null) {
            _activeDeskId.value = conn.deviceId
        }
    }

    private fun publishDesks() {
        val sorted = connectionsMap.values
            .map { it.state.value }
            .sortedWith(
                compareByDescending<DeskConnectionState> { it.isPaired && it.isReachable }
                    .thenByDescending { it.isReachable }
                    .thenByDescending { it.isPaired }
                    .thenBy { it.name.lowercase() },
            )
        _desks.value = sorted
    }

    private fun registerNetworkCallback() {
        val cm = connectivityManager ?: return
        if (networkCallback != null) return
        val cb = object : ConnectivityManager.NetworkCallback() {
            override fun onAvailable(network: Network) {
                lanProvider.onNetworkChange(network)
            }

            override fun onLost(network: Network) {
                lanProvider.onNetworkChange(null)
            }
        }
        val req = NetworkRequest.Builder()
            .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
            .addTransportType(NetworkCapabilities.TRANSPORT_ETHERNET)
            .build()
        runCatching {
            cm.registerNetworkCallback(req, cb)
            networkCallback = cb
        }.onFailure { Log.w(TAG, "Could not register NetworkCallback", it) }
    }

    private fun unregisterNetworkCallback() {
        val cb = networkCallback ?: return
        networkCallback = null
        val ignored = runCatching { connectivityManager?.unregisterNetworkCallback(cb) }
        ignored.exceptionOrNull()?.let { Log.d(TAG, "Unregister callback: ${it.message}") }
    }

    companion object {
        private const val TAG = "TigerLink/DeskFinder"
    }
}
