/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

data class DeskNotice(
    val id: String,
    val deskId: String,
    val appName: String,
    val title: String,
    val text: String,
    val actions: List<String> = emptyList(),
    val silent: Boolean = false,
    val receivedAtMs: Long = System.currentTimeMillis(),
)
