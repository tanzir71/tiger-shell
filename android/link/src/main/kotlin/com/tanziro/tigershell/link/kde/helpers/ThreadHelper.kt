/*
 * SPDX-FileCopyrightText: 2025 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged and removed BuildConfig debug assertions.
 */
package com.tanziro.tigershell.link.kde.helpers

import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

object ThreadHelper {
    private val executor: ExecutorService = Executors.newCachedThreadPool()

    fun runOnNewThread(command: Runnable) = executor.execute(command)
}
