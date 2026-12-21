/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.doubleOrNull
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.longOrNull
import kotlinx.serialization.json.put
import java.util.Base64
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.min

object PhoneExtrasProtocol {
    const val VERSION = 1
    const val MAX_REQUEST_BYTES = 4096
    const val MAX_RESPONSE_BYTES = 65536
    const val MAX_CHUNK_BYTES = 36 * 1024 // 36864
    const val MAX_REQUEST_ID = 9_007_199_254_740_991L // 2^53 - 1
    const val MAX_VIEW_WIDTH = 1280
    const val MAX_VIEW_HEIGHT = 800
    const val BLUETOOTH_DESKTOP_WAIT_BYTES = 10L * 1024L * 1024L

    val FOLDER_FILENAME_REGEX = Regex("^tiger-folder-[0-9]{1,16}\\.json$")
    val VIEW_FILENAME_REGEX = Regex("^tiger-view-[0-9]{1,16}\\.json$")
    private val HEX64_REGEX = Regex("^[0-9a-f]{64}$")

    private val json = Json { ignoreUnknownKeys = true }
    private val filenameCounter = AtomicLong(System.currentTimeMillis() * 1000L)

    fun isFolderControlFile(name: String): Boolean = FOLDER_FILENAME_REGEX.matches(name)
    fun isViewControlFile(name: String): Boolean = VIEW_FILENAME_REGEX.matches(name)

    fun nextFolderFilename(): String {
        val n = filenameCounter.incrementAndGet().coerceIn(1L, 9_999_999_999_999_999L)
        return "tiger-folder-$n.json"
    }

    fun nextViewFilename(): String {
        val n = filenameCounter.incrementAndGet().coerceIn(1L, 9_999_999_999_999_999L)
        return "tiger-view-$n.json"
    }

    fun sanitizeLeafName(raw: String): String {
        val leaf = raw
            .replace('\\', '/')
            .substringAfterLast('/')
            .filter { ch -> ch >= ' ' && ch != '\u007f' }
            .trim()
            .trimStart('.')
            .replace("..", "_")
            .trim()
        val candidate = if (leaf.isEmpty() || leaf == "." || leaf == "..") "file" else leaf
        val bytes = candidate.toByteArray(Charsets.UTF_8)
        if (bytes.size <= 255) return candidate
        // Truncate safely on a UTF-8 character boundary
        val sb = StringBuilder()
        var used = 0
        for (ch in candidate) {
            val cb = ch.toString().toByteArray(Charsets.UTF_8).size
            if (used + cb > 255) break
            sb.append(ch)
            used += cb
        }
        return sb.toString().ifBlank { "file" }
    }

    fun decodeStrictBase64(raw: String, maxBytes: Int): ByteArray? {
        if (raw.isEmpty()) return ByteArray(0)
        // Standard base64 only: reject whitespace or URL-safe characters
        for (ch in raw) {
            val ok = (ch in 'A'..'Z') || (ch in 'a'..'z') || (ch in '0'..'9') || ch == '+' || ch == '/' || ch == '='
            if (!ok) return null
        }
        val decoded = runCatching { Base64.getDecoder().decode(raw) }.getOrNull() ?: return null
        if (decoded.size > maxBytes) return null
        return decoded
    }

    // ---- X10 Folder codecs ----

    fun encodeFolderRequest(req: FolderRequest): ByteArray {
        require(req.request in 0L..MAX_REQUEST_ID) { "request id out of range" }
        val obj = buildJsonObject {
            put("v", VERSION)
            put("request", req.request)
            when (req) {
                is FolderRequest.ListItems -> {
                    put("op", "list")
                    if (req.id.isNotEmpty()) put("id", req.id)
                    if (req.offset > 0) put("offset", req.offset)
                }
                is FolderRequest.Get -> {
                    put("op", "get")
                    put("id", req.id)
                    if (!req.group.isNullOrEmpty() && req.group != req.id) {
                        put("group", req.group)
                    }
                }
                is FolderRequest.Read -> {
                    put("op", "read")
                    put("id", req.id)
                    put("offset", req.offset)
                    if (!req.group.isNullOrEmpty() && req.group != req.id) {
                        put("group", req.group)
                    }
                }
                is FolderRequest.Stop -> {
                    put("op", "stop")
                    put("id", req.id)
                }
            }
        }
        val bytes = obj.toString().toByteArray(Charsets.UTF_8)
        require(bytes.size <= MAX_REQUEST_BYTES) { "Folder request exceeds $MAX_REQUEST_BYTES bytes" }
        return bytes
    }

