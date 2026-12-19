/*
 * SPDX-FileCopyrightText: 2023 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.helpers.
 */
package com.tanziro.tigershell.link.kde.helpers

import java.net.Inet4Address
import java.net.Inet6Address
import java.net.InetAddress
import java.net.NetworkInterface
import java.net.SocketException

fun InetAddress.normalizedMappedIpv4Address(): InetAddress {
    if (this !is Inet6Address) {
        return this
    }
    val bytes = address
    if (bytes.size != 16 || bytes.sliceArray(0..9).any { it != 0.toByte() } || bytes[10] != 0xff.toByte() || bytes[11] != 0xff.toByte()) {
        return this
    }
    return InetAddress.getByAddress(bytes.copyOfRange(12, 16))
}

fun getLocalIpAddress(): InetAddress? {
    var ip6: InetAddress? = null
    try {
        for (intf in NetworkInterface.getNetworkInterfaces()) {
            if ("rmnet" in intf.displayName) {
                continue
            }
            for (inetAddress in intf.inetAddresses.iterator()) {
                if (!inetAddress.isLoopbackAddress) {
                    ip6 = if (inetAddress is Inet4Address) {
                        return inetAddress
                    } else {
                        inetAddress
                    }
                }
            }
        }
    } catch (_: SocketException) {
    }
    return ip6
}

val InetAddress.isCGNAT: Boolean
    get() {
        if (this !is Inet4Address) {
            return false
        }
        val bytes = this.address
        val firstOctet = bytes[0].toInt() and 0xFF
        val secondOctet = bytes[1].toInt() and 0xFF
        return firstOctet == 100 && (secondOctet and 0xC0) == 0x40
    }

val InetAddress.isUniqueLocal: Boolean
    get() {
        if (this !is Inet6Address) {
            return false
        }
        val bytes = this.address
        val firstOctet = bytes[0].toInt() and 0xFF
        return (firstOctet and 0xfe) == 0xfc
    }

fun isPrivateAddress(address: InetAddress): Boolean {
    return address.isLoopbackAddress ||
        address.isSiteLocalAddress ||
        address.isLinkLocalAddress ||
        address.isCGNAT ||
        address.isUniqueLocal
}
