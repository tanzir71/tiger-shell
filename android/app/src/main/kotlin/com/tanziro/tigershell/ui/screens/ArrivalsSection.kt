/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.tanziro.tigershell.R
import com.tanziro.tigershell.desk.ArrivalEntry
import com.tanziro.tigershell.desk.ArrivalKind
import com.tanziro.tigershell.desk.ArrivalOrigin
import com.tanziro.tigershell.desk.LocaleDigits
import com.tanziro.tigershell.ui.kit.TigerButton
import com.tanziro.tigershell.ui.kit.TigerButtonStyle
import com.tanziro.tigershell.ui.kit.TigerIcon
import com.tanziro.tigershell.ui.kit.TigerRow
import com.tanziro.tigershell.ui.kit.TigerSheet
import com.tanziro.tigershell.ui.kit.TigerSwitch
import com.tanziro.tigershell.ui.kit.TigerTile
import com.tanziro.tigershell.ui.theme.TigerTheme
import com.tanziro.tigershell.ui.theme.isBanglaLocale

@Composable
fun ArrivalsSection(
    deskConnected: Boolean,
    arrivals: List<ArrivalEntry>,
    autoKeepKinds: Set<ArrivalKind>,
    onKeepOnDesk: (String) -> Unit,
    onFetchFromDesk: (String) -> Unit,
    onAlwaysForKind: (ArrivalKind, String) -> Unit,
    onToggleAutoKeepKind: (ArrivalKind) -> Unit,
) {
    val colours = TigerTheme.colours
    var showRulesSheet by remember { mutableStateOf(false) }

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        // One-sentence rules summary row
        val ruleSummary = formatRuleSentence(autoKeepKinds)
        TigerRow(
            title = stringResource(R.string.arrivals_rules_title),
            subtitle = ruleSummary,
            leadingIcon = R.drawable.ic_list_checks,
            onClick = { showRulesSheet = true },
            trailing = {
                TigerIcon(
                    resId = R.drawable.ic_caret_right,
                    size = 18.dp,
                    tint = colours.textTertiary,
                )
            },
        )

        // Featured latest arrival not yet on both sides (matching 8.4-arrivals)
        val featured = arrivals.firstOrNull { !it.onBoth }
        if (featured != null) {
            FeaturedArrivalCard(
                entry = featured,
                deskConnected = deskConnected,
                onKeepOnDesk = { onKeepOnDesk(featured.id) },
                onFetchFromDesk = { onFetchFromDesk(featured.id) },
                onAlwaysForKind = { onAlwaysForKind(featured.kind, featured.id) },
            )
        }

        if (arrivals.isNotEmpty()) {
            BasicText(
                text = stringResource(R.string.arrivals_section_title),
                style = TigerTheme.type.label.copy(color = colours.textTertiary),
                modifier = Modifier.padding(top = 4.dp),
            )
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for (entry in arrivals) {
                    ArrivalItemRow(
                        entry = entry,
                        deskConnected = deskConnected,
                        onAction = {
                            if (entry.origin == ArrivalOrigin.DESK && !entry.onPhone) {
                                onFetchFromDesk(entry.id)
                            } else if (entry.origin == ArrivalOrigin.PHONE && !entry.onDesk) {
                                onKeepOnDesk(entry.id)
                            }
                        },
                    )
                }
            }
        }
    }

    TigerSheet(
        visible = showRulesSheet,
        title = stringResource(R.string.arrivals_rules_title),
        onDismiss = { showRulesSheet = false },
    ) {
        BasicText(
            text = stringResource(R.string.arrivals_rules_never_deletes),
            style = TigerTheme.type.body.copy(color = colours.textSecondary),
        )
        Spacer(Modifier.height(4.dp))
        val ruleItems = listOf(
            ArrivalKind.PHOTO to R.string.arrivals_rule_photos,
            ArrivalKind.PDF to R.string.arrivals_rule_pdfs,
            ArrivalKind.DOCUMENT to R.string.arrivals_rule_documents,
        )
        for ((kind, labelRes) in ruleItems) {
            val enabled = kind in autoKeepKinds
            TigerRow(
                title = stringResource(labelRes),
                onClick = { onToggleAutoKeepKind(kind) },
                trailing = {
                    TigerSwitch(
                        checked = enabled,
                        onCheckedChange = { onToggleAutoKeepKind(kind) },
                    )
                },
            )
        }
    }
}

