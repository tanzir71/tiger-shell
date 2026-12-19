/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import kotlinx.serialization.Serializable

/**
 * Per-desk feature permissions. Off means off in both directions.
 */
@Serializable
data class DeskFeatureFlags(
    val trackpadAndTyping: Boolean = true,
    val clipboard: Boolean = true,
    val files: Boolean = true,
    val notices: Boolean = true,
    val microphone: Boolean = true,
)
