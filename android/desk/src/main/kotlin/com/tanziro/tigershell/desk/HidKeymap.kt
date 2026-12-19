/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

/**
 * Boot-compatible USB/Bluetooth HID combo report map (mouse + 8-byte keyboard)
 * and Latin ASCII / SpecialKeys to HID usage mapping.
 */
object HidKeymap {
    const val REPORT_ID_MOUSE: Int = 1
    const val REPORT_ID_KEYBOARD: Int = 2

    const val MOD_CTRL: Int = 0x01
    const val MOD_SHIFT: Int = 0x02
    const val MOD_ALT: Int = 0x04
    const val MOD_SUPER: Int = 0x08

    const val BUTTON_LEFT: Int = 0x01
    const val BUTTON_RIGHT: Int = 0x02
    const val BUTTON_MIDDLE: Int = 0x04

    /**
     * Combo HID descriptor:
     * - Report ID 1: Mouse (3 buttons + 5 padding bits, X, Y, Wheel) = 4 bytes
     * - Report ID 2: Keyboard (modifier byte, reserved byte, 6 keycodes) = 8 bytes
     */
    val COMBO_REPORT_DESCRIPTOR: ByteArray = intArrayOf(
        // Mouse (Report ID 1)
        0x05, 0x01, // Usage Page (Generic Desktop)
        0x09, 0x02, // Usage (Mouse)
        0xA1, 0x01, // Collection (Application)
        0x85, REPORT_ID_MOUSE, // Report ID (1)
        0x09, 0x01, //   Usage (Pointer)
        0xA1, 0x00, //   Collection (Physical)
        0x05, 0x09, //     Usage Page (Buttons)
        0x19, 0x01, //     Usage Minimum (1)
        0x29, 0x03, //     Usage Maximum (3)
        0x15, 0x00, //     Logical Minimum (0)
        0x25, 0x01, //     Logical Maximum (1)
        0x95, 0x03, //     Report Count (3)
        0x75, 0x01, //     Report Size (1)
        0x81, 0x02, //     Input (Data, Variable, Absolute)
        0x95, 0x01, //     Report Count (1)
        0x75, 0x05, //     Report Size (5) - padding
        0x81, 0x01, //     Input (Constant)
        0x05, 0x01, //     Usage Page (Generic Desktop)
        0x09, 0x30, //     Usage (X)
        0x09, 0x31, //     Usage (Y)
        0x09, 0x38, //     Usage (Wheel)
        0x15, 0x81, //     Logical Minimum (-127)
        0x25, 0x7F, //     Logical Maximum (127)
        0x75, 0x08, //     Report Size (8)
        0x95, 0x03, //     Report Count (3)
        0x81, 0x06, //     Input (Data, Variable, Relative)
        0xC0,       //   End Collection
        0xC0,       // End Collection

        // Keyboard (Report ID 2)
        0x05, 0x01, // Usage Page (Generic Desktop)
        0x09, 0x06, // Usage (Keyboard)
        0xA1, 0x01, // Collection (Application)
        0x85, REPORT_ID_KEYBOARD, // Report ID (2)
        0x05, 0x07, //   Usage Page (Keyboard/Keypad)
        0x19, 0xE0, //   Usage Minimum (Left Control)
        0x29, 0xE7, //   Usage Maximum (Right GUI)
        0x15, 0x00, //   Logical Minimum (0)
        0x25, 0x01, //   Logical Maximum (1)
        0x75, 0x01, //   Report Size (1)
        0x95, 0x08, //   Report Count (8)
        0x81, 0x02, //   Input (Data, Variable, Absolute) - modifiers
        0x95, 0x01, //   Report Count (1)
        0x75, 0x08, //   Report Size (8)
        0x81, 0x01, //   Input (Constant) - reserved
        0x95, 0x06, //   Report Count (6)
        0x75, 0x08, //   Report Size (8)
        0x15, 0x00, //   Logical Minimum (0)
        0x25, 0x65, //   Logical Maximum (101)
        0x05, 0x07, //   Usage Page (Keyboard/Keypad)
        0x19, 0x00, //   Usage Minimum (0)
        0x29, 0x65, //   Usage Maximum (101)
        0x81, 0x00, //   Input (Data, Array) - 6 keycodes
        0xC0,       // End Collection
    ).map { it.toByte() }.toByteArray()

    data class HidStroke(val modifier: Int, val keyCode: Int)

