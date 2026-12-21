/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.control

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.os.BatteryManager
import androidx.core.content.getSystemService
import com.tanziro.tigershell.desk.DeskBattery
import com.tanziro.tigershell.desk.DeskCommand
import com.tanziro.tigershell.desk.QuickCommandParser
import com.tanziro.tigershell.desk.TigerThemeId
import com.tanziro.tigershell.link.DeskConnection
import com.tanziro.tigershell.link.DeskFinder
import com.tanziro.tigershell.link.kde.NetworkPacket
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.launch
import java.util.concurrent.ConcurrentHashMap

class DeskControlManager(
    private val context: Context,
    private val deskFinder: DeskFinder,
) {
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private val listeners = ConcurrentHashMap<String, Pair<DeskConnection, Job>>()

    val ringer = FindMyPhoneRinger(context)

    private val _commands = MutableStateFlow<List<DeskCommand>>(emptyList())
    val commands: StateFlow<List<DeskCommand>> = _commands.asStateFlow()

    private val _deskBattery = MutableStateFlow<DeskBattery?>(null)
    val deskBattery: StateFlow<DeskBattery?> = _deskBattery.asStateFlow()

    private val _deskTheme = MutableStateFlow<TigerThemeId?>(null)
    val deskTheme: StateFlow<TigerThemeId?> = _deskTheme.asStateFlow()

    private val _deskLocked = MutableStateFlow(false)
    val deskLocked: StateFlow<Boolean> = _deskLocked.asStateFlow()

    @Volatile
    private var lastClipboardTimestampMs: Long = 0L

    @Volatile
    var clipboardEnabledProvider: (String) -> Boolean = { true }

    init {
        observeConnections()
    }

    private fun observeConnections() {
        scope.launch {
            deskFinder.desks.collectLatest { list ->
                val active = list.firstOrNull { it.isPaired && it.isReachable }
                if (active == null) {
                    _commands.value = emptyList()
                    _deskBattery.value = null
                    _deskLocked.value = false
                    return@collectLatest
                }
                for (desk in list) {
                    if (desk.isPaired && desk.isReachable) {
                        val conn = deskFinder.connectionFor(desk.deviceId) ?: continue
                        attach(conn)
                    }
                }
            }
        }
    }

    private fun attach(conn: DeskConnection) {
        val existing = listeners[conn.deviceId]
        if (existing != null && existing.first === conn && existing.second.isActive) return
        existing?.second?.cancel()
        requestCommandList(conn)
        sendPhoneBattery(conn)

        val job = scope.launch {
            conn.packets.collect { np ->
                when (np.type) {
                    PACKET_RUNCOMMAND -> {
                        val raw = np.getString("commandList", "")
                        _commands.value = QuickCommandParser.parseCommandList(raw)
                    }
                    PACKET_BATTERY -> {
                        val charge = np.getInt("currentCharge", -1)
                        if (charge in 0..100) {
                            _deskBattery.value = DeskBattery(
                                percent = charge,
                                isCharging = np.getBoolean("isCharging", false),
                                lowThreshold = np.getInt("thresholdEvent", 0) == 1,
                            )
                        }
                    }
                    PACKET_FINDMYPHONE -> {
                        ringer.startRinging()
                    }
                    PACKET_CLIPBOARD -> {
                        if (clipboardEnabledProvider(conn.deviceId)) {
                            val content = np.getStringOrNull("content")
                            if (content != null) {
                                applyClipboardFromDesk(content, System.currentTimeMillis())
                            }
                        }
                    }
                    PACKET_CLIPBOARD_CONNECT -> {
                        if (clipboardEnabledProvider(conn.deviceId)) {
                            val ts = np.getLong("timestamp", 0L)
                            val content = np.getStringOrNull("content")
                            if (content != null && ts > 0L && ts > lastClipboardTimestampMs) {
                                applyClipboardFromDesk(content, ts)
                            }
                        }
                    }
                    PACKET_PING -> {
                        // Optional theme or lock hint carried by Tiger Shell desk ping/status
                        val msg = np.getStringOrNull("message") ?: ""
                        when {
                            msg.startsWith("theme:", ignoreCase = true) -> {
                                _deskTheme.value = TigerThemeId.fromId(msg.substringAfter(':').trim())
                            }
                            msg.equals("locked:true", ignoreCase = true) -> {
                                _deskLocked.value = true
                            }
                            msg.equals("locked:false", ignoreCase = true) -> {
                                _deskLocked.value = false
                            }
                        }
                    }
                    PACKET_KEYBOARD_STATE -> {
                        if (np.has("state")) {
                            _deskLocked.value = !np.getBoolean("state", true)
                        }
                    }
                }
            }
        }
        listeners[conn.deviceId] = conn to job
    }

    fun requestCommandList(conn: DeskConnection? = deskFinder.activeConnection()) {
        val target = conn ?: return
        val np = NetworkPacket(PACKET_RUNCOMMAND_REQUEST)
        np["requestCommandList"] = true
        target.send(np)
    }

    /**
     * Triggers a desk-advertised command strictly by its opaque key.
     * The phone never composes or transmits a command line.
     */
    fun runCommand(key: String) {
        val conn = deskFinder.activeConnection() ?: return
        val np = NetworkPacket(PACKET_RUNCOMMAND_REQUEST)
        np["key"] = key
        conn.send(np)
    }

    fun stopRinging() {
        ringer.stopRinging()
    }

    fun sendPhoneBattery(conn: DeskConnection? = deskFinder.activeConnection()) {
        val target = conn ?: return
        val bm = context.getSystemService<BatteryManager>() ?: return
        val level = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        if (level !in 0..100) return
        val np = NetworkPacket(PACKET_BATTERY)
        np["currentCharge"] = level
        np["isCharging"] = bm.isCharging
        np["thresholdEvent"] = if (level <= 15 && !bm.isCharging) 1 else 0
        target.send(np)
    }

    private fun applyClipboardFromDesk(content: String, timestampMs: Long) {
        lastClipboardTimestampMs = timestampMs
        val cm = context.getSystemService<ClipboardManager>() ?: return
        val r = runCatching {
            cm.setPrimaryClip(ClipData.newPlainText("Tiger Shell", content))
        }
        if (r.isFailure) return
    }

    companion object {
        const val PACKET_RUNCOMMAND = "kdeconnect.runcommand"
        const val PACKET_RUNCOMMAND_REQUEST = "kdeconnect.runcommand.request"
        const val PACKET_BATTERY = "kdeconnect.battery"
        const val PACKET_FINDMYPHONE = "kdeconnect.findmyphone.request"
        const val PACKET_CLIPBOARD = "kdeconnect.clipboard"
        const val PACKET_CLIPBOARD_CONNECT = "kdeconnect.clipboard.connect"
        const val PACKET_PING = "kdeconnect.ping"
        const val PACKET_KEYBOARD_STATE = "kdeconnect.mousepad.keyboardstate"
    }
}
