/*
 * SPDX-FileCopyrightText: 2014 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.backends.
 */
package com.tanziro.tigershell.link.kde.backends

import android.net.Network
import androidx.annotation.WorkerThread
import com.tanziro.tigershell.link.kde.DeviceInfo
import java.util.concurrent.CopyOnWriteArrayList

abstract class BaseLinkProvider {
    interface ConnectionReceiver {
        @WorkerThread
        fun onConnectionReceived(link: BaseLink)

        @WorkerThread
        fun onDeviceInfoUpdated(deviceInfo: DeviceInfo)

        @WorkerThread
        fun onConnectionLost(link: BaseLink)
    }

    private val connectionReceivers = CopyOnWriteArrayList<ConnectionReceiver>()

    fun addConnectionReceiver(cr: ConnectionReceiver) {
        connectionReceivers.add(cr)
    }

    fun removeConnectionReceiver(cr: ConnectionReceiver): Boolean {
        return connectionReceivers.remove(cr)
    }

    @WorkerThread
    protected open fun onConnectionReceived(link: BaseLink) {
        for (cr in connectionReceivers) {
            cr.onConnectionReceived(link)
        }
    }

    @WorkerThread
    open fun onConnectionLost(link: BaseLink) {
        for (cr in connectionReceivers) {
            cr.onConnectionLost(link)
        }
    }

    @WorkerThread
    protected open fun onDeviceInfoUpdated(deviceInfo: DeviceInfo) {
        for (cr in connectionReceivers) {
            cr.onDeviceInfoUpdated(deviceInfo)
        }
    }

    abstract fun onStart()
    abstract fun onStop()
    abstract fun onNetworkChange(network: Network?)
    abstract val name: String
    abstract val priority: Int
}
