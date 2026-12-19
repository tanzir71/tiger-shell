/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

/**
 * Keeps the last ten sent strings in memory only. Nothing is written to disk unless pinned.
 */
object TypingHistory {
    const val MAX_RECENT = 10

    fun recordRecent(current: List<String>, text: String): List<String> {
        val cleaned = text.trimEnd('\r')
        if (cleaned.isEmpty()) return current
        return (listOf(cleaned) + current.filterNot { it == cleaned }).take(MAX_RECENT)
    }

    fun togglePinned(currentPinned: List<String>, text: String): List<String> {
        return if (text in currentPinned) {
            currentPinned.filterNot { it == text }
        } else {
            (listOf(text) + currentPinned).take(20)
        }
    }
}
