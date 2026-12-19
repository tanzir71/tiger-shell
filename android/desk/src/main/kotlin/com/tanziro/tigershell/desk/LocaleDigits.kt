/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

object LocaleDigits {
    private val BANGLA_DIGITS = charArrayOf('০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯')

    fun localize(text: String, isBangla: Boolean): String {
        if (!isBangla) return text
        val out = StringBuilder(text.length)
        for (c in text) {
            if (c in '0'..'9') {
                out.append(BANGLA_DIGITS[c - '0'])
            } else {
                out.append(c)
            }
        }
        return out.toString()
    }

    fun formatPercent(percent: Int, isBangla: Boolean): String =
        localize("$percent%", isBangla)

    fun formatTimer(totalSeconds: Long, isBangla: Boolean): String {
        val safe = totalSeconds.coerceAtLeast(0L)
        val mins = safe / 60L
        val secs = safe % 60L
        return localize(String.format("%02d:%02d", mins, secs), isBangla)
    }

    fun formatByteSize(bytes: Long, isBangla: Boolean): String {
        if (bytes <= 0L) return if (isBangla) "০ বাইট" else "0 B"
        val kb = 1024.0
        val mb = kb * 1024.0
        val gb = mb * 1024.0
        val raw = when {
            bytes >= gb -> if (isBangla) String.format("%.1f জিবি", bytes / gb) else String.format("%.1f GB", bytes / gb)
            bytes >= mb -> if (isBangla) String.format("%.1f এমবি", bytes / mb) else String.format("%.1f MB", bytes / mb)
            bytes >= kb -> if (isBangla) String.format("%.0f কেবি", bytes / kb) else String.format("%.0f KB", bytes / kb)
            else -> if (isBangla) "$bytes বাইট" else "$bytes B"
        }
        return localize(raw, isBangla)
    }
}
