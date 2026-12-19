/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import com.tanziro.tigershell.desk.TransportKind

/**
 * Shared link-layer state types used by the app shell and implemented in A1-02 / A1-04.
 */
enum class LinkPhase {
    DISCONNECTED,
    SEARCHING,
    PAIRING,
    CONNECTED,
}

data class ReachableDesk(
    val deviceId: String,
    val name: String,
    val deviceType: String,
    val protocolVersion: Int,
    val transport: TransportKind,
    val isPaired: Boolean,
)