@Composable
private fun FeaturedArrivalCard(
    entry: ArrivalEntry,
    deskConnected: Boolean,
    onKeepOnDesk: () -> Unit,
    onFetchFromDesk: () -> Unit,
    onAlwaysForKind: () -> Unit,
) {
    val colours = TigerTheme.colours
    val originLine = when (entry.origin) {
        ArrivalOrigin.DESK -> stringResource(R.string.arrivals_landed_on_desk)
        ArrivalOrigin.PHONE -> stringResource(R.string.arrivals_landed_on_phone)
    }

    TigerTile(modifier = Modifier.fillMaxWidth()) {
        BasicText(
            text = originLine,
            style = TigerTheme.type.body.copy(color = colours.textSecondary),
        )
        Spacer(Modifier.height(4.dp))
        BasicText(
            text = entry.name,
            style = TigerTheme.type.title.copy(color = colours.textPrimary),
        )
        Spacer(Modifier.height(2.dp))
        val bn = isBanglaLocale()
        BasicText(
            text = LocaleDigits.formatByteSize(entry.sizeBytes, bn),
            style = TigerTheme.type.body.copy(color = colours.textSecondary),
        )
        Spacer(Modifier.height(12.dp))

        if (entry.origin == ArrivalOrigin.DESK) {
            TigerButton(
                text = if (entry.fetching) {
                    stringResource(R.string.arrivals_fetching)
                } else {
                    stringResource(R.string.arrivals_keep_on_both)
                },
                onClick = onFetchFromDesk,
                enabled = deskConnected && !entry.fetching,
                leadingIcon = R.drawable.ic_download_simple,
                style = TigerButtonStyle.Primary,
                modifier = Modifier.fillMaxWidth(),
            )
        } else {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                TigerButton(
                    text = stringResource(R.string.arrivals_keep_on_desk),
                    onClick = onKeepOnDesk,
                    enabled = deskConnected,
                    leadingIcon = R.drawable.ic_check,
                    style = TigerButtonStyle.Primary,
                    modifier = Modifier.fillMaxWidth(),
                )
                TigerButton(
                    text = stringResource(R.string.arrivals_always_this_kind),
                    onClick = onAlwaysForKind,
                    enabled = deskConnected,
                    style = TigerButtonStyle.Quiet,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        }
    }
}

@Composable
private fun ArrivalItemRow(
    entry: ArrivalEntry,
    deskConnected: Boolean,
    onAction: () -> Unit,
) {
    val colours = TigerTheme.colours
    val iconRes = when (entry.kind) {
        ArrivalKind.PHOTO -> R.drawable.ic_image
        ArrivalKind.PDF, ArrivalKind.DOCUMENT -> R.drawable.ic_file_text
        ArrivalKind.OTHER -> R.drawable.ic_folder
    }
    val bn = isBanglaLocale()
    val sub = "${LocaleDigits.formatByteSize(entry.sizeBytes, bn)} · " + when {
        entry.onBoth -> stringResource(R.string.files_on_both)
        entry.fetching -> stringResource(R.string.arrivals_fetching)
        entry.origin == ArrivalOrigin.DESK -> stringResource(R.string.arrivals_on_desk_only)
        else -> stringResource(R.string.arrivals_on_phone_only)
    }

    TigerRow(
        title = entry.name,
        subtitle = sub,
        leadingIcon = iconRes,
        onClick = if (deskConnected && !entry.onBoth && !entry.fetching) onAction else null,
        trailing = {
            // Two marks: phone and desk — lit in stateOk only after verified SHA-256 receipt
            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                TigerIcon(
                    resId = R.drawable.ic_device_mobile,
                    contentDescription = stringResource(R.string.arrivals_mark_phone),
                    size = 18.dp,
                    tint = if (entry.onPhone) colours.stateOk else colours.lineStrong,
                )
                TigerIcon(
                    resId = R.drawable.ic_monitor,
                    contentDescription = stringResource(R.string.arrivals_mark_desk),
                    size = 18.dp,
                    tint = if (entry.onDesk) colours.stateOk else colours.lineStrong,
                )
            }
        },
    )
}

@Composable
private fun formatRuleSentence(kinds: Set<ArrivalKind>): String {
    if (kinds.isEmpty()) return stringResource(R.string.arrivals_rules_none)
    val names = buildList {
        if (ArrivalKind.PHOTO in kinds) add(stringResource(R.string.arrivals_kind_photos))
        if (ArrivalKind.PDF in kinds) add(stringResource(R.string.arrivals_kind_pdfs))
        if (ArrivalKind.DOCUMENT in kinds) add(stringResource(R.string.arrivals_kind_documents))
    }
    val joined = when (names.size) {
        1 -> names[0]
        2 -> stringResource(R.string.arrivals_join_two, names[0], names[1])
        else -> names.joinToString(", ")
    }
    return stringResource(R.string.arrivals_rule_sentence, joined)
}
