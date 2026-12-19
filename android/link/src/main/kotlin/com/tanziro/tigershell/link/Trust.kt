/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import android.content.Context
import com.tanziro.tigershell.link.kde.DeviceInfo
import com.tanziro.tigershell.link.kde.DeviceType
import com.tanziro.tigershell.link.kde.helpers.TrustedDevices
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class PairedDesk(
    val deviceId: String,
    val name: String,
    val deviceType: DeviceType,
    val protocolVersion: Int,
)

class Trust(private val context: Context) {
    private val _pairedDesks = MutableStateFlow(loadAll())
    val pairedDesks: StateFlow<List<PairedDesk>> = _pairedDesks.asStateFlow()

    fun isPaired(deviceId: String): Boolean = TrustedDevices.isTrustedDevice(context, deviceId)

    fun trust(info: DeviceInfo) {
        info.saveInSettings(context)
        TrustedDevices.addTrustedDevice(context, info.id)
        refresh()
    }

    fun forget(deviceId: String) {
        TrustedDevices.removeTrustedDevice(context, deviceId)
        refresh()
    }

    fun loadDeviceInfo(deviceId: String): DeviceInfo? {
        if (!isPaired(deviceId)) return null
        return runCatching { DeviceInfo.loadFromSettings(context, deviceId) }.getOrNull()
    }

    fun refresh() {
        _pairedDesks.value = loadAll()
    }

    private fun loadAll(): List<PairedDesk> {
        return TrustedDevices.getAllTrustedDevices(context).mapNotNull { id ->
            runCatching { DeviceInfo.loadFromSettings(context, id) }.getOrNull()?.let { info ->
                PairedDesk(
                    deviceId = info.id,
                    name = info.name,
                    deviceType = info.type,
                    protocolVersion = info.protocolVersion,
                )
            }
        }
    }
}