    fun decodeFolderReply(bytes: ByteArray): FolderReply? {
        if (bytes.isEmpty() || bytes.size > MAX_RESPONSE_BYTES) return null
        val root = runCatching { json.parseToJsonElement(bytes.toString(Charsets.UTF_8)).jsonObject }
            .getOrNull() ?: return null
        val v = root.strictInt("v") ?: return null
        if (v != VERSION) return null
        val request = root.strictLong("request") ?: return null
        if (request !in 0L..MAX_REQUEST_ID) return null
        val op = root.strictString("op") ?: return null

        return when (op) {
            "list" -> {
                val rawItems = root["items"] as? JsonArray ?: return null
                val items = ArrayList<SharedFolderItem>(rawItems.size)
                for (el in rawItems) {
                    val obj = el as? JsonObject ?: return null
                    val id = obj.strictString("id")?.takeIf { it.isNotEmpty() } ?: return null
                    val name = obj.strictString("name")?.takeIf { it.isNotEmpty() } ?: return null
                    val folder = obj.strictBoolean("folder") ?: return null
                    val size = obj.strictLong("size")?.takeIf { it >= 0L } ?: return null
                    val count = obj.strictInt("count")?.takeIf { it >= 0 } ?: 0
                    items.add(SharedFolderItem(id = id, name = name, folder = folder, size = size, count = count))
                }
                val nextEl = root["next"]
                val nextOffset = when (nextEl) {
                    null, is JsonNull -> null
                    is JsonPrimitive -> nextEl.intOrNull?.takeIf { it >= 0 } ?: return null
                    else -> return null
                }
                FolderReply.ListReply(request = request, items = items, next = nextOffset)
            }
            "ready" -> {
                val size = root.strictLong("size")?.takeIf { it >= 0L } ?: return null
                val folder = root.strictBoolean("folder") ?: return null
                FolderReply.Ready(request = request, size = size, folder = folder)
            }
            "wait" -> FolderReply.Wait(request = request)
            "data" -> {
                val offset = root.strictLong("offset")?.takeIf { it >= 0L } ?: return null
                val data = root.strictString("data") ?: return null
                val eof = root.strictBoolean("eof") ?: return null
                val sha256 = root.optionalString("sha256")
                if (eof) {
                    if (sha256 == null || !HEX64_REGEX.matches(sha256)) return null
                }
                FolderReply.Data(
                    request = request,
                    offset = offset,
                    dataBase64 = data,
                    eof = eof,
                    sha256 = sha256,
                )
            }
            "stopped" -> FolderReply.Stopped(request = request)
            "refresh" -> FolderReply.Refresh(request = request)
            else -> null
        }
    }

    // ---- X11 View codecs ----

    fun encodeViewRequest(req: ViewRequest): ByteArray {
        require(req.request in 0L..MAX_REQUEST_ID) { "request id out of range" }
        val obj = buildJsonObject {
            put("v", VERSION)
            put("request", req.request)
            when (req) {
                is ViewRequest.Open -> put("op", "open")
                is ViewRequest.Next -> {
                    put("op", "next")
                    put("session", req.session)
                }
                is ViewRequest.Press -> {
                    require(req.button == "left" || req.button == "right") { "Invalid button" }
                    require(req.x >= 0.0 && req.x < 1.0 && req.y >= 0.0 && req.y < 1.0) { "Coordinates out of [0,1)" }
                    put("op", "press")
                    put("session", req.session)
                    put("frame", req.frame)
                    put("button", req.button)
                    put("x", req.x)
                    put("y", req.y)
                }
                is ViewRequest.Done -> {
                    put("op", "done")
                    put("session", req.session)
                }
            }
        }
        val bytes = obj.toString().toByteArray(Charsets.UTF_8)
        require(bytes.size <= MAX_REQUEST_BYTES) { "View request exceeds $MAX_REQUEST_BYTES bytes" }
        return bytes
    }

