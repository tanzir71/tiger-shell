/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import com.tanziro.tigershell.files.ReceivedFileStorage
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.OutputStream
import java.nio.file.Files
import java.security.MessageDigest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class StorageAndTransferTest {

    @Test
    fun sanitizeFilenameStripsPathsAndIllegalCharacters() {
        assertEquals("report.pdf", ReceivedFileStorage.sanitizeFilename("../../secret/report.pdf"))
        assertEquals("a_b_c.txt", ReceivedFileStorage.sanitizeFilename("a:b*c.txt"))
        assertEquals("file", ReceivedFileStorage.sanitizeFilename("   "))
    }

    @Test
    fun numberedCandidatePreservesExtensions() {
        assertEquals("photo.jpg", ReceivedFileStorage.numberedCandidate("photo.jpg", 0))
        assertEquals("photo (1).jpg", ReceivedFileStorage.numberedCandidate("photo.jpg", 1))
        assertEquals("README (2)", ReceivedFileStorage.numberedCandidate("README", 2))
    }

    @Test
    fun copyStreamWithSha256VerifiesCompleteStream() {
        val data = ByteArray(256 * 1024) { (it * 13).toByte() }
        val expectedSha = MessageDigest.getInstance("SHA-256").digest(data).joinToString("") { "%02x".format(it) }
        val out = ByteArrayOutputStream()
        val progressSteps = mutableListOf<Int>()

        val (written, sha) = ReceivedFileStorage.copyStreamWithSha256(
            input = ByteArrayInputStream(data),
            output = out,
            expectedSize = data.size.toLong(),
            onProgress = { progressSteps.add(it) },
        )

        assertEquals(data.size.toLong(), written)
        assertEquals(expectedSha, sha)
        assertEquals(100, progressSteps.last())
    }

    @Test
    fun copyStreamWithSha256ThrowsOnEarlyDrop() {
        val partial = ByteArray(40 * 1024) { 7 }
        val out = ByteArrayOutputStream()

        assertFailsWith<IOException> {
            ReceivedFileStorage.copyStreamWithSha256(
                input = ByteArrayInputStream(partial),
                output = out,
                expectedSize = 100 * 1024L,
            )
        }
    }

    @Test
    fun copyStreamWithSha256PropagatesStorageFullAndLeavesNoPartialFile() {
        val tmpDir = Files.createTempDirectory("tiger-enospc-").toFile()
        try {
            val partFile = File(tmpDir, ".video.mp4.part")
            val targetFile = File(tmpDir, "video.mp4")
            val quotaBytes = 96 * 1024L
            val input = ByteArrayInputStream(ByteArray(256 * 1024) { 42 })

            val fullDiskOut = object : OutputStream() {
                private val delegate = FileOutputStream(partFile)
                private var written = 0L

                override fun write(b: Int) = write(byteArrayOf(b.toByte()), 0, 1)

                override fun write(b: ByteArray, off: Int, len: Int) {
                    if (written + len > quotaBytes) {
                        throw IOException("No space left on device")
                    }
                    delegate.write(b, off, len)
                    written += len
                }

                override fun flush() = delegate.flush()
                override fun close() = delegate.close()
            }

            assertFailsWith<IOException> {
                try {
                    fullDiskOut.use { out ->
                        ReceivedFileStorage.copyStreamWithSha256(
                            input = input,
                            output = out,
                            expectedSize = 256 * 1024L,
                        )
                    }
                } catch (e: IOException) {
                    partFile.delete()
                    throw e
                }
            }

            assertFalse(partFile.exists(), "Partial .part file must be deleted on ENOSPC")
            assertFalse(targetFile.exists(), "Final target file must never appear on ENOSPC")
            assertTrue(tmpDir.listFiles().isNullOrEmpty(), "Destination folder must stay clean")
        } finally {
            tmpDir.deleteRecursively()
        }
    }
}
