/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

enum class TigerThemeId(val id: String) {
    MONSOON("monsoon"),
    PADMA("padma"),
    JONAKI("jonaki"),
    NEEL("neel");

    companion object {
        fun fromId(id: String?): TigerThemeId =
            entries.firstOrNull { it.id.equals(id, ignoreCase = true) } ?: MONSOON
    }
}

enum class ThemeSelection {
    FOLLOW_DESK,
    MONSOON,
    PADMA,
    JONAKI,
    NEEL;

    fun resolve(deskTheme: TigerThemeId?): TigerThemeId = when (this) {
        FOLLOW_DESK -> deskTheme ?: TigerThemeId.MONSOON
        MONSOON -> TigerThemeId.MONSOON
        PADMA -> TigerThemeId.PADMA
        JONAKI -> TigerThemeId.JONAKI
        NEEL -> TigerThemeId.NEEL
    }
}

data class TigerColourPalette(
    val surfaceBar: Long,
    val surfaceMenu: Long,
    val surfaceWindow: Long,
    val surfaceSidebar: Long,
    val surfaceRaised: Long,
    val surfaceHover: Long,
    val surfaceTerminal: Long,
    val lineHairline: Long,
    val lineStrong: Long,
    val textPrimary: Long,
    val textSecondary: Long,
    val textTertiary: Long,
    val accentBase: Long,
    val accentSoft: Long,
    val accentOn: Long,
    val stateOk: Long,
    val stateWarn: Long,
    val stateStop: Long,
    val codeCommand: Long,
    val codeFlag: Long,
    val codeValue: Long,
    val accentLive: Long,
    val stateRecord: Long = 0xFFFB5E33L,
)

data class TigerThemeSpec(
    val id: TigerThemeId,
    val name: String,
    val line: String,
    val isLight: Boolean,
    val colours: TigerColourPalette,
)

data class TigerTokenSet(
    val themes: Map<TigerThemeId, TigerThemeSpec>,
) {
    operator fun get(id: TigerThemeId): TigerThemeSpec =
        themes[id] ?: themes[TigerThemeId.MONSOON] ?: DefaultThemes.monsoon
}

@Serializable
private data class RawTokenFile(
    val themes: List<RawTheme> = emptyList(),
)

@Serializable
private data class RawTheme(
    val id: String,
    val name: String,
    val line: String = "",
    val mode: String = "dark",
    @SerialName("colour") val colour: Map<String, String> = emptyMap(),
)

object ThemeTokenParser {
    private val json = Json { ignoreUnknownKeys = true }

    /**
     * Parses CSS-style #rrggbb or #rrggbbaa hex colour into Android ARGB 0xAARRGGBB Long.
     */
    fun parseHexArgb(raw: String, fallback: Long = 0xFF10171FL): Long {
        val hex = raw.trim().removePrefix("#")
        return when (hex.length) {
            6 -> {
                val rgb = hex.toLongOrNull(16) ?: return fallback
                0xFF000000L or rgb
            }
            8 -> {
                val r = hex.substring(0, 2).toLongOrNull(16) ?: return fallback
                val g = hex.substring(2, 4).toLongOrNull(16) ?: return fallback
                val b = hex.substring(4, 6).toLongOrNull(16) ?: return fallback
                val a = hex.substring(6, 8).toLongOrNull(16) ?: return fallback
                (a shl 24) or (r shl 16) or (g shl 8) or b
            }
            else -> fallback
        }
    }

