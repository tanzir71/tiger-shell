/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonObject

/**
 * A command advertised by the paired desk.
 * Stores ONLY its opaque key and display name — never the command line.
 */
data class DeskCommand(
    val key: String,
    val name: String,
)

data class DeskBattery(
    val percent: Int,
    val isCharging: Boolean,
    val lowThreshold: Boolean = false,
)

object QuickCommandParser {
    private val json = Json { ignoreUnknownKeys = true }

    fun parseCommandList(rawJson: String): List<DeskCommand> {
        if (rawJson.isBlank()) return emptyList()
        val obj = runCatching { json.parseToJsonElement(rawJson).jsonObject }.getOrNull() ?: return emptyList()
        val out = mutableListOf<DeskCommand>()
        for ((key, value) in obj) {
            val entry = value as? JsonObject ?: continue
            val name = (entry["name"] as? JsonPrimitive)?.content?.trim() ?: continue
            if (name.isNotEmpty()) {
                out.add(DeskCommand(key = key, name = name))
            }
        }
        return out.sortedBy { preferredOrder(it.name) }
    }

    private fun preferredOrder(name: String): Int {
        val lower = name.lowercase()
        return when {
            "lock" in lower -> 0
            "theme" in lower -> 1
            "arrange" in lower -> 2
            "capture" in lower || "screenshot" in lower -> 3
            "ring" in lower -> 4
            else -> 10
        }
    }
}
