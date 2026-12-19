/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class DeskLogicTest {

    @Test
    fun parseHexArgbConvertsCssRgbaToAndroidArgb() {
        assertEquals(0xFF10171FL, ThemeTokenParser.parseHexArgb("#10171f"))
        assertEquals(0xB80D141CL, ThemeTokenParser.parseHexArgb("#0d141cb8"))
        assertEquals(0x12FFFFFFL, ThemeTokenParser.parseHexArgb("#ffffff12"))
        assertEquals(0xFF10171FL, ThemeTokenParser.parseHexArgb("not-a-color", fallback = 0xFF10171FL))
    }

    @Test
    fun parseRealDeskTokensJsonLoadsAllFourThemes() {
        val tokensFile = File("../../desk/themes/tokens.json")
        if (tokensFile.exists()) {
            val set = ThemeTokenParser.parse(tokensFile.readText())
            assertEquals(4, set.themes.size)
            assertFalse(set[TigerThemeId.MONSOON].isLight)
            assertTrue(set[TigerThemeId.PADMA].isLight)
            assertFalse(set[TigerThemeId.JONAKI].isLight)
            assertFalse(set[TigerThemeId.NEEL].isLight)
        }
        val fallback = ThemeTokenParser.parse("{bad json")
        assertEquals(4, fallback.themes.size)
    }

    @Test
    fun themeSelectionResolvesFollowDeskAndOverrides() {
        assertEquals(TigerThemeId.PADMA, ThemeSelection.FOLLOW_DESK.resolve(TigerThemeId.PADMA))
        assertEquals(TigerThemeId.MONSOON, ThemeSelection.FOLLOW_DESK.resolve(null))
        assertEquals(TigerThemeId.NEEL, ThemeSelection.NEEL.resolve(TigerThemeId.PADMA))
    }

    @Test
    fun pointerAcceleratorAndMotionBatcherWorkSmoothly() {
        val (slowDx, _) = PointerAccelerator.scale(2f, 0f, 16L, 1.0f)
        val (fastDx, _) = PointerAccelerator.scale(40f, 0f, 16L, 1.0f)
        assertTrue(fastDx / 40f > slowDx / 2f, "Faster finger movement should accelerate gently")

        val batcher = MotionBatcher(minIntervalMs = 16L)
        val first = batcher.add(3f, -2f, nowMs = 100L)
        assertNotNull(first)
        assertEquals(3f to -2f, first)

        assertNull(batcher.add(1f, 2f, nowMs = 105L))
        assertNull(batcher.add(4f, -1f, nowMs = 112L))
        val batched = batcher.add(2f, 3f, nowMs = 118L)
        assertEquals(7f to 4f, batched)
    }

    @Test
    fun hidKeymapMapsAsciiAndSpecialKeysAndHasComboDescriptor() {
        assertTrue(HidKeymap.COMBO_REPORT_DESCRIPTOR.size > 60)
        assertEquals(HidKeymap.HidStroke(0, 0x04), HidKeymap.mapChar('a'))
        assertEquals(HidKeymap.HidStroke(HidKeymap.MOD_SHIFT, 0x04), HidKeymap.mapChar('A'))
        assertEquals(HidKeymap.HidStroke(HidKeymap.MOD_SHIFT, 0x1E), HidKeymap.mapChar('!'))
        assertEquals(HidKeymap.HidStroke(0, 0x2C), HidKeymap.mapChar(' '))
        assertNull(HidKeymap.mapChar('অ'))

        assertEquals(0x28, HidKeymap.mapSpecialKey(SpecialKeys.ENTER))
        assertEquals(0x29, HidKeymap.mapSpecialKey(SpecialKeys.ESCAPE))
        assertEquals(0x2A, HidKeymap.mapSpecialKey(SpecialKeys.BACKSPACE))
        assertEquals(0x4F, HidKeymap.mapSpecialKey(SpecialKeys.RIGHT))
        assertEquals(0x3A, HidKeymap.mapSpecialKey(SpecialKeys.F1))
        assertEquals(0x45, HidKeymap.mapSpecialKey(SpecialKeys.F12))

        assertEquals(
            HidKeymap.MOD_CTRL or HidKeymap.MOD_SHIFT,
            HidKeymap.modifierMask(ctrl = true, alt = false, shift = true, superKey = false),
        )
    }

    @Test
    fun tigerSmallMessagesRoundTripAndEnforceContractSafety() {
        val receipt = TigerReceiptMessage(v = 1, name = "notes.pdf", size = 4096, sha256 = "abc123", kept = true)
        val decodedReceipt = TigerSmallMessages.decodeReceipt(TigerSmallMessages.encodeReceipt(receipt))
        assertEquals(receipt, decodedReceipt)

        // Unknown fields are ignored; unknown version is dropped
        val withExtra = """{"v":1,"name":"a.jpg","size":12,"kind":"photo","sha256":"deadbeef","futureField":42}"""
        val decodedArrived = TigerSmallMessages.decodeArrived(withExtra.toByteArray())
        assertNotNull(decodedArrived)
        assertEquals("deadbeef", decodedArrived.sha256)

        val futureVersion = """{"v":2,"sha256":"deadbeef"}"""
        assertNull(TigerSmallMessages.decodeWant(futureVersion.toByteArray()))

        // Payloads larger than 64 KB are dropped
        val huge = ByteArray(TigerSmallMessages.MAX_JSON_BYTES + 1) { ' '.code.toByte() }
        assertNull(TigerSmallMessages.decodeReceipt(huge))

        assertTrue(TigerSmallMessages.isTigerControlFile("tiger-receipt-1700000000.json"))
        assertFalse(TigerSmallMessages.isTigerControlFile("photo.jpg"))
    }

    @Test
    fun quickCommandParserKeepsOnlyKeyAndNameNeverShellCommand() {
        val raw = """
            {
              "cmd-1": {"name": "Arrange windows", "command": "qdbus org.kde.KWin /KWin"},
              "cmd-2": {"name": "Lock desk", "command": "loginctl lock-session"},
              "cmd-3": {"name": "   ", "command": "ignored"}
            }
        """.trimIndent()
        val parsed = QuickCommandParser.parseCommandList(raw)
        assertEquals(2, parsed.size)
        assertEquals("Lock desk", parsed[0].name)
        assertEquals("cmd-2", parsed[0].key)
        assertEquals("Arrange windows", parsed[1].name)
    }

    @Test
    fun localeDigitsFormatsEnglishAndBanglaCorrectly() {
        assertEquals("85%", LocaleDigits.formatPercent(85, isBangla = false))
        assertEquals("৮৫%", LocaleDigits.formatPercent(85, isBangla = true))
        assertEquals("01:05", LocaleDigits.formatTimer(65, isBangla = false))
        assertEquals("০১:০৫", LocaleDigits.formatTimer(65, isBangla = true))
        assertEquals("0 B", LocaleDigits.formatByteSize(0, isBangla = false))
        assertEquals("০ বাইট", LocaleDigits.formatByteSize(0, isBangla = true))
        assertEquals("১.৫ এমবি", LocaleDigits.formatByteSize((1.5 * 1024 * 1024).toLong(), isBangla = true))
    }

    @Test
    fun typingHistoryCapsAtTenAndPinsCleanly() {
        var recent = emptyList<String>()
        for (i in 1..15) {
            recent = TypingHistory.recordRecent(recent, "line $i")
        }
        assertEquals(10, recent.size)
        assertEquals("line 15", recent.first())
        assertEquals("line 6", recent.last())

        // Duplicate moves to front without growing list
        recent = TypingHistory.recordRecent(recent, "line 8")
        assertEquals(10, recent.size)
        assertEquals("line 8", recent.first())

        val pinned1 = TypingHistory.togglePinned(emptyList(), "ls -la")
        assertEquals(listOf("ls -la"), pinned1)
        val pinned2 = TypingHistory.togglePinned(pinned1, "ls -la")
        assertTrue(pinned2.isEmpty())
    }

    @Test
    fun arrivalKindAndBothMarksContract() {
        assertEquals(ArrivalKind.PHOTO, ArrivalKind.fromFilenameOrKind("IMG_001.JPG"))
        assertEquals(ArrivalKind.PDF, ArrivalKind.fromFilenameOrKind("report.pdf"))
        assertEquals(ArrivalKind.DOCUMENT, ArrivalKind.fromFilenameOrKind("notes.md"))
        assertEquals(ArrivalKind.OTHER, ArrivalKind.fromFilenameOrKind("archive.tar.gz"))

        val pending = ArrivalEntry(
            id = "1",
            name = "photo.jpg",
            sizeBytes = 1024,
            kind = ArrivalKind.PHOTO,
            sha256 = "abcd",
            origin = ArrivalOrigin.PHONE,
            onPhone = true,
            onDesk = false,
        )
        assertFalse(pending.onBoth)
        assertTrue(pending.copy(onDesk = true).onBoth)
    }
}