    fun mapChar(c: Char): HidStroke? = when (c) {
        in 'a'..'z' -> HidStroke(0, 0x04 + (c - 'a'))
        in 'A'..'Z' -> HidStroke(MOD_SHIFT, 0x04 + (c - 'A'))
        '1' -> HidStroke(0, 0x1E)
        '2' -> HidStroke(0, 0x1F)
        '3' -> HidStroke(0, 0x20)
        '4' -> HidStroke(0, 0x21)
        '5' -> HidStroke(0, 0x22)
        '6' -> HidStroke(0, 0x23)
        '7' -> HidStroke(0, 0x24)
        '8' -> HidStroke(0, 0x25)
        '9' -> HidStroke(0, 0x26)
        '0' -> HidStroke(0, 0x27)
        '!' -> HidStroke(MOD_SHIFT, 0x1E)
        '@' -> HidStroke(MOD_SHIFT, 0x1F)
        '#' -> HidStroke(MOD_SHIFT, 0x20)
        '$' -> HidStroke(MOD_SHIFT, 0x21)
        '%' -> HidStroke(MOD_SHIFT, 0x22)
        '^' -> HidStroke(MOD_SHIFT, 0x23)
        '&' -> HidStroke(MOD_SHIFT, 0x24)
        '*' -> HidStroke(MOD_SHIFT, 0x25)
        '(' -> HidStroke(MOD_SHIFT, 0x26)
        ')' -> HidStroke(MOD_SHIFT, 0x27)
        '\n', '\r' -> HidStroke(0, 0x28)
        '\t' -> HidStroke(0, 0x2B)
        ' ' -> HidStroke(0, 0x2C)
        '-' -> HidStroke(0, 0x2D)
        '_' -> HidStroke(MOD_SHIFT, 0x2D)
        '=' -> HidStroke(0, 0x2E)
        '+' -> HidStroke(MOD_SHIFT, 0x2E)
        '[' -> HidStroke(0, 0x2F)
        '{' -> HidStroke(MOD_SHIFT, 0x2F)
        ']' -> HidStroke(0, 0x30)
        '}' -> HidStroke(MOD_SHIFT, 0x30)
        '\\' -> HidStroke(0, 0x31)
        '|' -> HidStroke(MOD_SHIFT, 0x31)
        ';' -> HidStroke(0, 0x33)
        ':' -> HidStroke(MOD_SHIFT, 0x33)
        '\'' -> HidStroke(0, 0x34)
        '"' -> HidStroke(MOD_SHIFT, 0x34)
        '`' -> HidStroke(0, 0x35)
        '~' -> HidStroke(MOD_SHIFT, 0x35)
        ',' -> HidStroke(0, 0x36)
        '<' -> HidStroke(MOD_SHIFT, 0x36)
        '.' -> HidStroke(0, 0x37)
        '>' -> HidStroke(MOD_SHIFT, 0x37)
        '/' -> HidStroke(0, 0x38)
        '?' -> HidStroke(MOD_SHIFT, 0x38)
        else -> null
    }

    fun mapSpecialKey(specialKey: Int): Int? = when (specialKey) {
        SpecialKeys.ENTER -> 0x28
        SpecialKeys.ESCAPE -> 0x29
        SpecialKeys.BACKSPACE -> 0x2A
        SpecialKeys.TAB -> 0x2B
        SpecialKeys.F1 -> 0x3A
        SpecialKeys.F2 -> 0x3B
        SpecialKeys.F3 -> 0x3C
        SpecialKeys.F4 -> 0x3D
        SpecialKeys.F5 -> 0x3E
        SpecialKeys.F6 -> 0x3F
        SpecialKeys.F7 -> 0x40
        SpecialKeys.F8 -> 0x41
        SpecialKeys.F9 -> 0x42
        SpecialKeys.F10 -> 0x43
        SpecialKeys.F11 -> 0x44
        SpecialKeys.F12 -> 0x45
        SpecialKeys.PRINT_SCREEN -> 0x46
        SpecialKeys.SCROLL_LOCK -> 0x47
        SpecialKeys.HOME -> 0x4A
        SpecialKeys.PAGE_UP -> 0x4B
        SpecialKeys.DELETE -> 0x4C
        SpecialKeys.END -> 0x4D
        SpecialKeys.PAGE_DOWN -> 0x4E
        SpecialKeys.RIGHT -> 0x4F
        SpecialKeys.LEFT -> 0x50
        SpecialKeys.DOWN -> 0x51
        SpecialKeys.UP -> 0x52
        else -> null
    }

    fun modifierMask(ctrl: Boolean, alt: Boolean, shift: Boolean, superKey: Boolean): Int {
        var mask = 0
        if (ctrl) mask = mask or MOD_CTRL
        if (shift) mask = mask or MOD_SHIFT
        if (alt) mask = mask or MOD_ALT
        if (superKey) mask = mask or MOD_SUPER
        return mask
    }
}
