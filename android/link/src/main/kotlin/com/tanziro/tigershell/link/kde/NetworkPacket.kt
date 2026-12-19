/*
 * SPDX-FileCopyrightText: 2014 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.
 */
package com.tanziro.tigershell.link.kde

import com.tanziro.tigershell.link.kde.helpers.JsonHelper.json
import com.tanziro.tigershell.link.kde.helpers.closeSafe
import kotlinx.serialization.EncodeDefault
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import java.io.ByteArrayInputStream
import java.io.Closeable
import java.io.InputStream
import java.net.Socket

class NetworkPacket private constructor(
    val type: String,
    private val mBody: MutableMap<String, JsonElement>,
    var payload: Payload?,
    var payloadTransferInfo: JsonObject,
) {
    constructor(type: String) : this(
        type = type,
        mBody = LinkedHashMap(),
        payload = null,
        payloadTransferInfo = JsonObject(emptyMap()),
    )

    @Volatile
    var isCanceled: Boolean = false
        private set

    fun cancel() {
        isCanceled = true
    }

    private fun primitive(key: String): JsonPrimitive? {
        val value = mBody[key]
        return if (value is JsonPrimitive && value !is JsonNull) value else null
    }

    fun getString(key: String): String = getString(key, "")

    fun getStringOrNull(key: String): String? = when (val value = mBody[key]) {
        null, JsonNull -> null
        is JsonPrimitive -> value.content
        else -> value.toString()
    }

    fun getString(key: String, defaultValue: String): String = getStringOrNull(key) ?: defaultValue

    operator fun set(key: String, value: String) {
        mBody[key] = JsonPrimitive(value)
    }

    fun getInt(key: String): Int = getInt(key, -1)

    fun getIntOrNull(key: String): Int? {
        val content = primitive(key)?.content ?: return null
        return content.toIntOrNull() ?: content.toDoubleOrNull()?.toInt()
    }

    fun getInt(key: String, defaultValue: Int): Int = getIntOrNull(key) ?: defaultValue

    operator fun set(key: String, value: Int) {
        mBody[key] = JsonPrimitive(value)
    }

    fun getLong(key: String): Long = getLong(key, -1)

    fun getLong(key: String, defaultValue: Long): Long {
        val content = primitive(key)?.content ?: return defaultValue
        return content.toLongOrNull() ?: content.toDoubleOrNull()?.toLong() ?: defaultValue
    }

    operator fun set(key: String, value: Long) {
        mBody[key] = JsonPrimitive(value)
    }

    fun getBoolean(key: String): Boolean = getBoolean(key, false)

    fun getBoolean(key: String, defaultValue: Boolean): Boolean {
        val content = primitive(key)?.content ?: return defaultValue
        return when {
            content.equals("true", ignoreCase = true) -> true
            content.equals("false", ignoreCase = true) -> false
            else -> defaultValue
        }
    }

    operator fun set(key: String, value: Boolean) {
        mBody[key] = JsonPrimitive(value)
    }

    fun getDouble(key: String): Double = getDouble(key, Double.NaN)

    fun getDouble(key: String, defaultValue: Double): Double =
        primitive(key)?.content?.toDoubleOrNull() ?: defaultValue

    operator fun set(key: String, value: Double) {
        if (value.isFinite()) {
            mBody[key] = JsonPrimitive(value)
        }
    }

    operator fun set(key: String, value: Float) {
        if (value.isFinite()) {
            mBody[key] = JsonPrimitive(value)
        }
    }

    fun getJsonArray(key: String): JsonArray? = mBody[key] as? JsonArray

    operator fun set(key: String, value: JsonArray?) {
        if (value == null) mBody.remove(key) else mBody[key] = value
    }

    fun getJsonObject(key: String): JsonObject? = mBody[key] as? JsonObject

    operator fun set(key: String, value: JsonObject?) {
        if (value == null) mBody.remove(key) else mBody[key] = value
    }

    private fun JsonArray.toStringList(): List<String> = mapNotNull { element ->
        when (element) {
            JsonNull -> null
            is JsonPrimitive -> element.content
            else -> element.toString()
        }
    }

    fun getStringSet(key: String): Set<String>? = getJsonArray(key)?.toStringList()?.toHashSet()

    fun getStringSet(key: String, defaultValue: Set<String>): Set<String> = getStringSet(key) ?: defaultValue

    operator fun set(key: String, value: Set<String>) {
        mBody[key] = JsonArray(value.map(::JsonPrimitive))
    }

    fun getStringList(key: String): List<String>? = getJsonArray(key)?.toStringList()

    fun getStringList(key: String, defaultValue: List<String>): List<String> = getStringList(key) ?: defaultValue

    operator fun set(key: String, value: List<String>) {
        mBody[key] = JsonArray(value.map(::JsonPrimitive))
    }

    fun has(key: String): Boolean = mBody.containsKey(key)

    operator fun contains(key: String): Boolean = has(key)

    @Throws(SerializationException::class)
    fun serialize(): String {
        val hasPayload = hasPayload()
        val serialized = SerializedPacket(
            id = System.currentTimeMillis(),
            type = type,
            body = JsonObject(mBody),
            payloadSize = if (hasPayload) payload!!.payloadSize else null,
            payloadTransferInfo = if (hasPayload) payloadTransferInfo else null,
        )
        try {
            return json.encodeToString(serialized) + "\n"
        } catch (e: OutOfMemoryError) {
            throw RuntimeException("OOM serializing packet of type $type", e)
        }
    }

    val payloadSize: Long
        get() = payload?.payloadSize ?: 0

    fun hasPayload(): Boolean {
        val payload = payload
        return payload != null && payload.payloadSize != 0L
    }

    fun hasPayloadTransferInfo(): Boolean = payloadTransferInfo.isNotEmpty()

    class Payload : Closeable {
        val inputStream: InputStream?
        private val inputSocket: Socket?
        val payloadSize: Long

        constructor(payloadSize: Long) : this(null, payloadSize)

        constructor(data: ByteArray) : this(ByteArrayInputStream(data), data.size.toLong())

        constructor(inputStream: InputStream?, payloadSize: Long) {
            this.inputSocket = null
            this.inputStream = inputStream
            this.payloadSize = payloadSize
        }

        constructor(inputSocket: Socket, payloadSize: Long) {
            this.inputSocket = inputSocket
            this.inputStream = inputSocket.getInputStream()
            this.payloadSize = payloadSize
        }

        override fun close() {
            inputStream?.closeSafe()
            inputSocket?.closeSafe()
        }
    }

    @OptIn(ExperimentalSerializationApi::class)
    @Serializable
    private class SerializedPacket(
        val id: Long = 0,
        val type: String,
        val body: JsonObject,
        @EncodeDefault(EncodeDefault.Mode.NEVER)
        val payloadSize: Long? = null,
        @EncodeDefault(EncodeDefault.Mode.NEVER)
        val payloadTransferInfo: JsonObject? = null,
    )

    companion object {
        const val PACKET_TYPE_IDENTITY: String = "kdeconnect.identity"
        const val PACKET_TYPE_PAIR: String = "kdeconnect.pair"

        val PROTOCOL_PACKET_TYPES: List<String> = listOf(
            PACKET_TYPE_IDENTITY,
            PACKET_TYPE_PAIR,
        )

        @Throws(SerializationException::class)
        fun unserialize(s: String): NetworkPacket {
            val serialized = json.decodeFromString<SerializedPacket>(s)
            val payloadSize = serialized.payloadSize
            val payload = if (payloadSize != null) Payload(payloadSize) else null
            val payloadTransferInfo = if (payloadSize != null) {
                serialized.payloadTransferInfo
                    ?: throw SerializationException("Packet has payloadSize but no payloadTransferInfo")
            } else {
                JsonObject(emptyMap())
            }
            return NetworkPacket(serialized.type, LinkedHashMap(serialized.body), payload, payloadTransferInfo)
        }
    }
}
