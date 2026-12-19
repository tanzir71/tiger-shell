/*
 * SPDX-FileCopyrightText: 2024 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: removed internet device-name download and KDE plugin registry; lists only Tiger Shell capabilities.
 */
package com.tanziro.tigershell.link.kde.helpers

import android.content.Context
import android.content.res.Configuration
import android.content.res.Resources
import android.os.Build
import androidx.core.content.edit
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.DeviceType
import com.tanziro.tigershell.link.kde.helpers.security.SslHelper
import java.util.UUID

object DeviceHelper {
    const val PROTOCOL_VERSION = 8

    private const val PREFS_NAME = "tiger_link_identity"
    private const val KEY_DEVICE_NAME_PREFERENCE = "device_name_preference"
    private const val KEY_DEVICE_ID_PREFERENCE = "device_id_preference"

    private val NAME_INVALID_CHARACTERS_REGEX = "[\"',;:.!?()\\[\\]<>]".toRegex()
    const val MAX_DEVICE_NAME_LENGTH = 32

    /** Packet types Tiger Shell handles from the desk (PROTOCOL.md). */
    val INCOMING_CAPABILITIES: Set<String> = setOf(
        "kdeconnect.mousepad.keyboardstate",
        "kdeconnect.clipboard",
        "kdeconnect.clipboard.connect",
        "kdeconnect.share.request",
        "kdeconnect.share.request.update",
        "kdeconnect.notification",
        "kdeconnect.battery",
        "kdeconnect.findmyphone.request",
        "kdeconnect.runcommand",
        "kdeconnect.ping",
    )

    /** Packet types Tiger Shell sends to the desk (PROTOCOL.md). */
    val OUTGOING_CAPABILITIES: Set<String> = setOf(
        "kdeconnect.mousepad.request",
        "kdeconnect.clipboard",
        "kdeconnect.clipboard.connect",
        "kdeconnect.share.request",
        "kdeconnect.share.request.update",
        "kdeconnect.notification.action",
        "kdeconnect.battery",
        "kdeconnect.runcommand.request",
        "kdeconnect.ping",
    )

    val isTablet: Boolean by lazy {
        val config = Resources.getSystem().configuration
        (config.screenLayout and Configuration.SCREENLAYOUT_SIZE_MASK) >= Configuration.SCREENLAYOUT_SIZE_LARGE
    }

    val isTv: Boolean by lazy {
        val uiMode = Resources.getSystem().configuration.uiMode
        (uiMode and Configuration.UI_MODE_TYPE_MASK) == Configuration.UI_MODE_TYPE_TELEVISION
    }

    val deviceType: DeviceType by lazy {
        when {
            isTv -> DeviceType.TV
            isTablet -> DeviceType.TABLET
            else -> DeviceType.PHONE
        }
    }

    private fun prefs(context: Context) =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    fun getDeviceName(context: Context): String {
        val saved = prefs(context).getString(KEY_DEVICE_NAME_PREFERENCE, null)
        if (!saved.isNullOrBlank()) return saved
        val fallback = filterInvalidCharactersFromDeviceNameAndLimitLength(Build.MODEL)
        return fallback.ifBlank { "Tiger Phone" }
    }

    fun setDeviceName(context: Context, name: String) {
        val filteredName = filterInvalidCharactersFromDeviceNameAndLimitLength(name)
        prefs(context).edit { putString(KEY_DEVICE_NAME_PREFERENCE, filteredName) }
    }

    fun initializeDeviceId(context: Context) {
        val preferences = prefs(context)
        val deviceId = preferences.getString(KEY_DEVICE_ID_PREFERENCE, "")!!
        if (DeviceInfo.isValidDeviceId(deviceId)) {
            return
        }
        val generated = UUID.randomUUID().toString().replace("-", "")
        preferences.edit { putString(KEY_DEVICE_ID_PREFERENCE, generated) }
    }

    fun getDeviceId(context: Context): String {
        val preferences = prefs(context)
        val existing = preferences.getString(KEY_DEVICE_ID_PREFERENCE, null)
        if (existing != null && DeviceInfo.isValidDeviceId(existing)) {
            return existing
        }
        initializeDeviceId(context)
        return preferences.getString(KEY_DEVICE_ID_PREFERENCE, null)!!
    }

    fun getDeviceInfo(context: Context): DeviceInfo {
        return DeviceInfo(
            id = getDeviceId(context),
            certificate = SslHelper.certificate,
            name = getDeviceName(context),
            type = deviceType,
            protocolVersion = PROTOCOL_VERSION,
            incomingCapabilities = INCOMING_CAPABILITIES,
            outgoingCapabilities = OUTGOING_CAPABILITIES,
        )
    }

    fun filterInvalidCharactersFromDeviceNameAndLimitLength(input: String): String =
        filterInvalidCharactersFromDeviceName(input).trim().take(MAX_DEVICE_NAME_LENGTH)

    fun filterInvalidCharactersFromDeviceName(input: String): String =
        input.replace(NAME_INVALID_CHARACTERS_REGEX, "")
}
