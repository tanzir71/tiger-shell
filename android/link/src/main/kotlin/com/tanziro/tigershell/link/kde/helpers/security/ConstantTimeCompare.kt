/*
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.helpers.security.
 */
package com.tanziro.tigershell.link.kde.helpers.security

fun constantTimeCompare(a: ByteArray, b: ByteArray): Boolean {
    if (a.size != b.size) {
        return false
    }
    var result = 0
    for (i in a.indices) {
        result = result or (a[i].toInt() xor b[i].toInt())
    }
    return result == 0
}
