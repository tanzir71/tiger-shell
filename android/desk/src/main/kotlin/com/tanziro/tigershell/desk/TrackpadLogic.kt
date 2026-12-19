/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import kotlin.math.hypot
import kotlin.math.ln

data class TrackpadSettings(
    val speed: Float = 1.0f,
    val naturalScroll: Boolean = true,
    val tapToClick: Boolean = true,
    val volumeKeysClick: Boolean = false,
)

/**
 * Computes pointer displacement with gentle speed-dependent acceleration.
 */
object PointerAccelerator {
    fun scale(dxPx: Float, dyPx: Float, dtMs: Long, speedSetting: Float): Pair<Float, Float> {
        val dtSec = (dtMs.coerceIn(1L, 100L)) / 1000f
        val dist = hypot(dxPx.toDouble(), dyPx.toDouble()).toFloat()
        val velocity = dist / dtSec
        val accel = 1f + 0.35f * ln(1f + velocity / 600f)
        val factor = (speedSetting.coerceIn(0.4f, 2.5f) * accel).coerceIn(0.3f, 4.5f)
        return (dxPx * factor) to (dyPx * factor)
    }
}

/**
 * Accumulates pointer movement deltas and flushes at most 60 times a second (~16 ms).
 */
class MotionBatcher(private val minIntervalMs: Long = 16L) {
    private var accDx = 0f
    private var accDy = 0f
    private var lastFlushMs = 0L

    fun add(dx: Float, dy: Float, nowMs: Long): Pair<Float, Float>? {
        accDx += dx
        accDy += dy
        if (nowMs - lastFlushMs >= minIntervalMs && (accDx != 0f || accDy != 0f)) {
            return flush(nowMs)
        }
        return null
    }

    fun flush(nowMs: Long): Pair<Float, Float>? {
        if (accDx == 0f && accDy == 0f) return null
        val out = accDx to accDy
        accDx = 0f
        accDy = 0f
        lastFlushMs = nowMs
        return out
    }

    fun reset() {
        accDx = 0f
        accDy = 0f
        lastFlushMs = 0L
    }
}

/**
 * Special key codes defined by PROTOCOL.md for kdeconnect.mousepad.request.
 */
object SpecialKeys {
    const val BACKSPACE = 1
    const val TAB = 2
    const val LEFT = 4
    const val UP = 5
    const val RIGHT = 6
    const val DOWN = 7
    const val PAGE_UP = 8
    const val PAGE_DOWN = 9
    const val HOME = 10
    const val END = 11
    const val ENTER = 12
    const val DELETE = 13
    const val ESCAPE = 14
    const val PRINT_SCREEN = 15
    const val SCROLL_LOCK = 16
    const val F1 = 21
    const val F2 = 22
    const val F3 = 23
    const val F4 = 24
    const val F5 = 25
    const val F6 = 26
    const val F7 = 27
    const val F8 = 28
    const val F9 = 29
    const val F10 = 30
    const val F11 = 31
    const val F12 = 32
}
