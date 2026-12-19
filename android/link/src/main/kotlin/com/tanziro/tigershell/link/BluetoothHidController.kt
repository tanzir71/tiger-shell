/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothHidDevice
import android.bluetooth.BluetoothHidDeviceAppSdpSettings
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothProfile
import android.content.Context
import android.util.Log
import androidx.core.content.getSystemService
import com.tanziro.tigershell.desk.HidKeymap
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.util.concurrent.Executors
import kotlin.math.roundToInt

enum class HidState {
    IDLE,
    REGISTERING,
    WAITING_FOR_HOST,
    CONNECTED,
    UNSUPPORTED,
    PERMISSION_NEEDED,
    BLUETOOTH_OFF,
}

data class HidStatus(
    val state: HidState = HidState.IDLE,
    val hostName: String? = null,
    val bondedHosts: List<BluetoothDevice> = emptyList(),
)

/**
 * Turns the phone into a standard Bluetooth combo mouse + keyboard using BluetoothHidDevice
 * so the user can move the pointer and type a disk/login passphrase before the desk link is up.
 */
class BluetoothHidController(private val context: Context) {
    private val adapter: BluetoothAdapter? =
        context.getSystemService<BluetoothManager>()?.adapter

    private val executor = Executors.newSingleThreadExecutor()
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private var proxyTimeoutJob: Job? = null

    @Volatile
    private var hidDevice: BluetoothHidDevice? = null

    @Volatile
    private var connectedHost: BluetoothDevice? = null

    @Volatile
    private var buttonsDown: Int = 0

    private val _status = MutableStateFlow(HidStatus())
    val status: StateFlow<HidStatus> = _status.asStateFlow()

    private val hidCallback = object : BluetoothHidDevice.Callback() {
        @SuppressLint("MissingPermission")
        override fun onAppStatusChanged(pluggedDevice: BluetoothDevice?, registered: Boolean) {
            if (!registered) {
                connectedHost = null
                _status.value = HidStatus(state = HidState.IDLE)
                return
            }
            val bonded = bondedComputerCandidates()
            val connected = hidDevice?.connectedDevices?.firstOrNull()
            if (connected != null) {
                connectedHost = connected
                _status.value = HidStatus(
                    state = HidState.CONNECTED,
                    hostName = connected.name ?: connected.address,
                    bondedHosts = bonded,
                )
            } else {
                _status.value = HidStatus(
                    state = HidState.WAITING_FOR_HOST,
                    bondedHosts = bonded,
                )
            }
        }

        @SuppressLint("MissingPermission")
        override fun onConnectionStateChanged(device: BluetoothDevice?, state: Int) {
            val bonded = bondedComputerCandidates()
            when (state) {
                BluetoothProfile.STATE_CONNECTED -> {
                    connectedHost = device
                    _status.value = HidStatus(
                        state = HidState.CONNECTED,
                        hostName = device?.name ?: device?.address,
                        bondedHosts = bonded,
                    )
                }
                BluetoothProfile.STATE_DISCONNECTED -> {
                    if (connectedHost == device) connectedHost = null
                    _status.value = HidStatus(
                        state = HidState.WAITING_FOR_HOST,
                        bondedHosts = bonded,
                    )
                }
            }
        }
    }

    private val serviceListener = object : BluetoothProfile.ServiceListener {
        @SuppressLint("MissingPermission")
        override fun onServiceConnected(profile: Int, proxy: BluetoothProfile?) {
            if (profile != BluetoothProfile.HID_DEVICE) return
            proxyTimeoutJob?.cancel()
            val device = proxy as? BluetoothHidDevice ?: run {
                _status.value = HidStatus(state = HidState.UNSUPPORTED)
                return
            }
            hidDevice = device
            val sdp = BluetoothHidDeviceAppSdpSettings(
                "Tiger Shell",
                "Tiger Shell trackpad and keyboard",
                "Tiger Shell",
                BluetoothHidDevice.SUBCLASS1_COMBO,
                HidKeymap.COMBO_REPORT_DESCRIPTOR,
            )
            val registered = runCatching {
                device.registerApp(sdp, null, null, executor, hidCallback)
            }.getOrDefault(false)
            if (!registered) {
                _status.value = HidStatus(state = HidState.UNSUPPORTED)
            }
        }

        override fun onServiceDisconnected(profile: Int) {
            if (profile != BluetoothProfile.HID_DEVICE) return
            hidDevice = null
            connectedHost = null
            _status.value = HidStatus(state = HidState.IDLE)
        }
    }

    @SuppressLint("MissingPermission")
    fun start() {
        if (!BluetoothPermissions.isGranted(context)) {
            _status.value = HidStatus(state = HidState.PERMISSION_NEEDED)
            return
        }
        val bt = adapter
        if (bt == null) {
            _status.value = HidStatus(state = HidState.UNSUPPORTED)
            return
        }
        if (!bt.isEnabled) {
            _status.value = HidStatus(state = HidState.BLUETOOTH_OFF)
            return
        }
        if (hidDevice != null) {
            return
        }

        _status.value = HidStatus(state = HidState.REGISTERING)
        val ok = runCatching {
            bt.getProfileProxy(context, serviceListener, BluetoothProfile.HID_DEVICE)
        }.getOrDefault(false)

        if (!ok) {
            _status.value = HidStatus(state = HidState.UNSUPPORTED)
            return
        }

        proxyTimeoutJob?.cancel()
        proxyTimeoutJob = scope.launch {
            delay(3_000L)
            if (hidDevice == null && _status.value.state == HidState.REGISTERING) {
                Log.w(TAG, "HID_DEVICE proxy did not connect; device likely lacks BluetoothHidDevice support")
                _status.value = HidStatus(state = HidState.UNSUPPORTED)
            }
        }
    }

