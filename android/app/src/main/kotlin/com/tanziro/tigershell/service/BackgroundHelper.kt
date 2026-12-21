/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.service

import android.app.ActivityManager
import android.companion.CompanionDeviceManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import androidx.core.content.edit
import androidx.core.content.getSystemService
import java.util.Locale

object BackgroundHelper {
    private const val PREFS_NAME = "tiger_boot_prefs"
    private const val KEY_START_ON_BOOT = "start_on_boot"
    private const val KEY_SERVICE_ACTIVE = "service_active"
    private const val KEY_UNEXPECTED_STOP_OBSERVED = "unexpected_stop_observed"
    private const val KEY_BANNER_DISMISSED = "battery_banner_dismissed"

    fun isStartOnBootEnabled(context: Context): Boolean =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .getBoolean(KEY_START_ON_BOOT, false)

    fun setStartOnBootEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit {
            putBoolean(KEY_START_ON_BOOT, enabled)
        }
    }

    /**
     * Marks the link service as active. If a previous run left the flag set without
     * stopping cleanly, the phone's maker stopped the link while the screen was off.
     */
    fun onServiceStarted(context: Context) {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val wasRunning = prefs.getBoolean(KEY_SERVICE_ACTIVE, false)
        prefs.edit {
            if (wasRunning) {
                putBoolean(KEY_UNEXPECTED_STOP_OBSERVED, true)
                putBoolean(KEY_BANNER_DISMISSED, false)
            }
            putBoolean(KEY_SERVICE_ACTIVE, true)
        }
    }

    fun onServiceCleanlyStopped(context: Context) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit {
            putBoolean(KEY_SERVICE_ACTIVE, false)
        }
    }

    fun shouldShowBatteryStopBanner(context: Context): Boolean {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        if (prefs.getBoolean(KEY_BANNER_DISMISSED, false)) return false
        return prefs.getBoolean(KEY_UNEXPECTED_STOP_OBSERVED, false) && isBackgroundRestricted(context)
    }

    fun dismissBatteryStopBanner(context: Context) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit {
            putBoolean(KEY_BANNER_DISMISSED, true)
        }
    }

    fun isBackgroundRestricted(context: Context): Boolean {
        val am = context.getSystemService<ActivityManager>()
        val restricted = am?.isBackgroundRestricted == true
        val pm = context.getSystemService<PowerManager>()
        val ignoringOptimizations = pm?.isIgnoringBatteryOptimizations(context.packageName) == true
        return restricted || !ignoringOptimizations
    }

    /**
     * Opens the manufacturer's battery / background-app settings page when present,
     * falling back to Android's standard battery optimization or app details screen.
     */
    fun openBatterySettings(context: Context) {
        val maker = Build.MANUFACTURER.lowercase(Locale.ROOT)
        val oemCandidates = buildList {
            when {
                maker.contains("samsung") -> {
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.samsung.android.lool",
                                "com.samsung.android.sm.battery.ui.BatteryActivity",
                            ),
                        ),
                    )
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.samsung.android.sm",
                                "com.samsung.android.sm.battery.ui.BatteryActivity",
                            ),
                        ),
                    )
                }
                maker.contains("xiaomi") || maker.contains("redmi") || maker.contains("poco") -> {
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.miui.powerkeeper",
                                "com.miui.powerkeeper.ui.HiddenAppsConfigActivity",
                            ),
                        ).putExtra("package_name", context.packageName),
                    )
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.miui.securitycenter",
                                "com.miui.permcenter.autostart.AutoStartManagementActivity",
                            ),
                        ),
                    )
                }
                maker.contains("oneplus") -> {
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.oneplus.security",
                                "com.oneplus.security.chainlaunch.view.ChainLaunchAppListActivity",
                            ),
                        ),
                    )
                }
                maker.contains("oppo") || maker.contains("realme") -> {
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.coloros.safecenter",
                                "com.coloros.safecenter.startupapp.StartupAppListActivity",
                            ),
                        ),
                    )
                }
                maker.contains("huawei") || maker.contains("honor") -> {
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.huawei.systemmanager",
                                "com.huawei.systemmanager.startupmgr.ui.StartupNormalAppListActivity",
                            ),
                        ),
                    )
                }
                maker.contains("vivo") -> {
                    add(
                        Intent().setComponent(
                            ComponentName(
                                "com.iqoo.secure",
                                "com.iqoo.secure.ui.phoneoptimize.BgStartUpManager",
                            ),
                        ),
                    )
                }
            }
            add(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
            add(
                Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                    data = Uri.fromParts("package", context.packageName, null)
                },
            )
        }
        for (intent in oemCandidates) {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            if (intent.resolveActivity(context.packageManager) != null) {
                val started = runCatching { context.startActivity(intent) }.isSuccess
                if (started) return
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
