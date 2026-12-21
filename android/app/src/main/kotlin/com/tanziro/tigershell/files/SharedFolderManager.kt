/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.files

import android.content.Context
import android.net.Uri
import android.os.SystemClock
import android.provider.DocumentsContract
import android.util.Log
import com.tanziro.tigershell.desk.FolderReply
import com.tanziro.tigershell.desk.FolderRequest
import com.tanziro.tigershell.desk.PhoneExtrasProtocol
import com.tanziro.tigershell.desk.RequestCorrelator
import com.tanziro.tigershell.desk.SharedFolderItem
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.link.DeskFinder
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.IOException
import java.security.MessageDigest
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID

data class SharedPeerInfo(
    val deviceId: String,
    val certFingerprint: String,
    val transport: TransportKind,
    val isPaired: Boolean,
    val filesAllowed: Boolean,
)

interface SharedFolderTransport {
    fun currentPeer(): SharedPeerInfo?
    suspend fun sendFolderBytes(deviceId: String, certFingerprint: String, filename: String, payload: ByteArray): Boolean
}

interface SharedFilePublisher {
    fun publishVerifiedCopy(
        tempFile: File,
        sanitizedLeafName: String,
        expectedSha256: String,
        exportTreeUri: Uri?,
    ): Result<String>
}

data class SharedFolderDownload(
    val itemId: String,
    val displayName: String,
    val totalBytes: Long,
    val downloadedBytes: Long,
    val waitingForWifi: Boolean = false,
    val groupId: String? = null,
)

data class SharedFolderUiState(
    val hasSharedFeature: Boolean = false,
    val isLoading: Boolean = false,
    val isOfflineCache: Boolean = false,
    val lastListedTime: String? = null,
    val breadcrumb: List<SharedFolderItem> = emptyList(),
    val items: List<SharedFolderItem> = emptyList(),
    val activeDownload: SharedFolderDownload? = null,
    val verifiedIds: Set<String> = emptySet(),
    val queuedOfflineIds: Set<String> = emptySet(),
    val changedItemPrompt: SharedFolderItem? = null,
    val errorMessage: String? = null,
)

@Serializable
private data class CachedFolderEntry(
    val id: String,
    val name: String,
    val folder: Boolean,
    val size: Long,
    val count: Int = 0,
)

@Serializable
private data class CachedPairingFolder(
    val deviceId: String,
    val certFingerprint: String,
    val lastListedTime: String,
    val items: List<CachedFolderEntry>,
    val queuedIds: List<String> = emptyList(),
)

