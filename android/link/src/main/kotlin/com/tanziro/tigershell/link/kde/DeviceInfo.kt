/*
 * SPDX-FileCopyrightText: 2023 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: removed KDE Connect icon drawable mappings and repackaged.
 */
package com.tanziro.tigershell.link.kde

import android.content.Context
import android.util.Base64
import androidx.core.content.edit
import com.tanziro.tigershell.link.kde.helpers.DeviceHelper
import com.tanziro.tigershell.link.kde.helpers.TrustedDevices
import java.security.cert.Certificate
import java.security.cert.CertificateEncodingException
import java.security.cert.CertificateException

data class DeviceInfo(
    val id: String,
    val certificate: Certificate,
    var name: String,
    var type: DeviceType,
    var protocolVersion: Int = 0,
    var incomingCapabilities: Set<String>? = null,
    var outgoingCapabilities: Set<String>? = null,
) {
    fun saveInSettings(context: Context) {
        try {
            val encodedCertificate = Base64.encodeToString(certificate.encoded, 0)
            TrustedDevices.getDeviceSettings(context, id).edit {
                putString("certificate", encodedCertificate)
                putString("deviceName", name)
                putString("deviceType", type.toString())
                putInt("protocolVersion", protocolVersion)
            }
        } catch (e: CertificateEncodingException) {
            throw RuntimeException(e)
        }
    }

    fun toIdentityPacket(): NetworkPacket =
        NetworkPacket(NetworkPacket.PACKET_TYPE_IDENTITY).also { np ->
            np["deviceId"] = id
            np["deviceName"] = name
            np["protocolVersion"] = protocolVersion
            np["deviceType"] = type.toString()
            np["incomingCapabilities"] = incomingCapabilities ?: emptySet()
            np["outgoingCapabilities"] = outgoingCapabilities ?: emptySet()
        }

    companion object {
        @Throws(CertificateException::class)
        fun loadFromSettings(context: Context, deviceId: String) =
            with(TrustedDevices.getDeviceSettings(context, deviceId)) {
                DeviceInfo(
                    id = deviceId,
                    name = getString("deviceName", "unknown")!!,
                    type = DeviceType.fromString(getString("deviceType", "desktop")!!),
                    certificate = TrustedDevices.getDeviceCertificate(context, deviceId),
                    protocolVersion = getInt("protocolVersion", 0),
                )
            }

        fun loadProtocolVersionFromSettings(context: Context, deviceId: String) =
            with(TrustedDevices.getDeviceSettings(context, deviceId)) {
                getInt("protocolVersion", 0)
            }

        fun fromIdentityPacketAndCert(identityPacket: NetworkPacket, certificate: Certificate) =
            with(identityPacket) {
                DeviceInfo(
                    id = getString("deviceId"),
                    name = DeviceHelper.filterInvalidCharactersFromDeviceNameAndLimitLength(
                        getString("deviceName", "unknown")
                    ),
                    type = DeviceType.fromString(getString("deviceType", "desktop")),
                    certificate = certificate,
                    protocolVersion = getInt("protocolVersion"),
                    incomingCapabilities = getStringSet("incomingCapabilities"),
                    outgoingCapabilities = getStringSet("outgoingCapabilities"),
                )
            }

        fun isValidIdentityPacket(identityPacket: NetworkPacket): Boolean = with(identityPacket) {
            type == NetworkPacket.PACKET_TYPE_IDENTITY &&
                DeviceHelper.filterInvalidCharactersFromDeviceNameAndLimitLength(getString("deviceName", ""))
                    .isNotBlank() &&
                isValidDeviceId(getString("deviceId", ""))
        }

        private val DEVICE_ID_REGEX = "^[a-zA-Z0-9_-]{32,38}$".toRegex()

        fun isValidDeviceId(deviceId: String): Boolean = deviceId.matches(DEVICE_ID_REGEX)
    }
}

enum class DeviceType {
    PHONE,
    TABLET,
    DESKTOP,
    LAPTOP,
    TV;

    override fun toString() = when (this) {
        TABLET -> "tablet"
        PHONE -> "phone"
        TV -> "tv"
        LAPTOP -> "laptop"
        DESKTOP -> "desktop"
    }

    companion object {
        fun fromString(s: String) = when (s) {
            "phone" -> PHONE
            "tablet" -> TABLET
            "tv" -> TV
            "laptop" -> LAPTOP
            else -> DESKTOP
        }
    }
}
