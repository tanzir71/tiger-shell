/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.Settings
import androidx.annotation.DrawableRes
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskStatus
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerPageHeader
import com.tanziro.tigershell.ui.kit.TigerWideButton
import com.tanziro.tigershell.ui.kit.refineBottomInsetPadding
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale

/**
 * Full-screen permission explanation (R21.7) and previously-refused settings guidance (R21.8).
 * Shown before Android's own system permission prompt, one permission at a time, only when needed.
 */
@Composable
fun PermissionPromptScreen(
    headerTitle: String,
    deskStatus: DeskStatus,
    @DrawableRes iconRes: Int,
    iconTint: Color,
    headline: String,
    body: String,
    primaryLabel: String,
    secondaryLabel: String,
    onPrimary: () -> Unit,
    onSecondary: () -> Unit,
) {
    val colours = TigerTheme.colours
    val bn = isBanglaLocale()
    val statusText = when {
        deskStatus.latencyMs != null ->
            LocaleDigits.localize(stringResource(R.string.status_near_latency, deskStatus.latencyMs!!), bn)
        deskStatus.transport == TransportKind.WIFI -> stringResource(R.string.status_connected_wifi)
        deskStatus.transport == TransportKind.BLUETOOTH -> stringResource(R.string.status_connected_bluetooth)
        deskStatus.transport == TransportKind.BOTH -> stringResource(R.string.status_connected_both)
        else -> stringResource(R.string.status_no_desk)
    }
    val dotColour = if (deskStatus.isConnected) colours.stateOk else colours.textTertiary

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow),
    ) {
        TigerPageHeader(
            title = headerTitle,
            statusText = statusText,
            statusDotColour = dotColour,
        )

        Box(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 36.dp),
            contentAlignment = Alignment.Center,
        ) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                TigerIcon(
                    resId = iconRes,
                    size = 30.dp,
                    tint = iconTint,
                )
                Spacer(Modifier.height(20.dp))
                BasicText(
                    text = headline,
                    style = TigerTheme.type.cardTitle.copy(
                        color = colours.textPrimary,
                        textAlign = TextAlign.Center,
                    ),
                )
                Spacer(Modifier.height(10.dp))
                BasicText(
                    text = body,
                    style = TigerTheme.type.cardBody.copy(
                        color = colours.textSecondary,
                        textAlign = TextAlign.Center,
                    ),
                )
            }
        }

        val bottomPad = refineBottomInsetPadding(16.dp)
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = bottomPad),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            TigerWideButton(
                text = primaryLabel,
                onClick = onPrimary,
                primary = true,
            )
            TigerWideButton(
                text = secondaryLabel,
                onClick = onSecondary,
                primary = false,
            )
        }
    }
}

fun openAppPermissionsSettings(context: Context) {
    val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
        data = Uri.fromParts("package", context.packageName, null)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    }
    runCatching { context.startActivity(intent) }
}
