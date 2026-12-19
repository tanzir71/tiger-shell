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
import com.tanziro.tigershell.desk.ArrivalKind
import com.tanziro.tigershell.desk.DeskFeatureFlags
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.ThemeTokenParser
import com.tanziro.tigershell.desk.TigerTokenSet
import com.tanziro.tigershell.desk.TrackpadSettings
import com.tanziro.tigershell.service.BackgroundHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import kotlinx.serialization.json.Json
import java.util.concurrent.ConcurrentHashMap

private val Context.tigerPrefs: DataStore<Preferences> by preferencesDataStore(name = "tiger_settings")

class ThemeRepository(private val context: Context) {
    private object Keys {
        val THEME_SELECTION = stringPreferencesKey("theme_selection")
        val TEXT_SCALE = floatPreferencesKey("text_scale")
        val START_ON_BOOT = booleanPreferencesKey("start_on_boot")
        val TRACKPAD_SPEED = floatPreferencesKey("trackpad_speed")
        val TRACKPAD_NATURAL_SCROLL = booleanPreferencesKey("trackpad_natural_scroll")
        val TRACKPAD_TAP_CLICK = booleanPreferencesKey("trackpad_tap_click")
        val TRACKPAD_VOLUME_CLICK = booleanPreferencesKey("trackpad_volume_click")
        val TYPE_TERMINAL_MODE = booleanPreferencesKey("type_terminal_mode")
        val PINNED_SNIPPETS = stringPreferencesKey("pinned_snippets")
        val AUTO_KEEP_KINDS = stringPreferencesKey("auto_keep_kinds")
        val DESK_FEATURES = stringPreferencesKey("desk_features")
    }

    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }
    private val cachedFeatures = ConcurrentHashMap<String, DeskFeatureFlags>()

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

    val trackpadSettings: Flow<TrackpadSettings> = context.tigerPrefs.data.map { prefs ->
        TrackpadSettings(
            speed = (prefs[Keys.TRACKPAD_SPEED] ?: 1.0f).coerceIn(0.4f, 2.5f),
            naturalScroll = prefs[Keys.TRACKPAD_NATURAL_SCROLL] ?: true,
            tapToClick = prefs[Keys.TRACKPAD_TAP_CLICK] ?: true,
            volumeKeysClick = prefs[Keys.TRACKPAD_VOLUME_CLICK] ?: false,
        )
    }

    val terminalMode: Flow<Boolean> = context.tigerPrefs.data.map { prefs ->
        prefs[Keys.TYPE_TERMINAL_MODE] ?: false
    }

    val pinnedSnippets: Flow<List<String>> = context.tigerPrefs.data.map { prefs ->
        val raw = prefs[Keys.PINNED_SNIPPETS] ?: return@map emptyList()
        runCatching { json.decodeFromString<List<String>>(raw) }.getOrDefault(emptyList())
    }

    val autoKeepKinds: Flow<Set<ArrivalKind>> = context.tigerPrefs.data.map { prefs ->
        val raw = prefs[Keys.AUTO_KEEP_KINDS] ?: return@map emptySet()
        raw.split(",").mapNotNull { token ->
            ArrivalKind.entries.firstOrNull { it.name == token }
        }.toSet()
    }

    val deskFeaturesMap: Flow<Map<String, DeskFeatureFlags>> = context.tigerPrefs.data.map { prefs ->
        val raw = prefs[Keys.DESK_FEATURES] ?: return@map emptyMap()
        runCatching { json.decodeFromString<Map<String, DeskFeatureFlags>>(raw) }.getOrDefault(emptyMap())
    }

    init {
        scope.launch {
            deskFeaturesMap.collect { map ->
                cachedFeatures.clear()
                cachedFeatures.putAll(map)
            }
        }
    }

    fun currentDeskFeatures(deviceId: String): DeskFeatureFlags =
        cachedFeatures[deviceId] ?: DeskFeatureFlags()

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

    suspend fun setTrackpadSettings(settings: TrackpadSettings) {
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.TRACKPAD_SPEED] = settings.speed.coerceIn(0.4f, 2.5f)
            prefs[Keys.TRACKPAD_NATURAL_SCROLL] = settings.naturalScroll
            prefs[Keys.TRACKPAD_TAP_CLICK] = settings.tapToClick
            prefs[Keys.TRACKPAD_VOLUME_CLICK] = settings.volumeKeysClick
        }
    }

    suspend fun setTerminalMode(enabled: Boolean) {
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.TYPE_TERMINAL_MODE] = enabled
        }
    }

    suspend fun setPinnedSnippets(items: List<String>) {
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.PINNED_SNIPPETS] = json.encodeToString(items)
        }
    }

    suspend fun setAutoKeepKinds(kinds: Set<ArrivalKind>) {
        context.tigerPrefs.edit { prefs ->
            prefs[Keys.AUTO_KEEP_KINDS] = kinds.joinToString(",") { it.name }
        }
    }

    suspend fun setDeskFeatures(deviceId: String, flags: DeskFeatureFlags) {
        cachedFeatures[deviceId] = flags
        context.tigerPrefs.edit { prefs ->
            val current = prefs[Keys.DESK_FEATURES]?.let { raw ->
                runCatching { json.decodeFromString<Map<String, DeskFeatureFlags>>(raw) }.getOrDefault(emptyMap())
            } ?: emptyMap()
            val updated = current.toMutableMap().apply { put(deviceId, flags) }
            prefs[Keys.DESK_FEATURES] = json.encodeToString(updated)
        }
    }

    suspend fun clearDeskFeatures(deviceId: String) {
        cachedFeatures.remove(deviceId)
        context.tigerPrefs.edit { prefs ->
            val current = prefs[Keys.DESK_FEATURES]?.let { raw ->
                runCatching { json.decodeFromString<Map<String, DeskFeatureFlags>>(raw) }.getOrDefault(emptyMap())
            } ?: emptyMap()
            val updated = current.toMutableMap().apply { remove(deviceId) }
            prefs[Keys.DESK_FEATURES] = json.encodeToString(updated)
        }
    }
}
