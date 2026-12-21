/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

enum class DeskTab {
    TRACKPAD,
    TYPE,
    FILES,
    DESK,
}

enum class TransportKind {
    NONE,
    WIFI,
    BLUETOOTH,
    BOTH,
}

data class DeskStatus(
    val deskId: String? = null,
    val deskName: String? = null,
    val transport: TransportKind = TransportKind.NONE,
    val deskTheme: TigerThemeId? = null,
    val batteryPercent: Int? = null,
    val batteryCharging: Boolean = false,
    val isPaired: Boolean = false,
    val isLocked: Boolean = false,
    val lastSeenTime: String? = null,
    val networkName: String? = null,
    val speedLabel: String? = null,
    val latencyMs: Int? = null,
) {
    val isConnected: Boolean
        get() = transport != TransportKind.NONE && deskId != null
}
