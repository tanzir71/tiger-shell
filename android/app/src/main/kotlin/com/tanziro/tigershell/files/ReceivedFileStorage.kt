/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.files

import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.webkit.MimeTypeMap
import androidx.annotation.RequiresApi
import androidx.core.content.FileProvider
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.InputStream
import java.security.MessageDigest

data class SavedFileResult(
    val uri: Uri,
    val finalName: String,
    val sizeBytes: Long,
    val sha256: String,
    val mimeType: String,
)

object ReceivedFileStorage {
    private const val SUBFOLDER = "Tiger Shell"
    private const val BUFFER_SIZE = 64 * 1024

    fun sanitizeFilename(raw: String): String {
        val base = raw.substringAfterLast('/').substringAfterLast('\\').trim()
        val safe = base.replace(Regex("[\\u0000-\\u001F:*?\"<>|]"), "_")
        return safe.ifBlank { "file" }
    }

    fun mimeTypeFor(filename: String): String {
        val ext = filename.substringAfterLast('.', "").lowercase()
        if (ext.isEmpty()) return "application/octet-stream"
        return MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "application/octet-stream"
    }

    fun numberedCandidate(baseName: String, index: Int): String {
        if (index <= 0) return baseName
        val dot = baseName.lastIndexOf('.')
        return if (dot > 0) {
            "${baseName.substring(0, dot)} ($index)${baseName.substring(dot)}"
        } else {
            "$baseName ($index)"
        }
    }

