/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.data

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.floatPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.ThemeTokenParser
import com.tanziro.tigershell.desk.TigerTokenSet
import com.tanziro.tigershell.service.BackgroundHelper
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.tigerPrefs: DataStore<Preferences> by preferencesDataStore(name = "tiger_settings")

class ThemeRepository(private val context: Context) {
    private object Keys {
        val THEME_SELECTION = stringPreferencesKey("theme_selection")
        val TEXT_SCALE = floatPreferencesKey("text_scale")
        val START_ON_BOOT = booleanPreferencesKey("start_on_boot")
    }

    val tokens: TigerTokenSet by lazy {
        val raw = runCatching {
            context.assets.open("tokens.json").bufferedReader().use { it.readText() }
        }.getOrDefault("")
        ThemeTokenParser.parse(raw)
    }

    val themeSelection: Flow<ThemeSelection> = context.tigerPrefs.data.map { prefs ->
        val raw = prefs[Keys.THEME_SELECTION]
        ThemeSelection.entries.firstOrNull { it.name == raw } ?: ThemeSelection.FOLLOW_DESK
    }

    val textScale: Flow<Float> = context.tigerPrefs.data.map { prefs ->
        (prefs[Keys.TEXT_SCALE] ?: 1f).coerceIn(0.85f, 1.60f)
    }

    val startOnBoot: Flow<Boolean> = context.tigerPrefs.data.map { prefs ->
        prefs[Keys.START_ON_BOOT] ?: false
    }

    suspend fun setThemeSelection(selection: ThemeSelection) {
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.THEME_SELECTION] = selection.name
        }
    }

    suspend fun setTextScale(scale: Float) {
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.TEXT_SCALE] = scale.coerceIn(0.85f, 1.60f)
        }
    }

    suspend fun setStartOnBoot(enabled: Boolean) {
        BackgroundHelper.setStartOnBootEnabled(context, enabled)
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.START_ON_BOOT] = enabled
        }
    }
}