    fun decodeViewReply(bytes: ByteArray): ViewReply? {
        if (bytes.isEmpty() || bytes.size > MAX_RESPONSE_BYTES) return null
        val root = runCatching { json.parseToJsonElement(bytes.toString(Charsets.UTF_8)).jsonObject }
            .getOrNull() ?: return null
        val v = root.strictInt("v") ?: return null
        if (v != VERSION) return null
        val request = root.strictLong("request") ?: return null
        if (request !in 0L..MAX_REQUEST_ID) return null
        val op = root.strictString("op") ?: return null

        return when (op) {
            "pending" -> {
                val session = root.strictString("session")?.takeIf { it.isNotEmpty() } ?: return null
                ViewReply.Pending(request = request, session = session)
            }
            "picture" -> {
                val session = root.strictString("session")?.takeIf { it.isNotEmpty() } ?: return null
                val frame = root.strictString("frame")?.takeIf { it.isNotEmpty() } ?: return null
                val width = root.strictInt("width")?.takeIf { it in 1..MAX_VIEW_WIDTH } ?: return null
                val height = root.strictInt("height")?.takeIf { it in 1..MAX_VIEW_HEIGHT } ?: return null
                val seconds = root.strictInt("seconds")?.takeIf { it in 1..30 } ?: return null
                val jpeg = root.strictString("jpeg")?.takeIf { it.isNotEmpty() } ?: return null
                ViewReply.Picture(
                    request = request,
                    session = session,
                    frame = frame,
                    width = width,
                    height = height,
                    seconds = seconds,
                    jpegBase64 = jpeg,
                )
            }
            "pressed" -> {
                val session = root.optionalString("session").orEmpty()
                ViewReply.Pressed(request = request, session = session)
            }
            "stale" -> {
                val session = root.optionalString("session").orEmpty()
                ViewReply.Stale(request = request, session = session)
            }
            "stopped" -> ViewReply.Stopped(request = request)
            "refresh" -> ViewReply.Stopped(request = request)
            else -> null
        }
    }

    private fun JsonObject.strictString(key: String): String? {
        val el = this[key] as? JsonPrimitive ?: return null
        return if (el.isString) el.content else null
    }

    private fun JsonObject.optionalString(key: String): String? {
        val el = this[key] ?: return null
        if (el is JsonNull) return null
        val p = el as? JsonPrimitive ?: return null
        return if (p.isString) p.content else null
    }

    private fun JsonObject.strictInt(key: String): Int? {
        val el = this[key] as? JsonPrimitive ?: return null
        if (el.isString || el.booleanOrNull != null) return null
        val d = el.doubleOrNull ?: return null
        val i = el.intOrNull ?: return null
        return if (d == i.toDouble()) i else null
    }

    private fun JsonObject.strictLong(key: String): Long? {
        val el = this[key] as? JsonPrimitive ?: return null
        if (el.isString || el.booleanOrNull != null) return null
        return el.longOrNull
    }

    private fun JsonObject.strictBoolean(key: String): Boolean? {
        val el = this[key] as? JsonPrimitive ?: return null
        return if (!el.isString) el.booleanOrNull else null
    }
}

data class SharedFolderItem(
    val id: String,
    val name: String,
    val folder: Boolean,
    val size: Long,
    val count: Int = 0,
    val dateLabel: String? = null,
)

