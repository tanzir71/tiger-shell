/*
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.helpers.
 */
package com.tanziro.tigershell.link.kde.helpers

import java.io.Closeable
import java.io.IOException

fun Closeable.closeSafe() {
    try {
        close()
    } catch (_: IOException) {
    }
}
