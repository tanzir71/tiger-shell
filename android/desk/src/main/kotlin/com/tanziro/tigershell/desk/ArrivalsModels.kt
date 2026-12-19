/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

enum class ArrivalKind(val wireName: String) {
    PHOTO("photo"),
    PDF("pdf"),
    DOCUMENT("document"),
    OTHER("file");

    companion object {
        fun fromFilenameOrKind(filename: String, rawKind: String? = null): ArrivalKind {
            when (rawKind?.lowercase()) {
                "photo", "image", "jpg", "jpeg", "png", "webp" -> return PHOTO
                "pdf" -> return PDF
                "document", "doc", "docx", "md", "txt" -> return DOCUMENT
            }
            val ext = filename.substringAfterLast('.', "").lowercase()
            return when (ext) {
                "jpg", "jpeg", "png", "webp", "heic", "gif" -> PHOTO
                "pdf" -> PDF
                "doc", "docx", "odt", "txt", "md", "csv", "xls", "xlsx" -> DOCUMENT
                else -> OTHER
            }
        }
    }
}

enum class ArrivalOrigin {
    PHONE,
    DESK,
}

/**
 * Tracks a newly landed file on either phone or desk.
 * [onPhone] and [onDesk] become true for the copied side ONLY after a verified SHA-256 receipt.
 */
data class ArrivalEntry(
    val id: String,
    val name: String,
    val sizeBytes: Long,
    val kind: ArrivalKind,
    val sha256: String,
    val origin: ArrivalOrigin,
    val timestampMs: Long = System.currentTimeMillis(),
    val uriString: String? = null,
    val onPhone: Boolean,
    val onDesk: Boolean,
    val fetching: Boolean = false,
) {
    val onBoth: Boolean get() = onPhone && onDesk
}