sealed interface FolderRequest {
    val request: Long

    data class ListItems(
        override val request: Long,
        val id: String = "",
        val offset: Int = 0,
    ) : FolderRequest

    data class Get(
        override val request: Long,
        val id: String,
        val group: String? = null,
    ) : FolderRequest

    data class Read(
        override val request: Long,
        val id: String,
        val offset: Long,
        val group: String? = null,
    ) : FolderRequest

    data class Stop(
        override val request: Long,
        val id: String,
    ) : FolderRequest
}

sealed interface FolderReply {
    val request: Long

    data class ListReply(
        override val request: Long,
        val items: List<SharedFolderItem>,
        val next: Int?,
    ) : FolderReply

    data class Ready(
        override val request: Long,
        val size: Long,
        val folder: Boolean,
    ) : FolderReply

    data class Wait(override val request: Long) : FolderReply

    data class Data(
        override val request: Long,
        val offset: Long,
        val dataBase64: String,
        val eof: Boolean,
        val sha256: String?,
    ) : FolderReply

    data class Stopped(override val request: Long) : FolderReply
    data class Refresh(override val request: Long) : FolderReply
}

sealed interface ViewRequest {
    val request: Long

    data class Open(override val request: Long) : ViewRequest

    data class Next(
        override val request: Long,
        val session: String,
    ) : ViewRequest

    data class Press(
        override val request: Long,
        val session: String,
        val frame: String,
        val button: String,
        val x: Double,
        val y: Double,
    ) : ViewRequest

    data class Done(
        override val request: Long,
        val session: String,
    ) : ViewRequest
}

sealed interface ViewReply {
    val request: Long

    data class Pending(
        override val request: Long,
        val session: String,
    ) : ViewReply

    data class Picture(
        override val request: Long,
        val session: String,
        val frame: String,
        val width: Int,
        val height: Int,
        val seconds: Int,
        val jpegBase64: String,
    ) : ViewReply

    data class Pressed(
        override val request: Long,
        val session: String,
    ) : ViewReply

    data class Stale(
        override val request: Long,
        val session: String,
    ) : ViewReply

    data class Stopped(override val request: Long) : ViewReply
}

/**
 * Correlates single-in-flight request/reply exchanges strictly by peer deviceId,
 * peer TLS certificate fingerprint, and numeric request ID.
 */
class RequestCorrelator {
    data class Pending(
        val deviceId: String,
        val certFingerprint: String,
        val requestId: Long,
    )

    private var counter = 0L
    private var active: Pending? = null

    @Synchronized
    fun begin(deviceId: String, certFingerprint: String): Long {
        counter = if (counter >= PhoneExtrasProtocol.MAX_REQUEST_ID) 1L else counter + 1L
        active = Pending(deviceId, certFingerprint, counter)
        return counter
    }

    @Synchronized
    fun matches(deviceId: String, certFingerprint: String, requestId: Long): Boolean {
        val cur = active ?: return false
        return cur.deviceId == deviceId &&
            cur.certFingerprint == certFingerprint &&
            cur.requestId == requestId
    }

    @Synchronized
    fun consumeIfMatches(deviceId: String, certFingerprint: String, requestId: Long): Boolean {
        if (!matches(deviceId, certFingerprint, requestId)) return false
        active = null
        return true
    }

    @Synchronized
    fun clear() {
        active = null
    }
}

/**
 * Pure coordinate math for X11 Slow Look: reverses pan, centered zoom, and aspect-fit
 * letterboxing so taps map accurately to [0, 1) fractions of the original desk image.
 */
object ScreenCoordMapper {
    data class NormalizedRect(
        val left: Float,
        val top: Float,
        val width: Float,
        val height: Float,
    )

