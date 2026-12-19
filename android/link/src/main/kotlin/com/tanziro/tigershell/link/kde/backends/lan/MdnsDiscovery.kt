/*
 * SPDX-FileCopyrightText: 2023 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: removed KDE TrustedNetworkHelper dependency and repackaged.
 */
package com.tanziro.tigershell.link.kde.backends.lan

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager.PERMISSION_GRANTED
import android.net.nsd.NsdManager
import android.net.nsd.NsdManager.DiscoveryListener
import android.net.nsd.NsdManager.RegistrationListener
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import android.net.wifi.WifiManager.MulticastLock
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.util.Log
import androidx.core.content.ContextCompat
import androidx.core.content.getSystemService
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper.deviceType
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper.getDeviceId
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper.getDeviceName
import com.tanziro.tigershell.link.kde.helpers.isPrivateAddress
import com.tanziro.tigershell.link.kde.helpers.normalizedMappedIpv4Address
import java.net.Inet4Address
import java.net.InetAddress

class MdnsDiscovery(
    private val context: Context,
    private val lanLinkProvider: LanLinkProvider,
) {
    private val mNsdManager: NsdManager = context.getSystemService<NsdManager>()!!
    private var registrationListener: RegistrationListener? = null
    private var discoveryListener: DiscoveryListener? = null
    private val multicastLock: MulticastLock
    private val mNsdResolveQueue: NsdResolveQueue = NsdResolveQueue(mNsdManager)

    init {
        val wifiManager = context.getSystemService<WifiManager>()!!
        multicastLock = wifiManager.createMulticastLock("tigerShellMdnsMulticastLock")
    }

    private val handler = Handler(Looper.getMainLooper())
    private val stopDiscoveryRunnable = Runnable {
        synchronized(this@MdnsDiscovery) {
            Log.d(TAG, "mDNS discovery window timed out, releasing MulticastLock")
            stopDiscovering()
        }
    }

    private fun hasLocalNetworkPermission(): Boolean {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.CINNAMON_BUN ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_LOCAL_NETWORK) == PERMISSION_GRANTED
    }

    @Synchronized
    fun startDiscovering() {
        if (!hasLocalNetworkPermission()) {
            Log.w(TAG, "Will not mDNS discover, missing ACCESS_LOCAL_NETWORK permission")
            return
        }
        if (discoveryListener == null) {
            val listener = createDiscoveryListener()
            multicastLock.acquire()
            discoveryListener = listener
            handler.postDelayed(stopDiscoveryRunnable, DISCOVERY_TIMEOUT_MILLIS)
            try {
                mNsdManager.discoverServices(SERVICE_TYPE, NsdManager.PROTOCOL_DNS_SD, listener)
            } catch (e: RuntimeException) {
                clearDiscovery(listener)
                throw e
            }
        }
    }

    @Synchronized
    fun stopDiscovering() {
        handler.removeCallbacks(stopDiscoveryRunnable)
        if (discoveryListener != null) {
            try {
                mNsdManager.stopServiceDiscovery(discoveryListener)
            } catch (_: IllegalArgumentException) {
            } finally {
                clearDiscovery(discoveryListener)
            }
        }
    }

    private fun clearDiscovery(listener: DiscoveryListener?) {
        if (listener == null || discoveryListener !== listener) return
        handler.removeCallbacks(stopDiscoveryRunnable)
        discoveryListener = null
        if (multicastLock.isHeld) {
            multicastLock.release()
        }
    }

    @Synchronized
    fun startAnnouncing() {
        if (!hasLocalNetworkPermission()) {
            Log.w(TAG, "Will not mDNS announce, missing ACCESS_LOCAL_NETWORK permission")
            return
        }
        if (registrationListener == null) {
            val serviceInfo = try {
                createNsdServiceInfo()
            } catch (e: Exception) {
                Log.w(TAG, "Couldn't start announcing via mDNS: ${e.message}")
                return
            }
            registrationListener = createRegistrationListener()
            mNsdManager.registerService(serviceInfo, NsdManager.PROTOCOL_DNS_SD, registrationListener)
        }
    }

    @Synchronized
    fun stopAnnouncing() {
        if (registrationListener != null) {
            try {
                mNsdManager.unregisterService(registrationListener)
            } catch (_: IllegalArgumentException) {
            }
            registrationListener = null
        }
    }

    private fun createRegistrationListener() = object : RegistrationListener {
        override fun onServiceRegistered(serviceInfo: NsdServiceInfo) {
            Log.i(TAG, "Registered ${serviceInfo.serviceName}")
        }

        override fun onRegistrationFailed(serviceInfo: NsdServiceInfo?, errorCode: Int) {
            Log.e(TAG, "Registration failed with: $errorCode")
            synchronized(this@MdnsDiscovery) {
                if (registrationListener === this) {
                    registrationListener = null
                }
            }
        }

        override fun onServiceUnregistered(serviceInfo: NsdServiceInfo?) {
            Log.d(TAG, "Service unregistered: $serviceInfo")
        }

        override fun onUnregistrationFailed(serviceInfo: NsdServiceInfo?, errorCode: Int) {
            Log.e(TAG, "Unregister of $serviceInfo failed with: $errorCode")
        }
    }

    @Throws(IllegalAccessException::class, IllegalStateException::class)
    private fun createNsdServiceInfo(): NsdServiceInfo {
        val serviceInfo = NsdServiceInfo()
        val deviceId = getDeviceId(context)
        serviceInfo.serviceName = deviceId
        serviceInfo.serviceType = SERVICE_TYPE
        serviceInfo.port = lanLinkProvider.tcpPort ?: throw IllegalStateException("tcpPort is null")

        serviceInfo.setAttribute("id", deviceId)
        serviceInfo.setAttribute("name", getDeviceName(context))
        serviceInfo.setAttribute("type", deviceType.toString())
        serviceInfo.setAttribute("protocol", DeviceHelper.PROTOCOL_VERSION.toString())
        return serviceInfo
    }

    private fun createDiscoveryListener() = object : DiscoveryListener {
        val myId: String = getDeviceId(context)

        override fun onDiscoveryStarted(serviceType: String?) {
            Log.i(TAG, "Service discovery started: $serviceType")
        }

        override fun onServiceFound(serviceInfo: NsdServiceInfo) {
            val deviceId = serviceInfo.serviceName
            if (myId == deviceId) return
            if (lanLinkProvider.hasDevice(deviceId)) return
            mNsdResolveQueue.resolveOrEnqueue(serviceInfo, createResolveListener())
        }

        override fun onServiceLost(serviceInfo: NsdServiceInfo?) {
            Log.d(TAG, "Service lost: $serviceInfo")
        }

        override fun onDiscoveryStopped(serviceType: String?) {
            synchronized(this@MdnsDiscovery) {
                clearDiscovery(this)
            }
        }

        override fun onStartDiscoveryFailed(serviceType: String?, errorCode: Int) {
            Log.e(TAG, "mDNS discovery start failed: $errorCode")
            synchronized(this@MdnsDiscovery) {
                clearDiscovery(this)
            }
        }

        override fun onStopDiscoveryFailed(serviceType: String?, errorCode: Int) {
            Log.e(TAG, "mDNS discovery stop failed: $errorCode")
        }
    }

    @Suppress("DEPRECATION")
    private fun createResolveListener() = object : NsdManager.ResolveListener {
        override fun onResolveFailed(serviceInfo: NsdServiceInfo?, errorCode: Int) {
            Log.w(TAG, "mDNS error $errorCode resolving service: $serviceInfo")
        }

        override fun onServiceResolved(serviceInfo: NsdServiceInfo) {
            val remoteAddress = pickAddress(serviceInfo)
            val network = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) serviceInfo.network else null
            lanLinkProvider.sendUdpIdentityPacket(listOf(remoteAddress), network)
        }

        private fun pickAddress(serviceInfo: NsdServiceInfo): InetAddress {
            val addresses = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                serviceInfo.hostAddresses.map { it.normalizedMappedIpv4Address() }
            } else {
                emptyList()
            }
            return addresses.firstOrNull { it is Inet4Address && isPrivateAddress(it) }
                ?: addresses.firstOrNull { isPrivateAddress(it) }
                ?: serviceInfo.host.normalizedMappedIpv4Address()
        }
    }

    companion object {
        private const val TAG: String = "TigerLink/Mdns"
        private const val SERVICE_TYPE: String = "_kdeconnect._udp"
        private const val DISCOVERY_TIMEOUT_MILLIS: Long = 30_000L
    }
}
