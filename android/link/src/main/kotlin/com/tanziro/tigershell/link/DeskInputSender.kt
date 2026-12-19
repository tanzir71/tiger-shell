/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import com.tanziro.tigershell.desk.SpecialKeys
import com.tanziro.tigershell.link.kde.NetworkPacket
import kotlinx.coroutines.delay

/**
 * Sends touchpad, keyboard, and finished-text packets over a DeskConnection per PROTOCOL.md.
 */
class DeskInputSender(
    private val connectionProvider: () -> DeskConnection?,
) {
    fun move(dx: Float, dy: Float) {
        val conn = connectionProvider() ?: return
        val np = NetworkPacket(PACKET_MOUSEPAD_REQUEST)
        np["dx"] = dx.toDouble()
        np["dy"] = dy.toDouble()
        conn.send(np)
    }

    fun scroll(dx: Float, dy: Float) {
        val conn = connectionProvider() ?: return
        val np = NetworkPacket(PACKET_MOUSEPAD_REQUEST)
        np["dx"] = dx.toDouble()
        np["dy"] = dy.toDouble()
        np["scroll"] = true
        conn.send(np)
    }

    fun singleClick() = sendFlag("singleclick")
    fun doubleClick() = sendFlag("doubleclick")
    fun rightClick() = sendFlag("rightclick")
    fun middleClick() = sendFlag("middleclick")
    fun singleHold() = sendFlag("singlehold")
    fun singleRelease() = sendFlag("singlerelease")

    private fun sendFlag(flag: String) {
        val conn = connectionProvider() ?: return
        val np = NetworkPacket(PACKET_MOUSEPAD_REQUEST)
        np[flag] = true
        conn.send(np)
    }

    fun sendKey(
        key: String? = null,
        specialKey: Int? = null,
        ctrl: Boolean = false,
        alt: Boolean = false,
        shift: Boolean = false,
        superKey: Boolean = false,
    ) {
        val conn = connectionProvider() ?: return
        val np = NetworkPacket(PACKET_MOUSEPAD_REQUEST)
        if (key != null) np["key"] = key
        if (specialKey != null) np["specialKey"] = specialKey
        if (ctrl) np["ctrl"] = true
        if (alt) np["alt"] = true
        if (shift) np["shift"] = true
        if (superKey) np["super"] = true
        conn.send(np)
    }

    /**
     * PROTOCOL.md "Finished text":
     * 1. kdeconnect.clipboard with the text
     * 2. wait 120 ms
     * 3. kdeconnect.mousepad.request with key "v", ctrl: true (plus shift: true for terminal)
     * Single Latin character goes directly as a key.
     */
    suspend fun sendFinishedText(
        text: String,
        forTerminal: Boolean,
        pressEnter: Boolean,
    ): Boolean {
        val conn = connectionProvider() ?: return false
        if (text.isEmpty()) return false

        if (text.length == 1 && text[0].code in 0x20..0x7E) {
            sendKey(key = text)
        } else {
            val clip = NetworkPacket(PACKET_CLIPBOARD)
            clip["content"] = text
            conn.send(clip)
            delay(120L)
            sendKey(key = "v", ctrl = true, shift = forTerminal)
        }

        if (pressEnter) {
            delay(40L)
            sendKey(specialKey = SpecialKeys.ENTER)
        }
        return true
    }

    fun sendClipboard(content: String) {
        val conn = connectionProvider() ?: return
        val np = NetworkPacket(PACKET_CLIPBOARD)
        np["content"] = content
        conn.send(np)
    }

    companion object {
        const val PACKET_MOUSEPAD_REQUEST = "kdeconnect.mousepad.request"
        const val PACKET_CLIPBOARD = "kdeconnect.clipboard"
    }
}