class SharedFolderManager(
    private val cacheDir: File,
    private val privateStoreFile: File,
    private val transport: SharedFolderTransport,
    private val publisher: SharedFilePublisher,
    dispatcher: CoroutineDispatcher = Dispatchers.IO,
    private val requestTimeoutMs: Long = DEFAULT_TIMEOUT_MS,
    private val readGapLimitMs: Long = READ_GAP_LIMIT_MS,
    private val waitBackoffMs: LongArray = longArrayOf(5_000L, 10_000L, 15_000L),
    private val monoClock: () -> Long = { SystemClock.elapsedRealtime() },
    private val wallClockHm: () -> String = { SimpleDateFormat("HH:mm", Locale.US).format(Date()) },
) {
    private val scope = CoroutineScope(dispatcher + SupervisorJob())
    private val requestMutex = Mutex()
    private val correlator = RequestCorrelator()
    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    @Volatile
    private var inFlightDeferred: CompletableDeferred<FolderReply>? = null

    @Volatile
    private var currentPeerKey: Pair<String, String>? = null

    @Volatile
    private var exportTreeUri: Uri? = null

    @Volatile
    private var stopRequested = false

    private var downloadJob: Job? = null
    private var listJob: Job? = null

    // In-memory cache of folderId -> items for the current session
    private val folderPages = HashMap<String, List<SharedFolderItem>>()

    private val _state = MutableStateFlow(SharedFolderUiState())
    val state: StateFlow<SharedFolderUiState> = _state.asStateFlow()

    fun setExportTreeUri(uri: Uri?) {
        exportTreeUri = uri
    }

    /**
     * Called when the active paired desk changes, disconnects, unpairs, changes cert,
     * or changes its Files permission.
     */
    fun onPeerStateChanged(
        peer: SharedPeerInfo?,
        pairedDeviceIds: Set<String>,
    ) {
        val newKey = if (peer != null && peer.isPaired && peer.filesAllowed) {
            peer.deviceId to peer.certFingerprint
        } else {
            null
        }

        // Purge private cache for any unpaired desk
        purgeUnpairedCache(pairedDeviceIds, peer)

        val prevKey = currentPeerKey
        val identityChanged = prevKey != null && newKey != null && prevKey != newKey
        if (prevKey != null && newKey != prevKey) {
            // Peer disconnected, switched, changed certificate, or lost permission: drop in-flight request
            abortInFlight(clearQueued = identityChanged || peer?.isPaired != true || !peer.filesAllowed)
            if (identityChanged) {
                folderPages.clear()
                _state.value = SharedFolderUiState()
            }
        }

        currentPeerKey = newKey

        if (peer == null || !peer.isPaired) {
            // Unpaired or no paired desk
            folderPages.clear()
            _state.value = SharedFolderUiState()
            return
        }

        if (!peer.filesAllowed) {
            // Files switch turned off: cancel everything and clear visible catalogue
            abortInFlight(clearQueued = true)
            folderPages.clear()
            _state.value = SharedFolderUiState()
            return
        }

        if (peer.transport == TransportKind.NONE) {
            // Paired desk went away: keep private cached listing for X10.3
            abortInFlight(clearQueued = false)
            loadOfflineCacheFor(peer.deviceId, peer.certFingerprint)
            return
        }

        // Desk is reachable and Files is allowed: refresh root if newly connected or coming back online
        if (prevKey != newKey || _state.value.isOfflineCache || !_state.value.hasSharedFeature) {
            refreshRoot()
        }
    }

    fun onIncomingFolderMessage(deviceId: String, certFingerprint: String, bytes: ByteArray) {
        val reply = PhoneExtrasProtocol.decodeFolderReply(bytes) ?: return
        val peer = transport.currentPeer()
        if (peer == null ||
            !peer.isPaired ||
            !peer.filesAllowed ||
            peer.deviceId != deviceId ||
            peer.certFingerprint != certFingerprint
        ) {
            return
        }
        if (correlator.consumeIfMatches(deviceId, certFingerprint, reply.request)) {
            inFlightDeferred?.complete(reply)
        }
    }

    fun refreshRoot() {
        listJob?.cancel()
        downloadJob?.cancel()
        stopRequested = true
        clearInFlight()
        listJob = scope.launch {
            val peer = activeAllowedPeer() ?: return@launch
            _state.update { it.copy(isLoading = true, errorMessage = null, activeDownload = null) }
            val result = fetchAllPages(peer, parentId = "")
            if (result == null) {
                // Ordinary KDE Connect desktop or feature disabled: stay silent and leave Files usable
                _state.update { it.copy(isLoading = false) }
                return@launch
            }
            val nowHm = wallClockHm()
            folderPages.clear()
            folderPages[""] = result
            val prevQueued = _state.value.queuedOfflineIds
            val validIds = result.map { it.id }.toSet()
            val stillValidQueued = prevQueued.filter { it in validIds }.toSet()
            saveOfflineCache(peer.deviceId, peer.certFingerprint, nowHm, result, stillValidQueued)
            _state.update {
                it.copy(
                    hasSharedFeature = true,
                    isLoading = false,
                    isOfflineCache = false,
                    lastListedTime = nowHm,
                    breadcrumb = emptyList(),
                    items = result,
                    queuedOfflineIds = stillValidQueued,
                    errorMessage = null,
                )
            }
            // If items were queued offline ("Comes later") and still match by exact opaque ID, fetch them now
            if (stillValidQueued.isNotEmpty()) {
                val firstQueued = result.firstOrNull { it.id in stillValidQueued }
                if (firstQueued != null) {
                    selectItem(firstQueued)
                }
            }
        }
    }

    fun openFolder(folder: SharedFolderItem) {
        if (!folder.folder) return
        val peer = activeAllowedPeer() ?: return
        listJob?.cancel()
        listJob = scope.launch {
            _state.update { it.copy(isLoading = true, errorMessage = null) }
            val children = fetchAllPages(peer, parentId = folder.id)
            if (children == null) {
                _state.update { it.copy(isLoading = false) }
                return@launch
            }
            folderPages[folder.id] = children
            _state.update { cur ->
                cur.copy(
                    isLoading = false,
                    breadcrumb = cur.breadcrumb + folder,
                    items = children,
                )
            }
        }
    }

    fun navigateToBreadcrumb(index: Int) {
        val cur = _state.value
        if (index < 0) {
            val rootItems = folderPages[""] ?: emptyList()
            _state.update { it.copy(breadcrumb = emptyList(), items = rootItems) }
            return
        }
        if (index >= cur.breadcrumb.size) return
        val target = cur.breadcrumb[index]
        val cached = folderPages[target.id]
        if (cached != null) {
            _state.update { it.copy(breadcrumb = cur.breadcrumb.take(index + 1), items = cached) }
        } else {
            val peer = activeAllowedPeer() ?: return
            listJob?.cancel()
            listJob = scope.launch {
                val children = fetchAllPages(peer, target.id) ?: return@launch
                folderPages[target.id] = children
                _state.update { it.copy(breadcrumb = cur.breadcrumb.take(index + 1), items = children) }
            }
        }
    }

    fun selectItem(item: SharedFolderItem) {
        val peer = transport.currentPeer()
        if (peer == null || !peer.isPaired || !peer.filesAllowed) return

        if (peer.transport == TransportKind.NONE) {
            // X10.3: Desk is away -> queue by exact opaque ID ("Comes later")
            _state.update { cur ->
                val updatedQueue = if (item.id in cur.queuedOfflineIds) {
                    cur.queuedOfflineIds - item.id
                } else {
                    cur.queuedOfflineIds + item.id
                }
                saveOfflineCache(
                    peer.deviceId,
                    peer.certFingerprint,
                    cur.lastListedTime ?: wallClockHm(),
                    folderPages[""] ?: cur.items,
                    updatedQueue,
                )
                cur.copy(queuedOfflineIds = updatedQueue)
            }
            return
        }

        if (item.folder && _state.value.breadcrumb.lastOrNull()?.id != item.id && _state.value.activeDownload == null) {
            // Tapping a folder row navigates into it; explicit folder copy is via downloadFolder(item)
            openFolder(item)
            return
        }

        downloadSelectedItem(item)
    }

    fun downloadFolder(folder: SharedFolderItem) {
        if (!folder.folder) return
        val peer = transport.currentPeer()
        if (peer == null || !peer.isPaired || !peer.filesAllowed) return
        if (peer.transport == TransportKind.NONE) {
            selectItem(folder)
            return
        }
        downloadSelectedItem(folder)
    }

    fun confirmChangedItem(item: SharedFolderItem) {
        _state.update { it.copy(changedItemPrompt = null) }
        downloadSelectedItem(item)
    }

    fun dismissChangedItemPrompt() {
        _state.update { it.copy(changedItemPrompt = null) }
    }

    fun stopDownload() {
        val active = _state.value.activeDownload ?: return
        stopRequested = true
        downloadJob?.cancel()
        scope.launch {
            val peer = activeAllowedPeer()
            if (peer != null) {
                sendAndAwait(peer) { reqId -> FolderRequest.Stop(reqId, active.itemId) }
            }
            _state.update { it.copy(activeDownload = null, errorMessage = null) }
        }
    }

    private fun downloadSelectedItem(item: SharedFolderItem) {
        downloadJob?.cancel()
        stopRequested = false
        downloadJob = scope.launch {
            val peer = activeAllowedPeer() ?: return@launch
            _state.update {
                it.copy(
                    queuedOfflineIds = it.queuedOfflineIds - item.id,
                    changedItemPrompt = null,
                    errorMessage = null,
                    activeDownload = SharedFolderDownload(
                        itemId = item.id,
                        displayName = item.name,
                        totalBytes = item.size,
                        downloadedBytes = 0L,
                        waitingForWifi = false,
                        groupId = if (item.folder) item.id else null,
                    ),
                )
            }

            try {
                if (item.folder) {
                    downloadFolderTree(peer, item)
                } else {
                    downloadSingleFile(peer, item, groupId = null)
                }
            } catch (_: CancellationException) {
                // Clean cancellation via Stop or peer drop
            } catch (e: IOException) {
                Log.w(TAG, "Shared download I/O error: ${e.message}")
                _state.update { it.copy(activeDownload = null, errorMessage = e.message ?: "Storage error") }
            } finally {
                if (stopRequested) {
                    _state.update { it.copy(activeDownload = null) }
                }
            }
        }
    }

    private suspend fun downloadFolderTree(peer: SharedPeerInfo, rootFolder: SharedFolderItem) {
        val ready = requestGetWithWaitRetry(peer, rootFolder.id, groupId = rootFolder.id) ?: return
        if (!ready.folder) {
            _state.update { it.copy(activeDownload = null) }
            return
        }
        val descendants = collectDescendantFiles(peer, rootFolder.id) ?: return
        for (file in descendants) {
            if (stopRequested) return
            val ok = downloadSingleFile(peer, file, groupId = rootFolder.id)
            if (!ok) return
        }
        _state.update {
            it.copy(
                activeDownload = null,
                verifiedIds = it.verifiedIds + rootFolder.id,
            )
        }
    }

    private suspend fun collectDescendantFiles(peer: SharedPeerInfo, folderId: String): List<SharedFolderItem>? {
        val out = mutableListOf<SharedFolderItem>()
        val queue = ArrayDeque<String>()
        queue.add(folderId)
        val visited = HashSet<String>()
        while (queue.isNotEmpty()) {
            if (stopRequested) return null
            val curId = queue.removeFirst()
            if (!visited.add(curId)) continue
            val children = fetchAllPages(peer, curId) ?: return null
            for (child in children) {
                if (child.folder) {
                    queue.add(child.id)
                } else {
                    out.add(child)
                }
            }
        }
        return out
    }

    /**
     * Downloads a single file serially chunk-by-chunk with strict offset, size, group,
     * base64, and SHA-256 verification before publishing an independent copy.
     */
    private suspend fun downloadSingleFile(
        peer: SharedPeerInfo,
        item: SharedFolderItem,
        groupId: String?,
        allowRefreshRestart: Boolean = true,
    ): Boolean {
        val ready = requestGetWithWaitRetry(peer, item.id, groupId) ?: return false
        if (ready.folder) {
            _state.update { it.copy(activeDownload = null) }
            return false
        }
        val expectedSize = ready.size
        val tmpDir = File(cacheDir, "shared-tmp").apply { mkdirs() }
        val tmpFile = File(tmpDir, "dl-${UUID.randomUUID()}.part")
        var completed = false

        try {
            val md = MessageDigest.getInstance("SHA-256")
            var offset = 0L
            var lastChunkMono = monoClock()

            _state.update {
                it.copy(
                    activeDownload = SharedFolderDownload(
                        itemId = item.id,
                        displayName = item.name,
                        totalBytes = expectedSize,
                        downloadedBytes = 0L,
                        waitingForWifi = false,
                        groupId = groupId,
                    ),
                )
            }

            FileOutputStream(tmpFile).use { fos ->
                while (true) {
                    if (stopRequested) return false
                    if (monoClock() - lastChunkMono > readGapLimitMs) {
                        // 60-second read gap -> refresh and restart with get at 0
                        return handleRefreshAndMaybeRestart(peer, item, groupId, allowRefreshRestart)
                    }

                    val reply = sendAndAwait(peer) { reqId ->
                        FolderRequest.Read(reqId, item.id, offset, groupId)
                    }
                    when (reply) {
                        is FolderReply.Data -> {
                            // Reject unexpected offset
                            if (reply.offset != offset) {
                                return handleRefreshAndMaybeRestart(peer, item, groupId, allowRefreshRestart)
                            }
                            val chunk = PhoneExtrasProtocol.decodeStrictBase64(
                                reply.dataBase64,
                                PhoneExtrasProtocol.MAX_CHUNK_BYTES,
                            ) ?: run {
                                _state.update { it.copy(activeDownload = null, errorMessage = "Invalid chunk encoding") }
                                return false
                            }
                            // Reject zero progress before EOF (zero-byte file still sends eof=true)
                            if (chunk.isEmpty() && !reply.eof) {
                                _state.update { it.copy(activeDownload = null, errorMessage = "Transfer stalled") }
                                return false
                            }
                            if (offset + chunk.size > expectedSize) {
                                _state.update { it.copy(activeDownload = null, errorMessage = "File exceeded declared size") }
                                return false
                            }
                            if (chunk.isNotEmpty()) {
                                fos.write(chunk)
                                md.update(chunk)
                                offset += chunk.size
                            }
                            lastChunkMono = monoClock()
                            _state.update { cur ->
                                cur.copy(
                                    activeDownload = cur.activeDownload?.copy(downloadedBytes = offset),
                                )
                            }
                            if (reply.eof) {
                                fos.flush()
                                val localSha = md.digest().joinToString("") { "%02x".format(it) }
                                if (offset != expectedSize || !localSha.equals(reply.sha256, ignoreCase = false)) {
                                    _state.update {
                                        it.copy(
                                            activeDownload = null,
                                            errorMessage = "Checksum mismatch",
                                        )
                                    }
                                    return false
                                }
                                completed = true
                                break
                            }
                        }
                        is FolderReply.Wait -> {
                            _state.update { cur ->
                                cur.copy(activeDownload = cur.activeDownload?.copy(waitingForWifi = true))
                            }
                            delay(waitBackoffMs.firstOrNull() ?: 5_000L)
                        }
                        is FolderReply.Refresh, null -> {
                            return handleRefreshAndMaybeRestart(peer, item, groupId, allowRefreshRestart)
                        }
                        is FolderReply.Stopped -> {
                            _state.update { it.copy(activeDownload = null) }
                            return false
                        }
                        else -> {
                            _state.update { it.copy(activeDownload = null) }
                            return false
                        }
                    }
                }
            }

            if (!completed) return false

            val safeName = PhoneExtrasProtocol.sanitizeLeafName(item.name)
            val published = publisher.publishVerifiedCopy(
                tempFile = tmpFile,
                sanitizedLeafName = safeName,
                expectedSha256 = sha256File(tmpFile),
                exportTreeUri = exportTreeUri,
            )
            if (published.isFailure) {
                val msg = published.exceptionOrNull()?.message ?: "Could not save copy"
                _state.update { it.copy(activeDownload = null, errorMessage = msg) }
                return false
            }

            _state.update { cur ->
                cur.copy(
                    activeDownload = if (groupId != null) cur.activeDownload else null,
                    verifiedIds = cur.verifiedIds + item.id,
                    errorMessage = null,
                )
            }
            return true
        } finally {
            tmpFile.delete()
        }
    }

    private suspend fun requestGetWithWaitRetry(
        peer: SharedPeerInfo,
        id: String,
        groupId: String?,
    ): FolderReply.Ready? {
        var attempt = 0
        while (!stopRequested) {
            val reply = sendAndAwait(peer) { reqId -> FolderRequest.Get(reqId, id, groupId) }
            when (reply) {
                is FolderReply.Ready -> {
                    _state.update { cur ->
                        cur.copy(activeDownload = cur.activeDownload?.copy(waitingForWifi = false))
                    }
                    return reply
                }
                is FolderReply.Wait -> {
                    _state.update { cur ->
                        cur.copy(activeDownload = cur.activeDownload?.copy(waitingForWifi = true))
                    }
                    val waitMs = waitBackoffMs[attempt.coerceAtMost(waitBackoffMs.lastIndex)]
                    attempt++
                    delay(waitMs)
                    val freshPeer = activeAllowedPeer() ?: return null
                    if (freshPeer.deviceId != peer.deviceId || freshPeer.certFingerprint != peer.certFingerprint) {
                        return null
                    }
                }
                is FolderReply.Refresh -> {
                    val refreshed = fetchAllPages(peer, "")
                    if (refreshed != null) {
                        folderPages[""] = refreshed
                        val sameNameNewId = refreshed.firstOrNull { it.id == id }
                        if (sameNameNewId == null) {
                            // Never silently redirect to a different item of the same name
                            val changed = refreshed.firstOrNull {
                                it.name == _state.value.activeDownload?.displayName
                            }
                            _state.update {
                                it.copy(
                                    items = refreshed,
                                    activeDownload = null,
                                    changedItemPrompt = changed,
                                )
                            }
                        } else {
                            _state.update { it.copy(items = refreshed, activeDownload = null) }
                        }
                    } else {
                        _state.update { it.copy(activeDownload = null) }
                    }
                    return null
                }
                else -> {
                    _state.update { it.copy(activeDownload = null) }
                    return null
                }
            }
        }
        return null
    }

    private suspend fun handleRefreshAndMaybeRestart(
        peer: SharedPeerInfo,
        item: SharedFolderItem,
        groupId: String?,
        allowRefreshRestart: Boolean,
    ): Boolean {
        val refreshed = fetchAllPages(peer, "")
        if (refreshed != null) {
            folderPages[""] = refreshed
            _state.update { it.copy(items = refreshed) }
        }
        if (!allowRefreshRestart || stopRequested) {
            _state.update { it.copy(activeDownload = null) }
            return false
        }
        // Only restart automatically if the exact opaque ID is still present; never redirect by name!
        val exactMatch = refreshed?.firstOrNull { it.id == item.id }
        if (exactMatch == null && groupId == null) {
            val changed = refreshed?.firstOrNull { it.name == item.name }
            _state.update { it.copy(activeDownload = null, changedItemPrompt = changed) }
            return false
        }
        return downloadSingleFile(peer, item, groupId, allowRefreshRestart = false)
    }

    private suspend fun fetchAllPages(peer: SharedPeerInfo, parentId: String): List<SharedFolderItem>? {
        val collected = mutableListOf<SharedFolderItem>()
        var offset = 0
        var pages = 0
        while (pages < 200) {
            val reply = sendAndAwait(peer) { reqId ->
                FolderRequest.ListItems(reqId, id = parentId, offset = offset)
            } as? FolderReply.ListReply ?: return null
            collected.addAll(reply.items)
            val next = reply.next ?: return collected
            if (next <= offset) return null
            offset = next
            pages++
        }
        return collected
    }

    private suspend fun sendAndAwait(
        peer: SharedPeerInfo,
        buildRequest: (Long) -> FolderRequest,
    ): FolderReply? = requestMutex.withLock {
        val curPeer = activeAllowedPeer() ?: return@withLock null
        if (curPeer.deviceId != peer.deviceId || curPeer.certFingerprint != peer.certFingerprint) {
            return@withLock null
        }
        val reqId = correlator.begin(curPeer.deviceId, curPeer.certFingerprint)
        val req = buildRequest(reqId)
        val payload = PhoneExtrasProtocol.encodeFolderRequest(req)
        val deferred = CompletableDeferred<FolderReply>()
        inFlightDeferred = deferred

        val sent = transport.sendFolderBytes(
            curPeer.deviceId,
            curPeer.certFingerprint,
            PhoneExtrasProtocol.nextFolderFilename(),
            payload,
        )
        if (!sent) {
            clearInFlight()
            return@withLock null
        }
        val reply = withTimeoutOrNull(requestTimeoutMs) { deferred.await() }
        if (reply == null) {
            clearInFlight()
        }
        reply
    }

    private fun activeAllowedPeer(): SharedPeerInfo? {
        val peer = transport.currentPeer() ?: return null
        if (!peer.isPaired || !peer.filesAllowed || peer.transport == TransportKind.NONE) return null
        return peer
    }

    private fun clearInFlight() {
        correlator.clear()
        inFlightDeferred?.cancel()
        inFlightDeferred = null
    }

    private fun abortInFlight(clearQueued: Boolean) {
        stopRequested = true
        downloadJob?.cancel()
        listJob?.cancel()
        clearInFlight()
        _state.update {
            it.copy(
                activeDownload = null,
                isLoading = false,
                queuedOfflineIds = if (clearQueued) emptySet() else it.queuedOfflineIds,
            )
        }
    }

    private fun loadOfflineCacheFor(deviceId: String, certFingerprint: String) {
        val map = readCacheFile()
        val entry = map["$deviceId:$certFingerprint"]
        if (entry == null) {
            folderPages.clear()
            _state.value = SharedFolderUiState(isOfflineCache = true)
            return
        }
        val items = entry.items.map {
            SharedFolderItem(
                id = it.id,
                name = it.name,
                folder = it.folder,
                size = it.size,
                count = it.count,
            )
        }
        folderPages.clear()
        folderPages[""] = items
        _state.value = SharedFolderUiState(
            hasSharedFeature = true,
            isLoading = false,
            isOfflineCache = true,
            lastListedTime = entry.lastListedTime,
            breadcrumb = emptyList(),
            items = items,
            queuedOfflineIds = entry.queuedIds.toSet(),
        )
    }

    private fun saveOfflineCache(
        deviceId: String,
        certFingerprint: String,
        hm: String,
        items: List<SharedFolderItem>,
        queuedIds: Set<String>,
    ) {
        val map = readCacheFile().toMutableMap()
        // Drop any old certificate entries for this deviceId on cert change
        map.keys.removeAll { it.startsWith("$deviceId:") && it != "$deviceId:$certFingerprint" }
        map["$deviceId:$certFingerprint"] = CachedPairingFolder(
            deviceId = deviceId,
            certFingerprint = certFingerprint,
            lastListedTime = hm,
            items = items.map { CachedFolderEntry(it.id, it.name, it.folder, it.size, it.count) },
            queuedIds = queuedIds.toList(),
        )
        writeCacheFile(map)
    }

    private fun purgeUnpairedCache(pairedDeviceIds: Set<String>, currentPeer: SharedPeerInfo?) {
        val map = readCacheFile().toMutableMap()
        val before = map.size
        map.entries.removeAll { (_, entry) ->
            entry.deviceId !in pairedDeviceIds ||
                (currentPeer != null &&
                    currentPeer.deviceId == entry.deviceId &&
                    currentPeer.certFingerprint != entry.certFingerprint)
        }
        if (map.size != before) {
            writeCacheFile(map)
        }
    }

    private fun readCacheFile(): Map<String, CachedPairingFolder> {
        if (!privateStoreFile.exists()) return emptyMap()
        return runCatching {
            json.decodeFromString<Map<String, CachedPairingFolder>>(privateStoreFile.readText(Charsets.UTF_8))
        }.getOrDefault(emptyMap())
    }

    private fun writeCacheFile(map: Map<String, CachedPairingFolder>) {
        runCatching {
            privateStoreFile.parentFile?.mkdirs()
            privateStoreFile.writeText(json.encodeToString(map), Charsets.UTF_8)
        }
    }

    private fun sha256File(file: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        FileInputStream(file).use { input ->
            val buf = ByteArray(8192)
            while (true) {
                val r = input.read(buf)
                if (r == -1) break
                md.update(buf, 0, r)
            }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }

    companion object {
        private const val TAG = "TigerSharedFolder"
        const val DEFAULT_TIMEOUT_MS = 8_000L
        const val READ_GAP_LIMIT_MS = 60_000L

        fun create(
            context: Context,
            deskFinder: DeskFinder,
            filesAllowedProvider: (String) -> Boolean,
        ): SharedFolderManager {
            val transport = object : SharedFolderTransport {
                override fun currentPeer(): SharedPeerInfo? {
                    val conn = deskFinder.activeConnection()
                        ?: deskFinder.desks.value.firstOrNull { it.isPaired }?.let {
                            deskFinder.connectionFor(it.deviceId)
                        }
                        ?: return null
                    val st = conn.state.value
                    return SharedPeerInfo(
                        deviceId = conn.deviceId,
                        certFingerprint = conn.certificateFingerprint,
                        transport = if (st.isReachable) st.transport else TransportKind.NONE,
                        isPaired = st.isPaired,
                        filesAllowed = filesAllowedProvider(conn.deviceId),
                    )
                }

                override suspend fun sendFolderBytes(
                    deviceId: String,
                    certFingerprint: String,
                    filename: String,
                    payload: ByteArray,
                ): Boolean {
                    val conn = deskFinder.activeConnection() ?: return false
                    if (conn.deviceId != deviceId || conn.certificateFingerprint != certFingerprint) return false
                    if (!conn.state.value.isPaired || !filesAllowedProvider(deviceId)) return false
                    return conn.sendBytes(filename, payload).isSuccess
                }
            }

            val publisher = object : SharedFilePublisher {
                override fun publishVerifiedCopy(
                    tempFile: File,
                    sanitizedLeafName: String,
                    expectedSha256: String,
                    exportTreeUri: Uri?,
                ): Result<String> = runCatching {
                    if (exportTreeUri != null) {
                        publishToSafTree(context, exportTreeUri, tempFile, sanitizedLeafName)
                    } else {
                        FileInputStream(tempFile).use { input ->
                            val saved = ReceivedFileStorage.saveStream(
                                context = context,
                                rawFilename = sanitizedLeafName,
                                expectedSize = tempFile.length(),
                                input = input,
                                onProgress = {},
                            )
                            if (!saved.sha256.equals(expectedSha256, ignoreCase = true)) {
                                ReceivedFileStorage.deleteFile(context, saved.uri)
                                throw IOException("Published copy checksum mismatch")
                            }
                            saved.uri.toString()
                        }
                    }
                }
            }

            return SharedFolderManager(
                cacheDir = context.cacheDir,
                privateStoreFile = File(context.filesDir, "tiger-shared-catalogue.json"),
                transport = transport,
                publisher = publisher,
            )
        }

        private fun publishToSafTree(
            context: Context,
            treeUri: Uri,
            tempFile: File,
            leafName: String,
        ): String {
            val resolver = context.contentResolver
            val parentDocId = DocumentsContract.getTreeDocumentId(treeUri)
            val parentUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, parentDocId)
            val mime = ReceivedFileStorage.mimeTypeFor(leafName)
            val created = DocumentsContract.createDocument(resolver, parentUri, mime, leafName)
                ?: throw IOException("Could not create destination file")
            try {
                resolver.openOutputStream(created)?.use { out ->
                    FileInputStream(tempFile).use { input ->
                        input.copyTo(out)
                        out.flush()
                    }
                } ?: throw IOException("Could not open destination stream")
                return created.toString()
            } catch (e: Exception) {
                runCatching { DocumentsContract.deleteDocument(resolver, created) }
                throw e
            }
        }
    }
}
