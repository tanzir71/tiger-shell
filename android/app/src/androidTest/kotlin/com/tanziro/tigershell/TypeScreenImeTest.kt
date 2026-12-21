/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.tanziro.tigershell.desk.DefaultThemes
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.ui.screens.TypeScreen
import com.tanziro.tigershell.ui.theme.TigerTheme
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Instrumented Compose IME test verifying that native keyboard text (swiped English,
 * phonetic Bangla conjuncts, compound ZWJ emoji, and shell commands) passes through
 * TypeScreen without corruption and toggles Terminal mode cleanly.
 */
@RunWith(AndroidJUnit4::class)
class TypeScreenImeTest {

    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun typeScreenAcceptsBanglaEmojiAndShellTextAndTogglesTerminalMode() {
        var terminalMode by mutableStateOf(false)
        val recorded = mutableListOf<String>()

        composeRule.setContent {
            TigerTheme(spec = DefaultThemes.monsoon) {
                TypeScreen(
                    deskStatus = DeskStatus(
                        deskId = "desk-test",
                        deskName = "Kali Desk",
                        transport = TransportKind.WIFI,
                    ),
                    inputSender = null,
                    terminalMode = terminalMode,
                    onSetTerminalMode = { terminalMode = it },
                    pinnedSnippets = emptyList(),
                    onTogglePin = {},
                    recentInMemory = recorded,
                    onRecordRecent = { recorded.add(it) },
                )
            }
        }

        val sample = "বাংলাদেশের রাজধানী ঢাকা 🐯🇧🇩👨‍👩‍👧‍👦 grep 'a b'"
        val hintNode = composeRule.onNodeWithText("Swipe, speak or write", substring = true)
        hintNode.assertIsDisplayed()
        hintNode.performClick()
        hintNode.performTextInput(sample)

        composeRule.onNodeWithText(sample).assertIsDisplayed()

        composeRule.onNodeWithText("Terminal").performClick()
        composeRule.waitForIdle()
        assertTrue("Terminal mode toggle should switch on", terminalMode)

        composeRule.onNodeWithText("Terminal").performClick()
        composeRule.waitForIdle()
        assertEquals(false, terminalMode)
    }
}
