/*
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.helpers.
 */
package com.tanziro.tigershell.link.kde.helpers

import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream

class LineTooLongException : IOException("Line too long")

/**
 * Reads until a \n is found or if maxLineSize is reached.
 * We only check for \n line terminators because that's what the KDE Connect protocol uses.
 */
@Throws(IOException::class)
fun readLineBounded(inputStream: InputStream, maxLineSize: Int): String {
    val buffer = ByteArrayOutputStream(1024)
    while (true) {
        val b = inputStream.read()
        if (b == -1) {
            throw IOException("Stream closed")
        }
        buffer.write(b)
        if (b == '\n'.code) {
            return buffer.toString(Charsets.UTF_8.name())
        }
        if (buffer.size() >= maxLineSize) {
            throw LineTooLongException()
        }
    }
}
