/*
 * SPDX-FileCopyrightText: 2014 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: replaced Device.SendPacketStatusCallback with SendPacketCallback.
 */
package com.tanziro.tigershell.link.kde.backends

import android.content.Context
import androidx.annotation.WorkerThread
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.link.kde.SendPacketCallback
import java.io.IOException
import java.util.concurrent.CopyOnWriteArrayList

abstract class BaseLink(
    protected val context: Context,
    val linkProvider: BaseLinkProvider,
) {
    fun interface PacketReceiver {
        fun onPacketReceived(np: NetworkPacket)
    }

    private val receivers = CopyOnWriteArrayList<PacketReceiver>()

    abstract val name: String

    abstract val deviceInfo: DeviceInfo

    val deviceId: String
        get() = this.deviceInfo.id

    fun addPacketReceiver(pr: PacketReceiver) {
        receivers.add(pr)
    }

    fun removePacketReceiver(pr: PacketReceiver) {
        receivers.remove(pr)
    }

    fun packetReceived(np: NetworkPacket) {
        for (pr in receivers) {
            pr.onPacketReceived(np)
        }
    }

    open fun disconnect() {
        linkProvider.onConnectionLost(this)
    }

    @WorkerThread
    @Throws(IOException::class)
    abstract fun sendPacket(
        np: NetworkPacket,
        callback: SendPacketCallback,
        sendPayloadFromSameThread: Boolean,
    ): Boolean
}