    fun parse(jsonText: String): TigerTokenSet {
        val parsed = runCatching { json.decodeFromString<RawTokenFile>(jsonText) }.getOrNull()
            ?: return DefaultThemes.all
        val map = linkedMapOf<TigerThemeId, TigerThemeSpec>()
        for (raw in parsed.themes) {
            val id = TigerThemeId.fromId(raw.id)
            val fb = DefaultThemes.forId(id).colours
            val c = raw.colour
            fun pick(key: String, def: Long): Long = c[key]?.let { parseHexArgb(it, def) } ?: def
            map[id] = TigerThemeSpec(
                id = id,
                name = raw.name,
                line = raw.line,
                isLight = raw.mode.equals("light", ignoreCase = true),
                colours = TigerColourPalette(
                    surfaceBar = pick("surface.bar", fb.surfaceBar),
                    surfaceMenu = pick("surface.menu", fb.surfaceMenu),
                    surfaceWindow = pick("surface.window", fb.surfaceWindow),
                    surfaceSidebar = pick("surface.sidebar", fb.surfaceSidebar),
                    surfaceRaised = pick("surface.raised", fb.surfaceRaised),
                    surfaceHover = pick("surface.hover", fb.surfaceHover),
                    surfaceTerminal = pick("surface.terminal", fb.surfaceTerminal),
                    lineHairline = pick("line.hairline", fb.lineHairline),
                    lineStrong = pick("line.strong", fb.lineStrong),
                    textPrimary = pick("text.primary", fb.textPrimary),
                    textSecondary = pick("text.secondary", fb.textSecondary),
                    textTertiary = pick("text.tertiary", fb.textTertiary),
                    accentBase = pick("accent.base", fb.accentBase),
                    accentSoft = pick("accent.soft", fb.accentSoft),
                    accentOn = pick("accent.on", fb.accentOn),
                    stateOk = pick("state.ok", fb.stateOk),
                    stateWarn = pick("state.warn", fb.stateWarn),
                    stateStop = pick("state.stop", fb.stateStop),
                    codeCommand = pick("code.command", fb.codeCommand),
                    codeFlag = pick("code.flag", fb.codeFlag),
                    codeValue = pick("code.value", fb.codeValue),
                    accentLive = pick("accent.live", fb.accentLive),
                    stateRecord = pick("state.record", fb.stateRecord),
                ),
            )
        }
        for (id in TigerThemeId.entries) {
            if (id !in map) {
                map[id] = DefaultThemes.forId(id)
            }
        }
        return TigerTokenSet(map)
    }
}

object DefaultThemes {
    val monsoon = TigerThemeSpec(
        id = TigerThemeId.MONSOON,
        name = "Monsoon",
        line = "Rain on a tin roof",
        isLight = false,
        colours = TigerColourPalette(
            surfaceBar = 0xB80D141CL,
            surfaceMenu = 0xF0141C26L,
            surfaceWindow = 0xFF10171FL,
            surfaceSidebar = 0xFF151E28L,
            surfaceRaised = 0xFF1C2733L,
            surfaceHover = 0x12FFFFFFL,
            surfaceTerminal = 0xFF0B1016L,
            lineHairline = 0x17FFFFFFL,
            lineStrong = 0x2EFFFFFFL,
            textPrimary = 0xFFEEF3F8L,
            textSecondary = 0xFFA9B7C6L,
            textTertiary = 0xFF8494A5L,
            accentBase = 0xFF8FC1F0L,
            accentSoft = 0x2B8FC1F0L,
            accentOn = 0xFF0A1520L,
            stateOk = 0xFF7ED0A8L,
            stateWarn = 0xFFF0C274L,
            stateStop = 0xFFF08C84L,
            codeCommand = 0xFF8FC1F0L,
            codeFlag = 0xFFC6B4F2L,
            codeValue = 0xFF9FD9B8L,
            accentLive = 0xFF8FC1F0L,
        ),
    )

