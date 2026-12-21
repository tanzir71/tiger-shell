/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell

import android.net.Uri
import com.tanziro.tigershell.desk.PhoneExtrasProtocol
import com.tanziro.tigershell.desk.SharedFolderItem
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.files.SharedFilePublisher
import com.tanziro.tigershell.files.SharedFolderManager
import com.tanziro.tigershell.files.SharedFolderTransport
import com.tanziro.tigershell.files.SharedPeerInfo
import com.tanziro.tigershell.view.DecodedFrame
import com.tanziro.tigershell.view.DeskViewManager
import com.tanziro.tigershell.view.DeskViewPhase
import com.tanziro.tigershell.view.DeskViewTransport
import com.tanziro.tigershell.view.ViewPeerInfo
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.long
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.io.IOException
import java.security.MessageDigest
import java.util.Base64
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class PhoneExtrasManagersTest {

    @get:Rule
    val tmp = TemporaryFolder()

    private val json = Json { ignoreUnknownKeys = true }

    private fun sha256Hex(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    // =========================================================================
    // X10 SharedFolderManager tests
    // =========================================================================

    @Test
    fun x10MultiChunkZeroByteFolderGroupAndSha256Verification() = runBlocking {
        val largeContent = ByteArray(80_000) { (it % 251).toByte() } // > 2 x 36864 chunks
        val emptyContent = ByteArray(0)
        val childContent = "nested-secret-ok".toByteArray()

        val filesById = mapOf(
            "id-big" to largeContent,
            "id-empty" to emptyContent,
            "id-child" to childContent,
        )
        val publishedCopies = CopyOnWriteArrayList<Pair<String, ByteArray>>()
        val observedGroups = CopyOnWriteArrayList<String?>()
        var currentPeer = SharedPeerInfo("desk-1", "cert-1", TransportKind.WIFI, isPaired = true, filesAllowed = true)
        lateinit var mgr: SharedFolderManager

        val transport = object : SharedFolderTransport {
            override fun currentPeer(): SharedPeerInfo = currentPeer
            override suspend fun sendFolderBytes(
                deviceId: String,
                certFingerprint: String,
                filename: String,
                payload: ByteArray,
            ): Boolean {
                assertTrue(PhoneExtrasProtocol.isFolderControlFile(filename))
                val obj = json.parseToJsonElement(payload.toString(Charsets.UTF_8)).jsonObject
                val reqId = obj["request"]!!.jsonPrimitive.long
                val op = obj["op"]!!.jsonPrimitive.content
                val id = obj["id"]?.jsonPrimitive?.content.orEmpty()
                val group = obj["group"]?.jsonPrimitive?.content

                val replyJson = when (op) {
                    "list" -> if (id.isEmpty()) {
                        """{"v":1,"request":$reqId,"op":"list","items":[
                            {"id":"id-big","name":"report (1).pdf","folder":false,"size":${largeContent.size},"count":0},
                            {"id":"id-empty","name":"empty.txt","folder":false,"size":0,"count":0},
                            {"id":"id-dir","name":"Home lab","folder":true,"size":${childContent.size},"count":1}
                        ],"next":null}"""
                    } else {
                        """{"v":1,"request":$reqId,"op":"list","items":[
                            {"id":"id-child","name":"../nested.txt","folder":false,"size":${childContent.size},"count":0}
                        ],"next":null}"""
                    }
                    "get" -> {
                        observedGroups.add(group)
                        if (id == "id-dir") {
                            """{"v":1,"request":$reqId,"op":"ready","size":${childContent.size},"folder":true}"""
                        } else {
                            val bytes = filesById[id]!!
                            """{"v":1,"request":$reqId,"op":"ready","size":${bytes.size},"folder":false}"""
                        }
                    }
                    "read" -> {
                        observedGroups.add(group)
                        val bytes = filesById[id]!!
                        val off = obj["offset"]!!.jsonPrimitive.int
                        val end = (off + PhoneExtrasProtocol.MAX_CHUNK_BYTES).coerceAtMost(bytes.size)
                        val slice = bytes.copyOfRange(off, end)
                        val eof = end == bytes.size
                        val b64 = Base64.getEncoder().encodeToString(slice)
                        if (eof) {
                            """{"v":1,"request":$reqId,"op":"data","offset":$off,"data":"$b64","eof":true,"sha256":"${sha256Hex(bytes)}"}"""
                        } else {
                            """{"v":1,"request":$reqId,"op":"data","offset":$off,"data":"$b64","eof":false}"""
                        }
                    }
                    else -> """{"v":1,"request":$reqId,"op":"refresh"}"""
                }
                mgr.onIncomingFolderMessage(deviceId, certFingerprint, replyJson.toByteArray())
                return true
            }
        }

        val publisher = object : SharedFilePublisher {
            override fun publishVerifiedCopy(
                tempFile: File,
                sanitizedLeafName: String,
                expectedSha256: String,
                exportTreeUri: Uri?,
            ): Result<String> {
                val data = tempFile.readBytes()
                assertEquals(expectedSha256, sha256Hex(data))
                publishedCopies.add(sanitizedLeafName to data)
                return Result.success("content://published/$sanitizedLeafName")
            }
        }

        mgr = SharedFolderManager(
            cacheDir = tmp.newFolder("cache"),
            privateStoreFile = File(tmp.newFolder("store"), "cache.json"),
            transport = transport,
            publisher = publisher,
            dispatcher = Dispatchers.IO,
            requestTimeoutMs = 2_000L,
        )

        // 1. Fresh root list: no file bytes move yet
        mgr.refreshRoot()
        waitUntil { mgr.state.value.items.size == 3 }
        assertTrue(publishedCopies.isEmpty())

        // 2. Multi-chunk file (> 36864 bytes) verified end-to-end
        mgr.selectItem(mgr.state.value.items.first { it.id == "id-big" })
        waitUntil { "id-big" in mgr.state.value.verifiedIds }
        assertTrue(publishedCopies.any { it.first == "report (1).pdf" && it.second.contentEquals(largeContent) })

        // 3. Zero-byte file still verifies EOF + SHA-256
        mgr.selectItem(mgr.state.value.items.first { it.id == "id-empty" })
        waitUntil { "id-empty" in mgr.state.value.verifiedIds }
        assertTrue(publishedCopies.any { it.first == "empty.txt" && it.second.isEmpty() })

        // 4. Folder download sends group=id-dir and sanitizes traversal leaf name "../nested.txt" -> "nested.txt"
        observedGroups.clear()
        mgr.downloadFolder(mgr.state.value.items.first { it.id == "id-dir" })
        waitUntil { "id-dir" in mgr.state.value.verifiedIds && "id-child" in mgr.state.value.verifiedIds }
        assertTrue(observedGroups.any { it == "id-dir" })
        assertTrue(publishedCopies.any { it.first == "nested.txt" && it.second.contentEquals(childContent) })

        // 5. Offline queue ("Comes later") then cert replacement drops queue & cache
        currentPeer = currentPeer.copy(transport = TransportKind.NONE)
        mgr.onPeerStateChanged(currentPeer, pairedDeviceIds = setOf("desk-1"))
        waitUntil { mgr.state.value.isOfflineCache }
        mgr.selectItem(mgr.state.value.items.first { it.id == "id-big" })
        assertTrue("id-big" in mgr.state.value.queuedOfflineIds)

        // Re-pair with new certificate: queued selections & old cache must drop!
        val rePaired = currentPeer.copy(certFingerprint = "cert-2", transport = TransportKind.NONE)
        currentPeer = rePaired
        mgr.onPeerStateChanged(rePaired, pairedDeviceIds = setOf("desk-1"))
        assertTrue(mgr.state.value.queuedOfflineIds.isEmpty())
    }

    @Test
    fun x10BluetoothWaitRetryDiskFullAndChangedFileNeverRedirectsByName() = runBlocking {
        var peer = SharedPeerInfo("desk-1", "cert-1", TransportKind.BLUETOOTH, isPaired = true, filesAllowed = true)
        val waitCount = AtomicInteger(0)
        var failPublishDiskFull = false
        var sendRefreshOnGet = false
        lateinit var mgr: SharedFolderManager

        val data = "hello world".toByteArray()
        val transport = object : SharedFolderTransport {
            override fun currentPeer(): SharedPeerInfo = peer
            override suspend fun sendFolderBytes(
                deviceId: String,
                certFingerprint: String,
                filename: String,
                payload: ByteArray,
            ): Boolean {
                val obj = json.parseToJsonElement(payload.toString(Charsets.UTF_8)).jsonObject
                val reqId = obj["request"]!!.jsonPrimitive.long
                val op = obj["op"]!!.jsonPrimitive.content
                val reply = when (op) {
                    "list" -> {
                        val id = if (sendRefreshOnGet) "id-new-version" else "id-1"
                        """{"v":1,"request":$reqId,"op":"list","items":[{"id":"$id","name":"same.bin","folder":false,"size":${data.size},"count":0}],"next":null}"""
                    }
                    "get" -> {
                        if (sendRefreshOnGet) {
                            """{"v":1,"request":$reqId,"op":"refresh"}"""
                        } else if (waitCount.incrementAndGet() == 1) {
                            """{"v":1,"request":$reqId,"op":"wait"}"""
                        } else {
                            """{"v":1,"request":$reqId,"op":"ready","size":${data.size},"folder":false}"""
                        }
                    }
                    "read" -> {
                        val b64 = Base64.getEncoder().encodeToString(data)
                        """{"v":1,"request":$reqId,"op":"data","offset":0,"data":"$b64","eof":true,"sha256":"${sha256Hex(data)}"}"""
                    }
                    else -> """{"v":1,"request":$reqId,"op":"stopped"}"""
                }
                mgr.onIncomingFolderMessage(deviceId, certFingerprint, reply.toByteArray())
                return true
            }
        }

        val cacheFolder = tmp.newFolder("cache2")
        val publisher = object : SharedFilePublisher {
            override fun publishVerifiedCopy(
                tempFile: File,
                sanitizedLeafName: String,
                expectedSha256: String,
                exportTreeUri: Uri?,
            ): Result<String> {
                if (failPublishDiskFull) return Result.failure(IOException("ENOSPC: No space left on device"))
                return Result.success("ok")
            }
        }

        mgr = SharedFolderManager(
            cacheDir = cacheFolder,
            privateStoreFile = File(tmp.newFolder("store2"), "cache.json"),
            transport = transport,
            publisher = publisher,
            dispatcher = Dispatchers.IO,
            requestTimeoutMs = 2_000L,
            waitBackoffMs = longArrayOf(40L, 40L),
        )

        mgr.refreshRoot()
        waitUntil { mgr.state.value.items.size == 1 }

        // 1. Wait on Bluetooth -> retries -> Ready -> verified
        mgr.selectItem(mgr.state.value.items[0])
        waitUntil { "id-1" in mgr.state.value.verifiedIds }
        assertTrue(waitCount.get() >= 2)

        // 2. Disk full -> fails cleanly, temp file deleted, NOT marked On both
        failPublishDiskFull = true
        val item2 = SharedFolderItem("id-disk", "full.bin", false, data.size.toLong(), 0)
        mgr.selectItem(item2)
        waitUntil { mgr.state.value.errorMessage?.contains("ENOSPC") == true }
        assertFalse("id-disk" in mgr.state.value.verifiedIds)
        val leftover = File(cacheFolder, "shared-tmp").listFiles()?.toList().orEmpty()
        assertTrue(leftover.isEmpty())

        // 3. Changed file ("refresh" with new opaque ID of same name) must prompt, never auto-redirect!
        failPublishDiskFull = false
        sendRefreshOnGet = true
        mgr.selectItem(SharedFolderItem("id-1", "same.bin", false, data.size.toLong(), 0))
        waitUntil { mgr.state.value.changedItemPrompt?.id == "id-new-version" }
        assertFalse("id-new-version" in mgr.state.value.verifiedIds)
    }

    // =========================================================================
    // X11 DeskViewManager tests
    // =========================================================================

    @Test
    fun x11OpenPollSingleUsePressStaleRejectionAndImmediateClearOnDoneAndBackground() = runBlocking {
        val clock = AtomicLong(1_000L)
        var peer = ViewPeerInfo(
            deviceId = "desk-1",
            certFingerprint = "cert-1",
            transport = TransportKind.WIFI,
            isPaired = true,
            isLocked = false,
            filesAllowed = true,
            trackpadAllowed = true,
        )
        val sentOps = CopyOnWriteArrayList<String>()
        var nextFrameIdx = 0
        var forceStalePress = false
        lateinit var mgr: DeskViewManager

        val transport = object : DeskViewTransport {
            override fun currentPeer(): ViewPeerInfo = peer
            override suspend fun sendViewBytes(
                deviceId: String,
                certFingerprint: String,
                filename: String,
                payload: ByteArray,
            ): Boolean {
                assertTrue(PhoneExtrasProtocol.isViewControlFile(filename))
                val obj = json.parseToJsonElement(payload.toString(Charsets.UTF_8)).jsonObject
                val reqId = obj["request"]!!.jsonPrimitive.long
                val op = obj["op"]!!.jsonPrimitive.content
                sentOps.add(op)
                val reply = when (op) {
                    "open" -> """{"v":1,"request":$reqId,"op":"pending","session":"sess-1"}"""
                    "next" -> {
                        nextFrameIdx++
                        val sec = if (peer.transport == TransportKind.BLUETOOTH) 4 else 1
                        val b64 = Base64.getEncoder().encodeToString(byteArrayOf(1, 2, 3, 4))
                        """{"v":1,"request":$reqId,"op":"picture","session":"sess-1","frame":"frame-$nextFrameIdx","width":800,"height":500,"seconds":$sec,"jpeg":"$b64"}"""
                    }
                    "press" -> {
                        if (forceStalePress) {
                            """{"v":1,"request":$reqId,"op":"stale","session":"sess-1"}"""
                        } else {
                            """{"v":1,"request":$reqId,"op":"pressed","session":"sess-1"}"""
                        }
                    }
                    "done" -> """{"v":1,"request":$reqId,"op":"stopped"}"""
                    else -> """{"v":1,"request":$reqId,"op":"stopped"}"""
                }
                mgr.onIncomingViewMessage(deviceId, certFingerprint, reply.toByteArray())
                return true
            }
        }

        mgr = DeskViewManager(
            transport = transport,
            dispatcher = Dispatchers.IO,
            requestTimeoutMs = 1_500L,
            pendingPollIntervalMs = 30L,
            approvalTimeoutMs = 500L,
            contactTimeoutMs = 2_000L,
            monoClock = { clock.get() },
            jpegDecoder = { _, w, h -> DecodedFrame(w, h, bitmap = null) },
        )

        // 1. Deliberate open -> active picture received
        mgr.openSession()
        waitUntil { mgr.state.value.phase == DeskViewPhase.ACTIVE && mgr.state.value.frameId == "frame-1" }

        // 2. Single-use press accepted once; immediate replay on same frame rejected!
        assertTrue(mgr.sendPress("left", 0.5, 0.5))
        assertFalse(mgr.sendPress("left", 0.5, 0.5))
        // Out-of-bounds tap rejected
        assertFalse(mgr.sendPress("right", 1.0, 0.2))

        // 3. Expired frame (> 2s on Wi-Fi) rejected locally without sending press
        waitUntil { mgr.state.value.frameId == "frame-1" }
        clock.addAndGet(3_000L)
        assertFalse(mgr.sendPress("right", 0.2, 0.2))

        // 4. Background pause immediately sends done and clears state
        mgr.onBackgrounded()
        assertEquals(DeskViewPhase.STOPPED, mgr.state.value.phase)
        assertNull(mgr.state.value.frameId)
        assertNull(mgr.state.value.sessionId)
        assertNull(mgr.state.value.frameBitmap)
        waitUntil { "done" in sentOps }

        // 5. Permission loss stops session immediately
        sentOps.clear()
        clock.set(10_000L)
        mgr.openSession()
        waitUntil { mgr.state.value.phase == DeskViewPhase.ACTIVE }
        peer = peer.copy(trackpadAllowed = false)
        mgr.onPeerStateChanged(peer)
        assertEquals(DeskViewPhase.STOPPED, mgr.state.value.phase)
        assertNull(mgr.state.value.sessionId)
    }

    @Test
    fun x11DenialNeverAutoReopens() = runBlocking {
        val openCalls = AtomicInteger(0)
        val peer = ViewPeerInfo("desk-1", "cert-1", TransportKind.WIFI, true, false, true, true)
        lateinit var mgr: DeskViewManager

        val transport = object : DeskViewTransport {
            override fun currentPeer(): ViewPeerInfo = peer
            override suspend fun sendViewBytes(
                deviceId: String,
                certFingerprint: String,
                filename: String,
                payload: ByteArray,
            ): Boolean {
                val obj = json.parseToJsonElement(payload.toString(Charsets.UTF_8)).jsonObject
                val reqId = obj["request"]!!.jsonPrimitive.long
                val op = obj["op"]!!.jsonPrimitive.content
                val reply = when (op) {
                    "open" -> {
                        openCalls.incrementAndGet()
                        """{"v":1,"request":$reqId,"op":"pending","session":"s-deny"}"""
                    }
                    else -> """{"v":1,"request":$reqId,"op":"stopped"}"""
                }
                mgr.onIncomingViewMessage(deviceId, certFingerprint, reply.toByteArray())
                return true
            }
        }

        mgr = DeskViewManager(
            transport = transport,
            dispatcher = Dispatchers.IO,
            requestTimeoutMs = 1_000L,
            pendingPollIntervalMs = 20L,
            jpegDecoder = { _, w, h -> DecodedFrame(w, h, null) },
        )
        mgr.openSession()
        waitUntil { mgr.state.value.phase == DeskViewPhase.STOPPED }
        delay(100L)
        assertEquals(1, openCalls.get())
        assertFalse(mgr.state.value.canReconnect)
    }

    private suspend fun waitUntil(timeoutMs: Long = 3_000L, cond: () -> Boolean) {
        val start = System.currentTimeMillis()
        while (!cond()) {
            if (System.currentTimeMillis() - start > timeoutMs) {
                throw AssertionError("Timed out waiting for condition")
            }
            delay(20L)
        }
    }
}