    fun mapViewportTapToImageFraction(
        tapX: Float,
        tapY: Float,
        viewWidth: Float,
        viewHeight: Float,
        imageWidth: Int,
        imageHeight: Int,
        zoom: Float,
        panX: Float,
        panY: Float,
    ): Pair<Double, Double>? {
        if (viewWidth <= 0f || viewHeight <= 0f || imageWidth <= 0 || imageHeight <= 0 || zoom <= 0f) {
            return null
        }
        val fitScale = min(viewWidth / imageWidth.toFloat(), viewHeight / imageHeight.toFloat())
        val baseW = imageWidth * fitScale
        val baseH = imageHeight * fitScale
        val cx = viewWidth / 2f
        val cy = viewHeight / 2f

        // Reverse centered scale + translation: screen = center + (local - center) * zoom + pan
        val unzoomedX = cx + (tapX - cx - panX) / zoom
        val unzoomedY = cy + (tapY - cy - panY) / zoom

        val imgLeft = (viewWidth - baseW) / 2f
        val imgTop = (viewHeight - baseH) / 2f

        val fracX = ((unzoomedX - imgLeft) / baseW).toDouble()
        val fracY = ((unzoomedY - imgTop) / baseH).toDouble()
        if (fracX < 0.0 || fracX >= 1.0 || fracY < 0.0 || fracY >= 1.0) {
            return null
        }
        return fracX to fracY
    }

    /**
     * Clamp pan so the zoomed image never scrolls completely out of the viewport.
     */
    fun clampPan(
        panX: Float,
        panY: Float,
        viewWidth: Float,
        viewHeight: Float,
        imageWidth: Int,
        imageHeight: Int,
        zoom: Float,
    ): Pair<Float, Float> {
        if (viewWidth <= 0f || viewHeight <= 0f || imageWidth <= 0 || imageHeight <= 0 || zoom <= 1f) {
            return 0f to 0f
        }
        val fitScale = min(viewWidth / imageWidth.toFloat(), viewHeight / imageHeight.toFloat())
        val scaledW = imageWidth * fitScale * zoom
        val scaledH = imageHeight * fitScale * zoom
        val maxPanX = ((scaledW - viewWidth) / 2f).coerceAtLeast(0f)
        val maxPanY = ((scaledH - viewHeight) / 2f).coerceAtLeast(0f)
        return panX.coerceIn(-maxPanX, maxPanX) to panY.coerceIn(-maxPanY, maxPanY)
    }

    /**
     * Normalized rectangle of the visible portion of the full image for the X11.2 overview thumbnail.
     */
    fun overviewViewportRect(
        viewWidth: Float,
        viewHeight: Float,
        imageWidth: Int,
        imageHeight: Int,
        zoom: Float,
        panX: Float,
        panY: Float,
    ): NormalizedRect {
        if (viewWidth <= 0f || viewHeight <= 0f || imageWidth <= 0 || imageHeight <= 0 || zoom <= 0f) {
            return NormalizedRect(0f, 0f, 1f, 1f)
        }
        val fitScale = min(viewWidth / imageWidth.toFloat(), viewHeight / imageHeight.toFloat())
        val baseW = imageWidth * fitScale
        val baseH = imageHeight * fitScale
        val cx = viewWidth / 2f
        val cy = viewHeight / 2f
        val imgLeft = (viewWidth - baseW) / 2f
        val imgTop = (viewHeight - baseH) / 2f

        val visLeft = (((cx + (0f - cx - panX) / zoom) - imgLeft) / baseW).coerceIn(0f, 1f)
        val visRight = (((cx + (viewWidth - cx - panX) / zoom) - imgLeft) / baseW).coerceIn(0f, 1f)
        val visTop = (((cy + (0f - cy - panY) / zoom) - imgTop) / baseH).coerceIn(0f, 1f)
        val visBottom = (((cy + (viewHeight - cy - panY) / zoom) - imgTop) / baseH).coerceIn(0f, 1f)

        return NormalizedRect(
            left = visLeft,
            top = visTop,
            width = (visRight - visLeft).coerceIn(0.05f, 1f),
            height = (visBottom - visTop).coerceIn(0.05f, 1f),
        )
    }
}
