/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.theme

import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DefaultThemes
import com.tanziro.tigershell.desk.TigerColourPalette
import com.tanziro.tigershell.desk.TigerThemeId
import com.tanziro.tigershell.desk.TigerThemeSpec

@Immutable
data class TigerColours(
    val surfaceBar: Color,
    val surfaceMenu: Color,
    val surfaceWindow: Color,
    val surfaceSidebar: Color,
    val surfaceRaised: Color,
    val surfaceHover: Color,
    val surfaceTerminal: Color,
    val lineHairline: Color,
    val lineStrong: Color,
    val textPrimary: Color,
    val textSecondary: Color,
    val textTertiary: Color,
    val accentBase: Color,
    val accentSoft: Color,
    val accentOn: Color,
    val stateOk: Color,
    val stateWarn: Color,
    val stateStop: Color,
    val codeCommand: Color,
    val codeFlag: Color,
    val codeValue: Color,
    val accentLive: Color,
    val stateRecord: Color,
    val isLight: Boolean,
)

fun TigerColourPalette.toComposeColours(isLight: Boolean): TigerColours = TigerColours(
    surfaceBar = Color(surfaceBar),
    surfaceMenu = Color(surfaceMenu),
    surfaceWindow = Color(surfaceWindow),
    surfaceSidebar = Color(surfaceSidebar),
    surfaceRaised = Color(surfaceRaised),
    surfaceHover = Color(surfaceHover),
    surfaceTerminal = Color(surfaceTerminal),
    lineHairline = Color(lineHairline),
    lineStrong = Color(lineStrong),
    textPrimary = Color(textPrimary),
    textSecondary = Color(textSecondary),
    textTertiary = Color(textTertiary),
    accentBase = Color(accentBase),
    accentSoft = Color(accentSoft),
    accentOn = Color(accentOn),
    stateOk = Color(stateOk),
    stateWarn = Color(stateWarn),
    stateStop = Color(stateStop),
    codeCommand = Color(codeCommand),
    codeFlag = Color(codeFlag),
    codeValue = Color(codeValue),
    accentLive = Color(accentLive),
    stateRecord = Color(stateRecord),
    isLight = isLight,
)

val GeistFontFamily = FontFamily(
    Font(
        resId = R.font.geist_variable,
        weight = FontWeight.Normal,
        variationSettings = FontVariation.Settings(FontVariation.weight(400)),
    ),
    Font(
        resId = R.font.geist_variable,
        weight = FontWeight.Medium,
        variationSettings = FontVariation.Settings(FontVariation.weight(500)),
    ),
    Font(
        resId = R.font.geist_variable,
        weight = FontWeight.SemiBold,
        variationSettings = FontVariation.Settings(FontVariation.weight(600)),
    ),
    Font(
        resId = R.font.geist_variable,
        weight = FontWeight.Bold,
        variationSettings = FontVariation.Settings(FontVariation.weight(700)),
    ),
)

val GeistMonoFontFamily = FontFamily(
    Font(
        resId = R.font.geist_mono_variable,
        weight = FontWeight.Normal,
        variationSettings = FontVariation.Settings(FontVariation.weight(400)),
    ),
    Font(
        resId = R.font.geist_mono_variable,
        weight = FontWeight.Medium,
        variationSettings = FontVariation.Settings(FontVariation.weight(500)),
    ),
    Font(
        resId = R.font.geist_mono_variable,
        weight = FontWeight.SemiBold,
        variationSettings = FontVariation.Settings(FontVariation.weight(600)),
    ),
)

@Immutable
data class TigerTypography(
    val title: TextStyle,
    val pageTitle: TextStyle,
    val cardTitle: TextStyle,
    val section: TextStyle,
    val rowTitle: TextStyle,
    val cardBody: TextStyle,
    val body: TextStyle,
    val bodyMedium: TextStyle,
    val rowSub: TextStyle,
    val label: TextStyle,
    val caption: TextStyle,
    val buttonWide: TextStyle,
    val buttonCompact: TextStyle,
    val transcript: TextStyle,
    val mono: TextStyle,
    val monoLarge: TextStyle,
    val scale: Float,
)

