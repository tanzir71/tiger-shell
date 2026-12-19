/*
 * SPDX-FileCopyrightText: 2023 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: decoupled from Device.kt and replaced KDE string lookups with typed PairingFailureReason.
 */
package com.tanziro.tigershell.link.kde

import android.util.Log
import com.tanziro.tigershell.link.kde.helpers.security.SslHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancelChildren
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.bouncycastle.util.Arrays
import java.security.MessageDigest
import java.security.cert.Certificate
import java.util.Formatter
import kotlin.time.Duration.Companion.seconds

enum class PairingFailureReason {
    NOT_REACHABLE,
    TIMED_OUT,
    CLOCKS_MISMATCH,
    CANCELED_BY_PEER,
    CANCELED_BY_USER,
}

interface PairingPeer {
    val protocolVersion: Int
    val certificate: Certificate
    val isReachable: Boolean
    fun sendPairingPacket(np: NetworkPacket, callback: SendPacketCallback? = null)
}

interface SendPacketCallback {
    fun onSuccess() {}
    fun onFailure(e: Throwable) {}
    fun onPayloadProgressChanged(percent: Int) {}
}

class PairingHandler(
    private val peer: PairingPeer,
    private val callback: PairingCallback,
    @Volatile var state: PairState,
) {
    enum class PairState {
        NotPaired,
        Requested,
        RequestedByPeer,
        Paired,
    }

    interface PairingCallback {
        fun incomingPairRequest()
        fun pairingFailed(reason: PairingFailureReason)
        fun pairingSuccessful()
        fun unpaired()
    }

    private val pairingJob = SupervisorJob()
    private val pairingScope = CoroutineScope(Dispatchers.IO + pairingJob)
    private var pairingTimestamp = 0L

    fun packetReceived(np: NetworkPacket) {
        val wantsPair = np.getBoolean("pair")
        if (wantsPair) {
            when (state) {
                PairState.Requested -> {
                    cancelTimer()
                    pairingDone()
                }
                PairState.RequestedByPeer -> {
                    Log.w("PairingHandler", "Ignoring second pairing request before timeout")
                }
                PairState.Paired, PairState.NotPaired -> {
                    if (state == PairState.Paired) {
                        Log.w("PairingHandler", "Received pairing request from a device we already trusted.")
                        state = PairState.NotPaired
                        callback.unpaired()
                    }

                    if (peer.protocolVersion >= 8) {
                        pairingTimestamp = np.getLong("timestamp", -1L)
                        if (pairingTimestamp == -1L) {
                            state = PairState.NotPaired
                            callback.unpaired()
                            return
                        }
                        val currentTimestamp = System.currentTimeMillis() / 1000L
                        if (pairingTimestamp < currentTimestamp - ALLOWED_TIMESTAMP_DIFF_SECONDS ||
                            pairingTimestamp > currentTimestamp + ALLOWED_TIMESTAMP_DIFF_SECONDS
                        ) {
                            state = PairState.NotPaired
                            callback.pairingFailed(PairingFailureReason.CLOCKS_MISMATCH)
                            return
                        }
                    }

                    state = PairState.RequestedByPeer

                    pairingScope.launch {
                        delay(25.seconds)
                        Log.w("PairingHandler", "Unpairing (incoming pair request timed out)")
                        this@PairingHandler.state = PairState.NotPaired
                        callback.pairingFailed(PairingFailureReason.TIMED_OUT)
                    }

                    callback.incomingPairRequest()
                }
            }
        } else {
            cancelTimer()
            Log.i("PairingHandler", "Unpair request received")
            when (state) {
                PairState.NotPaired -> Unit
                PairState.Requested, PairState.RequestedByPeer -> {
                    state = PairState.NotPaired
                    callback.pairingFailed(PairingFailureReason.CANCELED_BY_PEER)
                }
                PairState.Paired -> {
                    state = PairState.NotPaired
                    callback.unpaired()
                }
            }
        }
    }

    fun verificationKey(): String? {
        return if (peer.protocolVersion >= 8) {
            if (state != PairState.Requested && state != PairState.RequestedByPeer) {
                null
            } else {
                getVerificationKey(SslHelper.certificate, peer.certificate, pairingTimestamp)
            }
        } else {
            getVerificationKeyV7(SslHelper.certificate, peer.certificate)
        }
    }

    fun requestPairing() {
        cancelTimer()

        if (state == PairState.Paired) {
            return
        }

        if (state == PairState.RequestedByPeer) {
            acceptPairing()
            return
        }

        if (!peer.isReachable) {
            callback.pairingFailed(PairingFailureReason.NOT_REACHABLE)
            return
        }

        state = PairState.Requested

        pairingScope.launch {
            delay(30.seconds)
            Log.w("PairingHandler", "Pairing request timed out")
            this@PairingHandler.state = PairState.NotPaired
            callback.pairingFailed(PairingFailureReason.TIMED_OUT)
        }

        val statusCallback = object : SendPacketCallback {
            override fun onFailure(e: Throwable) {
                cancelTimer()
                Log.e("PairingHandler", "Exception sending pairing request", e)
                this@PairingHandler.state = PairState.NotPaired
                callback.pairingFailed(PairingFailureReason.NOT_REACHABLE)
            }
        }
        val np = NetworkPacket(NetworkPacket.PACKET_TYPE_PAIR)
        np["pair"] = true
        pairingTimestamp = System.currentTimeMillis() / 1000L
        np["timestamp"] = pairingTimestamp
        peer.sendPairingPacket(np, statusCallback)
    }

    fun acceptPairing() {
        if (state == PairState.Paired) return
        if (state != PairState.RequestedByPeer) return

        cancelTimer()
        val stateCallback = object : SendPacketCallback {
            override fun onSuccess() {
                pairingDone()
            }

            override fun onFailure(e: Throwable) {
                Log.e("PairingHandler", "Exception sending accept pairing packet", e)
                this@PairingHandler.state = PairState.NotPaired
                callback.pairingFailed(PairingFailureReason.NOT_REACHABLE)
            }
        }
        val np = NetworkPacket(NetworkPacket.PACKET_TYPE_PAIR)
        np["pair"] = true
        peer.sendPairingPacket(np, stateCallback)
    }

    fun cancelPairing() {
        if (state != PairState.Requested && state != PairState.RequestedByPeer) return
        cancelTimer()
        state = PairState.NotPaired
        val np = NetworkPacket(NetworkPacket.PACKET_TYPE_PAIR)
        np["pair"] = false
        peer.sendPairingPacket(np)
        callback.pairingFailed(PairingFailureReason.CANCELED_BY_USER)
    }

    fun pairingDone() {
        Log.i("PairingHandler", "Pairing done")
        state = PairState.Paired
        runCatching {
            callback.pairingSuccessful()
        }.onFailure { e ->
            Log.e("PairingHandler", "Exception in pairingSuccessful callback, unpairing", e)
            state = PairState.NotPaired
        }
    }

    fun unpair() {
        cancelTimer()
        state = PairState.NotPaired
        if (peer.isReachable) {
            val np = NetworkPacket(NetworkPacket.PACKET_TYPE_PAIR)
            np["pair"] = false
            peer.sendPairingPacket(np)
        }
        callback.unpaired()
    }

    private fun cancelTimer() {
        pairingJob.cancelChildren()
    }

    companion object {
        private const val ALLOWED_TIMESTAMP_DIFF_SECONDS = 1_800 // 30 minutes

        private fun sortedConcat(a: ByteArray, b: ByteArray): ByteArray {
            return if (Arrays.compareUnsigned(a, b) < 0) {
                b + a
            } else {
                a + b
            }
        }

        private fun humanReadableHash(bytes: ByteArray): String {
            val hash = MessageDigest.getInstance("SHA-256").digest(bytes)
            val formatter = Formatter()
            for (value in hash) {
                formatter.format("%02x", value)
            }
            return formatter.toString().substring(0, 8).uppercase()
        }

        fun getVerificationKey(certificateA: Certificate, certificateB: Certificate, timestamp: Long): String {
            val certsConcat = sortedConcat(certificateA.publicKey.encoded, certificateB.publicKey.encoded)
            return humanReadableHash(certsConcat + timestamp.toString().toByteArray())
        }

        fun getVerificationKeyV7(certificateA: Certificate, certificateB: Certificate): String {
            val certsConcat = sortedConcat(certificateA.publicKey.encoded, certificateB.publicKey.encoded)
            return humanReadableHash(certsConcat)
        }
    }
}