    /**
     * Streams [input] into Downloads/Tiger Shell as pending first, publishing only when complete.
     * Removes partial files if the stream ends early or throws.
     */
    @Throws(IOException::class)
    fun saveStream(
        context: Context,
        rawFilename: String,
        expectedSize: Long,
        input: InputStream,
        onProgress: (Int) -> Unit,
    ): SavedFileResult {
        val cleanName = sanitizeFilename(rawFilename)
        val mime = mimeTypeFor(cleanName)
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            saveViaMediaStore(context, cleanName, mime, expectedSize, input, onProgress)
        } else {
            saveLegacyApi28(context, cleanName, mime, expectedSize, input, onProgress)
        }
    }

    @RequiresApi(Build.VERSION_CODES.Q)
    private fun saveViaMediaStore(
        context: Context,
        cleanName: String,
        mime: String,
        expectedSize: Long,
        input: InputStream,
        onProgress: (Int) -> Unit,
    ): SavedFileResult {
        val resolver = context.contentResolver
        val relPath = "${Environment.DIRECTORY_DOWNLOADS}/$SUBFOLDER"
        val uniqueName = findUniqueMediaStoreName(context, relPath, cleanName)

        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, uniqueName)
            put(MediaStore.MediaColumns.MIME_TYPE, mime)
            put(MediaStore.MediaColumns.RELATIVE_PATH, relPath)
            put(MediaStore.MediaColumns.IS_PENDING, 1)
        }

        val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
            ?: throw IOException("Could not create MediaStore entry in Downloads/$SUBFOLDER")

        try {
            val digest = MessageDigest.getInstance("SHA-256")
            var written = 0L
            val buffer = ByteArray(BUFFER_SIZE)
            var lastReportedPct = -1

            resolver.openOutputStream(uri)?.use { out ->
                while (true) {
                    val read = input.read(buffer)
                    if (read == -1) break
                    out.write(buffer, 0, read)
                    digest.update(buffer, 0, read)
                    written += read
                    if (expectedSize > 0) {
                        val pct = ((100 * written) / expectedSize).toInt().coerceIn(0, 100)
                        if (pct != lastReportedPct) {
                            lastReportedPct = pct
                            onProgress(pct)
                        }
                    }
                }
                out.flush()
            } ?: throw IOException("Could not open MediaStore output stream")

            if (expectedSize > 0 && written != expectedSize) {
                throw IOException("Transfer ended early ($written of $expectedSize bytes)")
            }

            val publish = ContentValues().apply {
                put(MediaStore.MediaColumns.IS_PENDING, 0)
            }
            resolver.update(uri, publish, null, null)
            onProgress(100)

            return SavedFileResult(
                uri = uri,
                finalName = uniqueName,
                sizeBytes = written,
                sha256 = digest.digest().toHex(),
                mimeType = mime,
            )
        } catch (e: Exception) {
            runCatching { resolver.delete(uri, null, null) }
            if (e is IOException) throw e
            throw IOException("Failed receiving $uniqueName", e)
        }
    }

    @RequiresApi(Build.VERSION_CODES.Q)
    private fun findUniqueMediaStoreName(context: Context, relPath: String, baseName: String): String {
        val resolver = context.contentResolver
        val existing = HashSet<String>()
        val projection = arrayOf(MediaStore.MediaColumns.DISPLAY_NAME)
        val selection = "${MediaStore.MediaColumns.RELATIVE_PATH} LIKE ?"
        val args = arrayOf("$relPath%")
        val ignored = runCatching {
            resolver.query(
                MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                projection,
                selection,
                args,
                null,
            )?.use { cursor ->
                val idx = cursor.getColumnIndex(MediaStore.MediaColumns.DISPLAY_NAME)
                while (cursor.moveToNext()) {
                    if (idx >= 0 && !cursor.isNull(idx)) {
                        existing.add(cursor.getString(idx).lowercase())
                    }
                }
            }
        }
        ignored.exceptionOrNull()
        var idx = 0
        while (idx < 1000) {
            val candidate = numberedCandidate(baseName, idx)
            if (candidate.lowercase() !in existing) return candidate
            idx++
        }
        return "${System.currentTimeMillis()}_$baseName"
    }

    private fun saveLegacyApi28(
        context: Context,
        cleanName: String,
        mime: String,
        expectedSize: Long,
        input: InputStream,
        onProgress: (Int) -> Unit,
    ): SavedFileResult {
        val baseDir = File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), SUBFOLDER)
        if (!baseDir.exists()) baseDir.mkdirs()

        var idx = 0
        var target = File(baseDir, cleanName)
        while (target.exists() && idx < 1000) {
            idx++
            target = File(baseDir, numberedCandidate(cleanName, idx))
        }
        val partFile = File(baseDir, ".${target.name}.part")
        try {
            val digest = MessageDigest.getInstance("SHA-256")
            var written = 0L
            val buffer = ByteArray(BUFFER_SIZE)
            var lastReportedPct = -1

            FileOutputStream(partFile).use { out ->
                while (true) {
                    val read = input.read(buffer)
                    if (read == -1) break
                    out.write(buffer, 0, read)
                    digest.update(buffer, 0, read)
                    written += read
                    if (expectedSize > 0) {
                        val pct = ((100 * written) / expectedSize).toInt().coerceIn(0, 100)
                        if (pct != lastReportedPct) {
                            lastReportedPct = pct
                            onProgress(pct)
                        }
                    }
                }
                out.flush()
            }

            if (expectedSize > 0 && written != expectedSize) {
                throw IOException("Transfer ended early ($written of $expectedSize bytes)")
            }

            if (!partFile.renameTo(target)) {
                throw IOException("Could not finalize ${target.name}")
            }
            onProgress(100)

            val uri = FileProvider.getUriForFile(context, "${context.packageName}.files", target)
            return SavedFileResult(
                uri = uri,
                finalName = target.name,
                sizeBytes = written,
                sha256 = digest.digest().toHex(),
                mimeType = mime,
            )
        } catch (e: Exception) {
            partFile.delete()
            if (e is IOException) throw e
            throw IOException("Failed receiving ${target.name}", e)
        }
    }

    fun openFile(context: Context, uri: Uri, mimeType: String?) {
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, mimeType ?: "*/*")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        runCatching { context.startActivity(intent) }
    }

    fun shareFile(context: Context, uri: Uri, mimeType: String?) {
        val share = Intent(Intent.ACTION_SEND).apply {
            type = mimeType ?: "*/*"
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        val chooser = Intent.createChooser(share, null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        runCatching { context.startActivity(chooser) }
    }

    fun deleteFile(context: Context, uri: Uri): Boolean {
        return runCatching { context.contentResolver.delete(uri, null, null) > 0 }.getOrDefault(false)
    }

    fun sha256OfUri(context: Context, uri: Uri): String? {
        return runCatching {
            val digest = MessageDigest.getInstance("SHA-256")
            val buf = ByteArray(BUFFER_SIZE)
            context.contentResolver.openInputStream(uri)?.use { stream ->
                while (true) {
                    val read = stream.read(buf)
                    if (read == -1) break
                    digest.update(buf, 0, read)
                }
            } ?: return null
            digest.digest().toHex()
        }.getOrNull()
    }

    private fun ByteArray.toHex(): String = joinToString("") { "%02x".format(it) }
}
