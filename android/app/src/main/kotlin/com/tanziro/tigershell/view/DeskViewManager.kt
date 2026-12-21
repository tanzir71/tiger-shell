/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.view

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.SystemClock
import com.tanziro.tigershell.desk.PhoneExtrasProtocol
import com.tanziro.tigershell.desk.RequestCorrelator
import com.tanziro.tigershell.desk.TransportKind
import com.tanziro.tigershell.desk.ViewReply
import com.tanziro.tigershell.desk.ViewRequest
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

data class ViewPeerInfo(
    val deviceId: String,
    val certFingerprint: String,
    val transport: TransportKind,
    val isPaired: Boolean,
    val isLocked: Boolean,
    val filesAllowed: Boolean,
    val trackpadAllowed: Boolean,
) {
    val canView: Boolean
        get() = isPaired && !isLocked && filesAllowed && trackpadAllowed && transport != TransportKind.NONE
}

interface DeskViewTransport {
    fun currentPeer(): ViewPeerInfo?
    suspend fun sendViewBytes(deviceId: String, certFingerprint: String, filename: String, payload: ByteArray): Boolean
}

enum class DeskViewPhase {
    IDLE,
    PENDING,
    ACTIVE,
    STOPPED,
}

data class DecodedFrame(
    val width: Int,
    val height: Int,
    val bitmap: Bitmap?,
)

data class DeskViewUiState(
    val phase: DeskViewPhase = DeskViewPhase.IDLE,
    val sessionId: String? = null,
    val frameId: String? = null,
    val frameWidth: Int = 0,
    val frameHeight: Int = 0,
    val frameBitmap: Bitmap? = null,
    val intervalSeconds: Int = 1,
    val frameAgeSeconds: Int = 0,
    val frameUsed: Boolean = false,
    val transport: TransportKind = TransportKind.NONE,
    val canReconnect: Boolean = false,
    val statusNote: String? = null,
)