    val padma = TigerThemeSpec(
        id = TigerThemeId.PADMA,
        name = "Padma",
        line = "The river at first light",
        isLight = true,
        colours = TigerColourPalette(
            surfaceBar = 0xC7F7F9FAL,
            surfaceMenu = 0xF2FBFCFCL,
            surfaceWindow = 0xFFFFFFFFL,
            surfaceSidebar = 0xFFF3F6F7L,
            surfaceRaised = 0xFFF7F9F9L,
            surfaceHover = 0x100B1A24L,
            surfaceTerminal = 0xFFFCFDFDL,
            lineHairline = 0x170B1A24L,
            lineStrong = 0x2E0B1A24L,
            textPrimary = 0xFF101A21L,
            textSecondary = 0xFF4C5C68L,
            textTertiary = 0xFF566570L,
            accentBase = 0xFF0F6E86L,
            accentSoft = 0x210F6E86L,
            accentOn = 0xFFFFFFFFL,
            stateOk = 0xFF166E4CL,
            stateWarn = 0xFF8F5D05L,
            stateStop = 0xFFB93B32L,
            codeCommand = 0xFF0F6E86L,
            codeFlag = 0xFF6A4BB0L,
            codeValue = 0xFF166E4CL,
            accentLive = 0xFF5FD3EEL,
        ),
    )

    val jonaki = TigerThemeSpec(
        id = TigerThemeId.JONAKI,
        name = "Jonaki",
        line = "Fireflies over a dark river",
        isLight = false,
        colours = TigerColourPalette(
            surfaceBar = 0xB807100DL,
            surfaceMenu = 0xF00D1815L,
            surfaceWindow = 0xFF0A1411L,
            surfaceSidebar = 0xFF0F1B17L,
            surfaceRaised = 0xFF15241FL,
            surfaceHover = 0x12FFFFFFL,
            surfaceTerminal = 0xFF060D0BL,
            lineHairline = 0x17FFFFFFL,
            lineStrong = 0x2EFFFFFFL,
            textPrimary = 0xFFEBF3EEL,
            textSecondary = 0xFFA3B8AEL,
            textTertiary = 0xFF80978CL,
            accentBase = 0xFFDDE86AL,
            accentSoft = 0x24DDE86AL,
            accentOn = 0xFF11170AL,
            stateOk = 0xFF7FD6A0L,
            stateWarn = 0xFFF0C274L,
            stateStop = 0xFFF08C84L,
            codeCommand = 0xFFDDE86AL,
            codeFlag = 0xFF8FD3C1L,
            codeValue = 0xFFF1D9A0L,
            accentLive = 0xFFDDE86AL,
        ),
    )

    val neel = TigerThemeSpec(
        id = TigerThemeId.NEEL,
        name = "Neel",
        line = "Bengal indigo",
        isLight = false,
        colours = TigerColourPalette(
            surfaceBar = 0xB80B1036L,
            surfaceMenu = 0xF0111747L,
            surfaceWindow = 0xFF0E1440L,
            surfaceSidebar = 0xFF141B4FL,
            surfaceRaised = 0xFF1B2462L,
            surfaceHover = 0x17FFFFFFL,
            surfaceTerminal = 0xFF0A0E30L,
            lineHairline = 0x1FFFFFFFL,
            lineStrong = 0x38FFFFFFL,
            textPrimary = 0xFFF1F3FFL,
            textSecondary = 0xFFB7BFECL,
            textTertiary = 0xFF959FD6L,
            accentBase = 0xFFFFC46BL,
            accentSoft = 0x2BFFC46BL,
            accentOn = 0xFF1B1430L,
            stateOk = 0xFF8BE0C0L,
            stateWarn = 0xFFFFD79AL,
            stateStop = 0xFFFF9D9DL,
            codeCommand = 0xFFFFC46BL,
            codeFlag = 0xFFA9C3FFL,
            codeValue = 0xFF9FE5CBL,
            accentLive = 0xFFFFC46BL,
        ),
    )

    fun forId(id: TigerThemeId): TigerThemeSpec = when (id) {
        TigerThemeId.MONSOON -> monsoon
        TigerThemeId.PADMA -> padma
        TigerThemeId.JONAKI -> jonaki
        TigerThemeId.NEEL -> neel
    }

    val all = TigerTokenSet(
        mapOf(
            TigerThemeId.MONSOON to monsoon,
            TigerThemeId.PADMA to padma,
            TigerThemeId.JONAKI to jonaki,
            TigerThemeId.NEEL to neel,
        )
    )
}