fun tigerTypography(scale: Float = 1f): TigerTypography {
    val s = scale.coerceIn(0.85f, 1.60f)
    // Preserve full ascender/descender room so Bangla glyphs never clip.
    val platform = PlatformTextStyle(includeFontPadding = true)
    val tightPlatform = PlatformTextStyle(includeFontPadding = false)
    val lineStyle = LineHeightStyle(
        alignment = LineHeightStyle.Alignment.Center,
        trim = LineHeightStyle.Trim.None,
    )
    return TigerTypography(
        title = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.SemiBold,
            fontSize = (20f * s).sp,
            lineHeight = (20f * s * 1.5f).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        pageTitle = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.SemiBold,
            fontSize = (17f * s).sp,
            lineHeight = (22f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        cardTitle = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.SemiBold,
            fontSize = (17f * s).sp,
            lineHeight = (23f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        section = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Medium,
            fontSize = (15f * s).sp,
            lineHeight = (15f * s * 1.5f).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        rowTitle = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Medium,
            fontSize = (14f * s).sp,
            lineHeight = (19f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        cardBody = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (14f * s).sp,
            lineHeight = (20f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        body = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (13f * s).sp,
            lineHeight = (13f * s * 1.5f).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        bodyMedium = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Medium,
            fontSize = (13f * s).sp,
            lineHeight = (13f * s * 1.5f).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        rowSub = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (12f * s).sp,
            lineHeight = (16f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        label = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Medium,
            fontSize = (12f * s).sp,
            lineHeight = (12f * s * 1.5f).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        caption = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (11f * s).sp,
            lineHeight = (14f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        buttonWide = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Medium,
            fontSize = (14f * s).sp,
            lineHeight = (20f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        buttonCompact = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (13f * s).sp,
            lineHeight = (16f * s).sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        transcript = TextStyle(
            fontFamily = GeistFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (16f * s).sp,
            lineHeight = (26f * s).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        mono = TextStyle(
            fontFamily = GeistMonoFontFamily,
            fontWeight = FontWeight.Normal,
            fontSize = (13f * s).sp,
            lineHeight = (13f * s * 1.5f).sp,
            platformStyle = platform,
            lineHeightStyle = lineStyle,
        ),
        monoLarge = TextStyle(
            fontFamily = GeistMonoFontFamily,
            fontWeight = FontWeight.Medium,
            fontSize = (28f * s).sp,
            lineHeight = (36f * s).sp,
            letterSpacing = 1.sp,
            platformStyle = tightPlatform,
            lineHeightStyle = lineStyle,
        ),
        scale = s,
    )
}

@Immutable
data class TigerShapes(
    val card: RoundedCornerShape = RoundedCornerShape(12.dp),
    val cardLarge: RoundedCornerShape = RoundedCornerShape(18.dp),
    val row: RoundedCornerShape = RoundedCornerShape(14.dp),
    val field: RoundedCornerShape = RoundedCornerShape(10.dp),
    val button: RoundedCornerShape = RoundedCornerShape(8.dp),
    val buttonWide: RoundedCornerShape = RoundedCornerShape(12.dp),
    val pill: RoundedCornerShape = RoundedCornerShape(6.dp),
    val key: RoundedCornerShape = RoundedCornerShape(8.dp),
    val sheet: RoundedCornerShape = RoundedCornerShape(topStart = 12.dp, topEnd = 12.dp),
    val switchTrack: RoundedCornerShape = CircleShape,
)

@Immutable
data class TigerSpacing(
    val xs: Dp = 4.dp,
    val sm: Dp = 8.dp,
    val md: Dp = 12.dp,
    val lg: Dp = 16.dp,
    val xl: Dp = 24.dp,
    val minTouch: Dp = 48.dp,
)

val LocalTigerColours = staticCompositionLocalOf {
    DefaultThemes.monsoon.colours.toComposeColours(isLight = false)
}
val LocalTigerTypography = staticCompositionLocalOf { tigerTypography(1f) }
val LocalTigerShapes = staticCompositionLocalOf { TigerShapes() }
val LocalTigerSpacing = staticCompositionLocalOf { TigerSpacing() }
val LocalTigerThemeId = staticCompositionLocalOf { TigerThemeId.MONSOON }

object TigerTheme {
    val colours: TigerColours
        @Composable
        @ReadOnlyComposable
        get() = LocalTigerColours.current

    val type: TigerTypography
        @Composable
        @ReadOnlyComposable
        get() = LocalTigerTypography.current

    val shapes: TigerShapes
        @Composable
        @ReadOnlyComposable
        get() = LocalTigerShapes.current

    val spacing: TigerSpacing
        @Composable
        @ReadOnlyComposable
        get() = LocalTigerSpacing.current

    val themeId: TigerThemeId
        @Composable
        @ReadOnlyComposable
        get() = LocalTigerThemeId.current
}

@Composable
fun TigerTheme(
    spec: TigerThemeSpec,
    textScale: Float = 1f,
    content: @Composable () -> Unit,
) {
    val colours = spec.colours.toComposeColours(spec.isLight)
    val typography = tigerTypography(textScale)
    CompositionLocalProvider(
        LocalTigerColours provides colours,
        LocalTigerTypography provides typography,
        LocalTigerShapes provides TigerShapes(),
        LocalTigerSpacing provides TigerSpacing(),
        LocalTigerThemeId provides spec.id,
        content = content,
    )
}
