/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.service

import android.app.ActivityManager
import android.companion.CompanionDeviceManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import androidx.core.content.edit
import androidx.core.content.getSystemService

object BackgroundHelper {
    private const val PREFS_NAME = "tiger_boot_prefs"
    private const val KEY_START_ON_BOOT = "start_on_boot"

    fun isStartOnBootEnabled(context: Context): Boolean =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .getBoolean(KEY_START_ON_BOOT, false)

    fun setStartOnBootEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit {
            putBoolean(KEY_START_ON_BOOT, enabled)
        }
    }

    fun isBackgroundRestricted(context: Context): Boolean {
        val am = context.getSystemService<ActivityManager>()
        val restricted = am?.isBackgroundRestricted == true
        val pm = context.getSystemService<PowerManager>()
        val ignoringOptimizations = pm?.isIgnoringBatteryOptimizations(context.packageName) == true
        return restricted || !ignoringOptimizations
    }

    fun openBatterySettings(context: Context) {
        val candidates = listOf(
            Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS),
            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = Uri.fromParts("package", context.packageName, null)
            },
        )
        for (intent in candidates) {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            if (intent.resolveActivity(context.packageManager) != null) {
                context.startActivity(intent)
                return
            }
        }
    }

    fun observeCompanionPresenceIfAssociated(context: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S) return
        val cdm = context.getSystemService<CompanionDeviceManager>() ?: return
        runCatching {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                for (assoc in cdm.myAssociations) {
                    val mac = assoc.deviceMacAddress?.toString()
                    if (!mac.isNullOrBlank()) {
                        @Suppress("DEPRECATION")
                        cdm.startObservingDevicePresence(mac)
                    }
                }
            }
        }
    }
}