class DeskViewManager(
    private val transport: DeskViewTransport,
    dispatcher: CoroutineDispatcher = Dispatchers.IO,
    private val requestTimeoutMs: Long = DEFAULT_REQUEST_TIMEOUT_MS,
    private val pendingPollIntervalMs: Long = PENDING_POLL_MS,
    private val approvalTimeoutMs: Long = APPROVAL_TIMEOUT_MS,
    private val contactTimeoutMs: Long = CONTACT_TIMEOUT_MS,
    private val monoClock: () -> Long = { SystemClock.elapsedRealtime() },
    private val jpegDecoder: (ByteArray, Int, Int) -> DecodedFrame? = ::decodeBitmapInMemory,
) {
    private val scope = CoroutineScope(dispatcher + SupervisorJob())
    private val requestMutex = Mutex()
    private val correlator = RequestCorrelator()

    @Volatile
    private var inFlightDeferred: CompletableDeferred<ViewReply>? = null

    @Volatile
    private var sessionPeer: Pair<String, String>? = null

    @Volatile
    private var frameReceivedMonoMs: Long = 0L

    @Volatile
    private var lastContactMonoMs: Long = 0L

    private var pollJob: Job? = null
    private var ageTickerJob: Job? = null

    private val _state = MutableStateFlow(DeskViewUiState())
    val state: StateFlow<DeskViewUiState> = _state.asStateFlow()

    /**
     * Deliberate phone action to open a Slow Look session.
     * Never auto-reopens denied or timed-out sessions.
     */
    fun openSession() {
        val peer = transport.currentPeer()
        if (peer == null || !peer.canView) {
            clearMemoryAndStop(canReconnect = false, note = "Enable Files and Trackpad in settings first.")
            return
        }
        stopJobsOnly()
        clearInFlight()
        sessionPeer = peer.deviceId to peer.certFingerprint
        lastContactMonoMs = monoClock()
        _state.value = DeskViewUiState(
            phase = DeskViewPhase.PENDING,
            transport = peer.transport,
            intervalSeconds = if (peer.transport == TransportKind.BLUETOOTH) 4 else 1,
        )

        pollJob = scope.launch {
            try {
                val openReply = sendAndAwait(peer) { reqId -> ViewRequest.Open(reqId) }
                if (openReply !is ViewReply.Pending) {
                    clearMemoryAndStop(canReconnect = false, note = "The desk did not accept screen sharing.")
                    return@launch
                }
                val session = openReply.session
                lastContactMonoMs = monoClock()
                _state.update { it.copy(phase = DeskViewPhase.PENDING, sessionId = session) }

                val pendingDeadline = monoClock() + approvalTimeoutMs
                while (true) {
                    val curPeer = transport.currentPeer()
                    if (curPeer == null ||
                        !curPeer.canView ||
                        curPeer.deviceId != peer.deviceId ||
                        curPeer.certFingerprint != peer.certFingerprint
                    ) {
                        sendDoneBestEffort(peer, session)
                        clearMemoryAndStop(canReconnect = false)
                        return@launch
                    }

                    val curState = _state.value
                    val now = monoClock()
                    if (curState.phase == DeskViewPhase.PENDING && now >= pendingDeadline) {
                        sendDoneBestEffort(peer, session)
                        clearMemoryAndStop(canReconnect = false, note = "No answer from the desk.")
                        return@launch
                    }
                    if (curState.phase == DeskViewPhase.ACTIVE && now - lastContactMonoMs > contactTimeoutMs) {
                        sendDoneBestEffort(peer, session)
                        clearMemoryAndStop(canReconnect = true)
                        return@launch
                    }

                    val reply = sendAndAwait(peer) { reqId -> ViewRequest.Next(reqId, session) }
                    when (reply) {
                        is ViewReply.Picture -> {
                            if (reply.session != session) {
                                clearMemoryAndStop(canReconnect = false)
                                return@launch
                            }
                            val jpegBytes = PhoneExtrasProtocol.decodeStrictBase64(
                                reply.jpegBase64,
                                PhoneExtrasProtocol.MAX_RESPONSE_BYTES,
                            )
                            val decoded = jpegBytes?.let { jpegDecoder(it, reply.width, reply.height) }
                            if (decoded == null) {
                                delay(pendingPollIntervalMs)
                                continue
                            }
                            lastContactMonoMs = monoClock()
                            frameReceivedMonoMs = lastContactMonoMs
                            _state.update {
                                it.copy(
                                    phase = DeskViewPhase.ACTIVE,
                                    sessionId = session,
                                    frameId = reply.frame,
                                    frameWidth = decoded.width,
                                    frameHeight = decoded.height,
                                    frameBitmap = decoded.bitmap,
                                    intervalSeconds = reply.seconds,
                                    frameAgeSeconds = 0,
                                    frameUsed = false,
                                    transport = curPeer.transport,
                                    canReconnect = false,
                                    statusNote = null,
                                )
                            }
                            startAgeTicker()
                            delay(reply.seconds * 1_000L)
                        }
                        is ViewReply.Pending -> {
                            if (reply.session != session) {
                                clearMemoryAndStop(canReconnect = false)
                                return@launch
                            }
                            lastContactMonoMs = monoClock()
                            delay(pendingPollIntervalMs)
                        }
                        is ViewReply.Stopped -> {
                            val wasActive = _state.value.phase == DeskViewPhase.ACTIVE
                            clearMemoryAndStop(canReconnect = wasActive)
                            return@launch
                        }
                        null -> {
                            val elapsed = monoClock() - lastContactMonoMs
                            if (elapsed > contactTimeoutMs) {
                                clearMemoryAndStop(canReconnect = _state.value.phase == DeskViewPhase.ACTIVE)
                                return@launch
                            }
                            delay(pendingPollIntervalMs)
                        }
                        else -> delay(pendingPollIntervalMs)
                    }
                }
            } catch (_: CancellationException) {
                // Cancelled cleanly via Done / background / peer loss
            }
        }
    }

    /**
     * Sends a single-use frame-bound left or right press.
     * Never queues taps or replays a frame.
     */
    fun sendPress(button: String, xFraction: Double, yFraction: Double): Boolean {
        if (button != "left" && button != "right") return false
        if (xFraction < 0.0 || xFraction >= 1.0 || yFraction < 0.0 || yFraction >= 1.0) return false
        val cur = _state.value
        if (cur.phase != DeskViewPhase.ACTIVE) return false
        val session = cur.sessionId ?: return false
        val frame = cur.frameId ?: return false
        if (cur.frameUsed) return false

        val maxAgeMs = if (cur.intervalSeconds >= 4 || cur.transport == TransportKind.BLUETOOTH) 5_000L else 2_000L
        if (monoClock() - frameReceivedMonoMs > maxAgeMs) {
            return false
        }

        val peer = transport.currentPeer() ?: return false
        val expectedPeer = sessionPeer ?: return false
        if (!peer.canView || peer.deviceId != expectedPeer.first || peer.certFingerprint != expectedPeer.second) {
            closeSession()
            return false
        }

        // Single-use frame guard: mark used immediately so rapid taps cannot queue or replay
        _state.update { it.copy(frameUsed = true) }

        scope.launch {
            val reply = sendAndAwait(peer) { reqId ->
                ViewRequest.Press(
                    request = reqId,
                    session = session,
                    frame = frame,
                    button = button,
                    x = xFraction,
                    y = yFraction,
                )
            }
            when (reply) {
                is ViewReply.Pressed -> {
                    lastContactMonoMs = monoClock()
                }
                is ViewReply.Stale -> {
                    // Never replay; simply wait for next fresh frame
                    lastContactMonoMs = monoClock()
                }
                is ViewReply.Stopped -> {
                    clearMemoryAndStop(canReconnect = true)
                }
                else -> Unit
            }
        }
        return true
    }

    fun onIncomingViewMessage(deviceId: String, certFingerprint: String, bytes: ByteArray) {
        val reply = PhoneExtrasProtocol.decodeViewReply(bytes) ?: return
        val peer = transport.currentPeer()
        if (peer == null ||
            !peer.canView ||
            peer.deviceId != deviceId ||
            peer.certFingerprint != certFingerprint
        ) {
            return
        }
        if (correlator.consumeIfMatches(deviceId, certFingerprint, reply.request)) {
            inFlightDeferred?.complete(reply)
        }
    }

    fun onPeerStateChanged(peer: ViewPeerInfo?) {
        val expected = sessionPeer ?: return
        if (peer == null ||
            !peer.canView ||
            peer.deviceId != expected.first ||
            peer.certFingerprint != expected.second
        ) {
            closeSession()
        }
    }

    fun onBackgrounded() {
        if (_state.value.phase == DeskViewPhase.PENDING || _state.value.phase == DeskViewPhase.ACTIVE) {
            closeSession()
        }
    }

    fun closeSession() {
        val session = _state.value.sessionId
        val expected = sessionPeer
        stopJobsOnly()
        clearInFlight()
        // Immediately wipe frame from memory
        clearMemoryAndStop(canReconnect = false)

        if (session != null && expected != null) {
            val peer = transport.currentPeer()
            if (peer != null &&
                peer.deviceId == expected.first &&
                peer.certFingerprint == expected.second &&
                peer.transport != TransportKind.NONE
            ) {
                scope.launch {
                    sendDoneBestEffort(peer, session)
                }
            }
        }
    }

    private suspend fun sendDoneBestEffort(peer: ViewPeerInfo, session: String) {
        // Fire-and-forget done packet: never mutate or clear a newer session's correlator state
        val reqId = System.nanoTime() and 0x001F_FFFF_FFFF_FFFFL
        val payload = PhoneExtrasProtocol.encodeViewRequest(ViewRequest.Done(reqId, session))
        runCatching {
            transport.sendViewBytes(
                peer.deviceId,
                peer.certFingerprint,
                PhoneExtrasProtocol.nextViewFilename(),
                payload,
            )
        }
    }

    private fun startAgeTicker() {
        if (ageTickerJob?.isActive == true) return
        ageTickerJob = scope.launch {
            while (_state.value.phase == DeskViewPhase.ACTIVE) {
                delay(500L)
                if (frameReceivedMonoMs > 0L) {
                    val ageSec = ((monoClock() - frameReceivedMonoMs) / 1_000L).toInt().coerceAtLeast(0)
                    _state.update { cur ->
                        if (cur.phase == DeskViewPhase.ACTIVE && cur.frameAgeSeconds != ageSec) {
                            cur.copy(frameAgeSeconds = ageSec)
                        } else {
                            cur
                        }
                    }
                }
            }
        }
    }

    private suspend fun sendAndAwait(
        peer: ViewPeerInfo,
        buildRequest: (Long) -> ViewRequest,
    ): ViewReply? = requestMutex.withLock {
        val curPeer = transport.currentPeer() ?: return@withLock null
        if (!curPeer.canView ||
            curPeer.deviceId != peer.deviceId ||
            curPeer.certFingerprint != peer.certFingerprint
        ) {
            return@withLock null
        }
        val reqId = correlator.begin(curPeer.deviceId, curPeer.certFingerprint)
        val payload = PhoneExtrasProtocol.encodeViewRequest(buildRequest(reqId))
        val deferred = CompletableDeferred<ViewReply>()
        inFlightDeferred = deferred

        val sent = transport.sendViewBytes(
            curPeer.deviceId,
            curPeer.certFingerprint,
            PhoneExtrasProtocol.nextViewFilename(),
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

    private fun stopJobsOnly() {
        pollJob?.cancel()
        pollJob = null
        ageTickerJob?.cancel()
        ageTickerJob = null
    }

    private fun clearInFlight() {
        correlator.clear()
        inFlightDeferred?.cancel()
        inFlightDeferred = null
    }

    private fun clearMemoryAndStop(canReconnect: Boolean, note: String? = null) {
        stopJobsOnly()
        sessionPeer = null
        frameReceivedMonoMs = 0L
        _state.value = DeskViewUiState(
            phase = DeskViewPhase.STOPPED,
            frameBitmap = null,
            sessionId = null,
            frameId = null,
            canReconnect = canReconnect,
            statusNote = note,
        )
    }

    companion object {
        const val DEFAULT_REQUEST_TIMEOUT_MS = 6_000L
        const val PENDING_POLL_MS = 1_000L
        const val APPROVAL_TIMEOUT_MS = 30_000L
        const val CONTACT_TIMEOUT_MS = 20_000L

        fun decodeBitmapInMemory(bytes: ByteArray, declaredWidth: Int, declaredHeight: Int): DecodedFrame? {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, bounds)
            val w = bounds.outWidth
            val h = bounds.outHeight
            if (w !in 1..PhoneExtrasProtocol.MAX_VIEW_WIDTH || h !in 1..PhoneExtrasProtocol.MAX_VIEW_HEIGHT) {
                return null
            }
            if (w != declaredWidth || h != declaredHeight) {
                return null
            }
            val bmp = BitmapFactory.decodeByteArray(bytes, 0, bytes.size) ?: return null
            return DecodedFrame(width = w, height = h, bitmap = bmp)
        }

        fun create(
            deskFinder: DeskFinder,
            isLockedProvider: () -> Boolean,
            filesAllowedProvider: (String) -> Boolean,
            trackpadAllowedProvider: (String) -> Boolean,
        ): DeskViewManager {
            val transport = object : DeskViewTransport {
                override fun currentPeer(): ViewPeerInfo? {
                    val conn = deskFinder.activeConnection() ?: return null
                    val st = conn.state.value
                    return ViewPeerInfo(
                        deviceId = conn.deviceId,
                        certFingerprint = conn.certificateFingerprint,
                        transport = if (st.isReachable) st.transport else TransportKind.NONE,
                        isPaired = st.isPaired,
                        isLocked = isLockedProvider(),
                        filesAllowed = filesAllowedProvider(conn.deviceId),
                        trackpadAllowed = trackpadAllowedProvider(conn.deviceId),
                    )
                }

                override suspend fun sendViewBytes(
                    deviceId: String,
                    certFingerprint: String,
                    filename: String,
                    payload: ByteArray,
                ): Boolean {
                    val conn = deskFinder.activeConnection() ?: return false
                    if (conn.deviceId != deviceId || conn.certificateFingerprint != certFingerprint) return false
                    if (!conn.state.value.isPaired ||
                        !filesAllowedProvider(deviceId) ||
                        !trackpadAllowedProvider(deviceId)
                    ) {
                        return false
                    }
                    return conn.sendBytes(filename, payload).isSuccess
                }
            }
            return DeskViewManager(transport = transport)
        }
    }
}