    @SuppressLint("MissingPermission")
    fun connectHost(device: BluetoothDevice) {
        val hid = hidDevice ?: return
        runCatching { hid.connect(device) }
            .onFailure { Log.w(TAG, "HID connect failed: ${it.message}") }
    }

    @SuppressLint("MissingPermission")
    fun stop() {
        proxyTimeoutJob?.cancel()
        val hid = hidDevice
        hidDevice = null
        connectedHost = null
        buttonsDown = 0
        if (hid != null) {
            runCatching { hid.unregisterApp() }
            runCatching { adapter?.closeProfileProxy(BluetoothProfile.HID_DEVICE, hid) }
        }
        _status.value = HidStatus(state = HidState.IDLE)
    }

    @SuppressLint("MissingPermission")
    private fun sendMouseReport(buttons: Int, dx: Int, dy: Int, wheel: Int) {
        val hid = hidDevice ?: return
        val host = connectedHost ?: return
        val report = byteArrayOf(
            (buttons and 0x07).toByte(),
            dx.coerceIn(-127, 127).toByte(),
            dy.coerceIn(-127, 127).toByte(),
            wheel.coerceIn(-127, 127).toByte(),
        )
        runCatching { hid.sendReport(host, HidKeymap.REPORT_ID_MOUSE, report) }
    }

    fun move(dx: Float, dy: Float) {
        sendMouseReport(buttonsDown, dx.roundToInt(), dy.roundToInt(), 0)
    }

    fun scroll(dy: Float) {
        val step = (dy / 10f).roundToInt().coerceIn(-127, 127)
        if (step != 0) {
            sendMouseReport(buttonsDown, 0, 0, step)
        }
    }

    fun click(buttonBit: Int) {
        scope.launch {
            sendMouseReport(buttonsDown or buttonBit, 0, 0, 0)
            delay(18L)
            sendMouseReport(buttonsDown, 0, 0, 0)
        }
    }

    fun setDragHold(holding: Boolean) {
        buttonsDown = if (holding) buttonsDown or HidKeymap.BUTTON_LEFT else buttonsDown and HidKeymap.BUTTON_LEFT.inv()
        sendMouseReport(buttonsDown, 0, 0, 0)
    }

    @SuppressLint("MissingPermission")
    private fun sendKeyboardReport(modifier: Int, keyCode: Int) {
        val hid = hidDevice ?: return
        val host = connectedHost ?: return
        val report = byteArrayOf(
            (modifier and 0xFF).toByte(),
            0,
            (keyCode and 0xFF).toByte(),
            0,
            0,
            0,
            0,
            0,
        )
        runCatching { hid.sendReport(host, HidKeymap.REPORT_ID_KEYBOARD, report) }
    }

    fun sendKey(
        key: String? = null,
        specialKey: Int? = null,
        ctrl: Boolean = false,
        alt: Boolean = false,
        shift: Boolean = false,
        superKey: Boolean = false,
    ) {
        val baseMod = HidKeymap.modifierMask(ctrl, alt, shift, superKey)
        val stroke = when {
            specialKey != null -> HidKeymap.mapSpecialKey(specialKey)?.let { HidKeymap.HidStroke(baseMod, it) }
            !key.isNullOrEmpty() -> HidKeymap.mapChar(key[0])?.let {
                HidKeymap.HidStroke(baseMod or it.modifier, it.keyCode)
            }
            baseMod != 0 -> HidKeymap.HidStroke(baseMod, 0)
            else -> null
        } ?: return

        scope.launch {
            sendKeyboardReport(stroke.modifier, stroke.keyCode)
            delay(16L)
            sendKeyboardReport(0, 0)
        }
    }

    /**
     * Sends an ASCII passphrase key by key, optionally followed by Enter, and never retains it.
     */
    suspend fun sendPassphrase(chars: CharArray, pressEnter: Boolean = true) {
        try {
            for (c in chars) {
                val stroke = HidKeymap.mapChar(c) ?: continue
                sendKeyboardReport(stroke.modifier, stroke.keyCode)
                delay(18L)
                sendKeyboardReport(0, 0)
                delay(14L)
            }
            if (pressEnter) {
                val enterCode = HidKeymap.mapSpecialKey(com.tanziro.tigershell.desk.SpecialKeys.ENTER) ?: 0x28
                sendKeyboardReport(0, enterCode)
                delay(18L)
                sendKeyboardReport(0, 0)
            }
        } finally {
            chars.fill('\u0000')
        }
    }

    @SuppressLint("MissingPermission")
    private fun bondedComputerCandidates(): List<BluetoothDevice> {
        return adapter?.bondedDevices?.toList().orEmpty()
    }

    companion object {
        private const val TAG = "TigerLink/BtHid"
    }
}
