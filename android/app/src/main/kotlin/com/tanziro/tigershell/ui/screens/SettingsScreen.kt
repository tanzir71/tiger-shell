/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import androidx.appcompat.app.AppCompatDelegate
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.core.os.LocaleListCompat
import com.tanziro.tigershell.BuildConfig
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.DeskFeatureFlags
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.desk.ThemeSelection
import com.tanziro.tigershell.desk.TrackpadSettings
import com.tanziro.tigershell.link.DeskConnectionState
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerNotice
import com.tanziro.tigershell.ui.kit.TigerNoticeTone
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerSheet
import com.tanziro.tigershell.ui.kit.TigerSwitch
import com.tanziro.tigershell.ui.kit.TigerTile
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale

@Composable
fun SettingsScreen(
    pairedDesks: List<DeskConnectionState>,
    deskFeaturesMap: Map<String, DeskFeatureFlags>,
    onUpdateDeskFeatures: (String, DeskFeatureFlags) -> Unit,
    onForgetDesk: (String) -> Unit,
    themeSelection: ThemeSelection,
    onSelectTheme: (ThemeSelection) -> Unit,
    startOnBoot: Boolean,
    onSetStartOnBoot: (Boolean) -> Unit,
    trackpadSettings: TrackpadSettings,
    onUpdateTrackpadSettings: (TrackpadSettings) -> Unit,
    onOpenFindDesk: () -> Unit,
    onClose: () -> Unit,
) {
    val colours = TigerTheme.colours
    var expandedDeskId by remember { mutableStateOf(pairedDesks.firstOrNull()?.deviceId) }
    var deskPendingForget by remember { mutableStateOf<DeskConnectionState?>(null) }
    var showLicencesSheet by remember { mutableStateOf(false) }

    val currentLocaleTag = remember {
        AppCompatDelegate.getApplicationLocales().toLanguageTags()
    }
    var selectedLangTag by remember { mutableStateOf(currentLocaleTag) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colours.surfaceWindow)
            .windowInsetsPadding(WindowInsets.statusBars)
            .windowInsetsPadding(WindowInsets.navigationBars),
    ) {
        // Header
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            BasicText(
                text = stringResource(R.string.settings_title),
                style = TigerTheme.type.title.copy(color = colours.textPrimary),
                modifier = Modifier.weight(1f),
            )
            Box(
                modifier = Modifier
                    .defaultMinSize(minWidth = 48.dp, minHeight = 48.dp)
                    .clip(TigerTheme.shapes.button)
                    .background(colours.surfaceRaised)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = onClose,
                    ),
                contentAlignment = Alignment.Center,
            ) {
                TigerIcon(
                    resId = R.drawable.ic_x,
                    contentDescription = stringResource(R.string.action_close),
                    size = 20.dp,
                    tint = colours.textPrimary,
                )
            }
        }

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            // 1. Paired desks (per-desk switches + Forget this desk)
            BasicText(
                text = stringResource(R.string.settings_paired_desks_section),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
            )
            if (pairedDesks.isEmpty()) {
                TigerNotice(
                    title = stringResource(R.string.desk_pair_notice_title),
                    body = stringResource(R.string.desk_pair_notice_body),
                    tone = TigerNoticeTone.Neutral,
                    actions = {
                        TigerButton(
                            text = stringResource(R.string.desk_find_action),
                            onClick = {
                                onClose()
                                onOpenFindDesk()
                            },
                            style = TigerButtonStyle.Primary,
                        )
                    },
                )
            } else {
                for (desk in pairedDesks) {
                    val isExpanded = expandedDeskId == desk.deviceId
                    val flags = deskFeaturesMap[desk.deviceId] ?: DeskFeatureFlags()
                    val statusSub = if (desk.isReachable) {
                        stringResource(R.string.find_desk_paired_reachable)
                    } else {
                        stringResource(R.string.settings_desk_offline)
                    }

                    TigerRow(
                        title = desk.name,
                        subtitle = statusSub,
                        leadingIcon = R.drawable.ic_monitor,
                        selected = isExpanded,
                        onClick = {
                            expandedDeskId = if (isExpanded) null else desk.deviceId
                        },
                        trailing = {
                            TigerIcon(
                                resId = if (isExpanded) R.drawable.ic_caret_down else R.drawable.ic_caret_right,
                                size = 18.dp,
                                tint = colours.textTertiary,
                            )
                        },
                    )

                    if (isExpanded) {
                        TigerTile(modifier = Modifier.fillMaxWidth()) {
                            BasicText(
                                text = stringResource(R.string.settings_off_both_ways),
                                style = TigerTheme.type.body.copy(color = colours.textSecondary),
                            )
                            Spacer(Modifier.height(10.dp))
                            FeatureSwitchLine(
                                title = stringResource(R.string.settings_feat_trackpad),
                                checked = flags.trackpadAndTyping,
                                onToggle = {
                                    onUpdateDeskFeatures(desk.deviceId, flags.copy(trackpadAndTyping = it))
                                },
                            )
                            FeatureSwitchLine(
                                title = stringResource(R.string.settings_feat_clipboard),
                                checked = flags.clipboard,
                                onToggle = {
                                    onUpdateDeskFeatures(desk.deviceId, flags.copy(clipboard = it))
                                },
                            )
                            FeatureSwitchLine(
                                title = stringResource(R.string.settings_feat_files),
                                checked = flags.files,
                                onToggle = {
                                    onUpdateDeskFeatures(desk.deviceId, flags.copy(files = it))
                                },
                            )
                            FeatureSwitchLine(
                                title = stringResource(R.string.settings_feat_notices),
                                checked = flags.notices,
                                onToggle = {
                                    onUpdateDeskFeatures(desk.deviceId, flags.copy(notices = it))
                                },
                            )
                            FeatureSwitchLine(
                                title = stringResource(R.string.settings_feat_microphone),
                                checked = flags.microphone,
                                onToggle = {
                                    onUpdateDeskFeatures(desk.deviceId, flags.copy(microphone = it))
                                },
                            )
                            Spacer(Modifier.height(10.dp))
                            TigerButton(
                                text = stringResource(R.string.settings_forget_desk),
                                onClick = { deskPendingForget = desk },
                                style = TigerButtonStyle.Stop,
                                leadingIcon = R.drawable.ic_trash,
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
            }

            // 2. Theme (same as the desk, or one of four)
            BasicText(
                text = stringResource(R.string.theme_section_title),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 6.dp),
            )
            val themeOptions = listOf(
                Triple(ThemeSelection.FOLLOW_DESK, R.string.theme_follow_desk, R.string.theme_follow_desk_sub),
                Triple(ThemeSelection.MONSOON, R.string.theme_monsoon, R.string.theme_monsoon_line),
                Triple(ThemeSelection.PADMA, R.string.theme_padma, R.string.theme_padma_line),
                Triple(ThemeSelection.JONAKI, R.string.theme_jonaki, R.string.theme_jonaki_line),
                Triple(ThemeSelection.NEEL, R.string.theme_neel, R.string.theme_neel_line),
            )
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for ((selection, titleRes, subRes) in themeOptions) {
                    val isSelected = themeSelection == selection
                    TigerRow(
                        title = stringResource(titleRes),
                        subtitle = stringResource(subRes),
                        leadingIcon = R.drawable.ic_palette,
                        selected = isSelected,
                        onClick = { onSelectTheme(selection) },
                        trailing = {
                            if (isSelected) {
                                TigerIcon(
                                    resId = R.drawable.ic_check,
                                    size = 18.dp,
                                    tint = colours.accentBase,
                                )
                            }
                        },
                    )
                }
            }

            // 3. Start by itself
            BasicText(
                text = stringResource(R.string.settings_startup_section),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 6.dp),
            )
            TigerRow(
                title = stringResource(R.string.setting_start_on_boot),
                subtitle = stringResource(R.string.setting_start_on_boot_sub),
                leadingIcon = R.drawable.ic_power,
                onClick = { onSetStartOnBoot(!startOnBoot) },
                trailing = {
                    TigerSwitch(
                        checked = startOnBoot,
                        onCheckedChange = onSetStartOnBoot,
                    )
                },
            )

            // 4. Trackpad settings
            BasicText(
                text = stringResource(R.string.trackpad_settings_title),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 6.dp),
            )
            TrackpadSettingsContent(
                settings = trackpadSettings,
                onUpdate = onUpdateTrackpadSettings,
            )

            // 5. Language (works with Android per-app language setting)
            BasicText(
                text = stringResource(R.string.settings_language_section),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 6.dp),
            )
            val langChoices = listOf(
                "" to R.string.settings_lang_system,
                "en" to R.string.settings_lang_english,
                "bn" to R.string.settings_lang_bangla,
            )
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for ((tag, labelRes) in langChoices) {
                    val active = (tag.isEmpty() && selectedLangTag.isEmpty()) ||
                        (tag.isNotEmpty() && selectedLangTag.startsWith(tag))
                    TigerRow(
                        title = stringResource(labelRes),
                        leadingIcon = R.drawable.ic_globe,
                        selected = active,
                        onClick = {
                            selectedLangTag = tag
                            val list = if (tag.isEmpty()) {
                                LocaleListCompat.getEmptyLocaleList()
                            } else {
                                LocaleListCompat.forLanguageTags(tag)
                            }
                            AppCompatDelegate.setApplicationLocales(list)
                        },
                        trailing = {
                            if (active) {
                                TigerIcon(
                                    resId = R.drawable.ic_check,
                                    size = 18.dp,
                                    tint = colours.accentBase,
                                )
                            }
                        },
                    )
                }
            }

            // 6. Licences & version
            BasicText(
                text = stringResource(R.string.settings_about_section),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 6.dp),
            )
            TigerRow(
                title = stringResource(R.string.settings_licences_title),
                subtitle = stringResource(R.string.settings_licences_sub),
                leadingIcon = R.drawable.ic_book_open,
                onClick = { showLicencesSheet = true },
                trailing = {
                    TigerIcon(
                        resId = R.drawable.ic_caret_right,
                        size = 18.dp,
                        tint = colours.textTertiary,
                    )
                },
            )
            val bn = isBanglaLocale()
            TigerRow(
                title = stringResource(R.string.desk_version_label),
                subtitle = LocaleDigits.localize(
                    stringResource(
                        R.string.settings_version_detail,
                        BuildConfig.VERSION_NAME,
                        BuildConfig.VERSION_CODE,
                    ),
                    bn,
                ),
                leadingIcon = R.drawable.ic_info,
            )

            Spacer(Modifier.height(16.dp))
        }
    }

    // Confirm forget desk sheet
    val pending = deskPendingForget
    TigerSheet(
        visible = pending != null,
        title = stringResource(R.string.settings_forget_desk),
        onDismiss = { deskPendingForget = null },
    ) {
        if (pending != null) {
            BasicText(
                text = stringResource(R.string.settings_forget_confirm_body, pending.name),
                style = TigerTheme.type.body.copy(color = colours.textSecondary),
            )
            Spacer(Modifier.height(8.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                TigerButton(
                    text = stringResource(R.string.action_cancel),
                    onClick = { deskPendingForget = null },
                    style = TigerButtonStyle.Quiet,
                    modifier = Modifier.weight(1f),
                )
                TigerButton(
                    text = stringResource(R.string.settings_forget_desk),
                    onClick = {
                        val id = pending.deviceId
                        deskPendingForget = null
                        onForgetDesk(id)
                    },
                    style = TigerButtonStyle.Stop,
                    modifier = Modifier.weight(1f),
                )
            }
        }
    }

    // Licences sheet with explicit KDE Connect credit
    TigerSheet(
        visible = showLicencesSheet,
        title = stringResource(R.string.settings_licences_title),
        onDismiss = { showLicencesSheet = false },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            TigerTile(modifier = Modifier.fillMaxWidth()) {
                BasicText(
                    text = stringResource(R.string.licence_tiger_title),
                    style = TigerTheme.type.section.copy(color = colours.textPrimary),
                )
                Spacer(Modifier.height(4.dp))
                BasicText(
                    text = stringResource(R.string.licence_tiger_body),
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                )
            }
            TigerTile(modifier = Modifier.fillMaxWidth()) {
                BasicText(
                    text = stringResource(R.string.licence_kde_title),
                    style = TigerTheme.type.section.copy(color = colours.textPrimary),
                )
                Spacer(Modifier.height(4.dp))
                BasicText(
                    text = stringResource(R.string.licence_kde_body),
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                )
            }
            TigerTile(modifier = Modifier.fillMaxWidth()) {
                BasicText(
                    text = stringResource(R.string.licence_other_title),
                    style = TigerTheme.type.section.copy(color = colours.textPrimary),
                )
                Spacer(Modifier.height(4.dp))
                BasicText(
                    text = stringResource(R.string.licence_other_body),
                    style = TigerTheme.type.body.copy(color = colours.textSecondary),
                )
            }
        }
    }
}

@Composable
private fun FeatureSwitchLine(
    title: String,
    checked: Boolean,
    onToggle: (Boolean) -> Unit,
) {
    val colours = TigerTheme.colours
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = { onToggle(!checked) },
            )
            .padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BasicText(
            text = title,
            style = TigerTheme.type.section.copy(color = colours.textPrimary),
            modifier = Modifier.weight(1f),
        )
        TigerSwitch(
            checked = checked,
            onCheckedChange = onToggle,
        )
    }
}
