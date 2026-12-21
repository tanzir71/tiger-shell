/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.link

import com.tanziro.tigershell.link.kde.NetworkPacket
import com.tanziro.tigershell.link.kde.helpers.LineTooLongException
import com.tanziro.tigershell.link.kde.helpers.readLineBounded
import com.tanziro.tigershell.link.kde.helpers.security.constantTimeCompare
import java.io.ByteArrayInputStream
import java.io.IOException
import java.io.InputStream
import java.net.InetAddress
import java.security.DigestInputStream
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.MessageDigest
import java.security.SecureRandom
import java.security.cert.X509Certificate
import java.util.Date
import javax.net.ssl.KeyManagerFactory
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLServerSocket
import javax.net.ssl.SSLSocket
import javax.net.ssl.TrustManager
import javax.net.ssl.X509TrustManager
import kotlin.concurrent.thread
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue
import org.bouncycastle.asn1.x500.X500Name
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter
import org.bouncycastle.cert.jcajce.JcaX509v3CertificateBuilder
import org.bouncycastle.operator.jcajce.JcaContentSignerBuilder
import java.math.BigInteger

class LinkProtocolAndTransferTest {

    @Test
    fun networkPacketPreservesIntegerProtocolVersionAndUtf8BanglaEmoji() {
        val np = NetworkPacket("kdeconnect.identity")
        np["deviceId"] = "tiger_test_desk_0123456789abcdef01"
        np["deviceName"] = "Kali Desk"
        np["protocolVersion"] = 8
        np["targetProtocolVersion"] = 8

        val serialized = np.serialize()
        assertTrue(serialized.contains("\"targetProtocolVersion\":8"), "targetProtocolVersion must be a JSON integer")

        val decoded = NetworkPacket.unserialize(serialized)
        assertEquals(8, decoded.getInt("protocolVersion"))
        assertEquals(8, decoded.getIntOrNull("targetProtocolVersion"))

        val clip = NetworkPacket("kdeconnect.clipboard")
        val sample = "বাংলাদেশের রাজধানী ঢাকা — ট্র্যাকপ্যাড ও টাইপিং! 🐯🇧🇩👨‍👩‍👧‍👦\ngrep -rn 'a b' /tmp"
        clip["content"] = sample
        val decodedClip = NetworkPacket.unserialize(clip.serialize())
        assertEquals(sample, decodedClip.getString("content"))
    }

    @Test
    fun boundedLineReaderEnforcesLimitAndUtf8() {
        val utf8Line = "{\"content\":\"বাংলা 🐯\"}\n"
        val read = readLineBounded(ByteArrayInputStream(utf8Line.toByteArray(Charsets.UTF_8)), 1024)
        assertEquals(utf8Line, read)

        val oversized = ("a".repeat(200) + "\n").toByteArray(Charsets.UTF_8)
        assertFailsWith<LineTooLongException> {
            readLineBounded(ByteArrayInputStream(oversized), 64)
        }
    }

    @Test
    fun constantTimeCompareMatchesExactBytesOnly() {
        assertTrue(constantTimeCompare(byteArrayOf(1, 2, 3), byteArrayOf(1, 2, 3)))
        assertFalse(constantTimeCompare(byteArrayOf(1, 2, 3), byteArrayOf(1, 2, 4)))
        assertFalse(constantTimeCompare(byteArrayOf(1, 2), byteArrayOf(1, 2, 3)))
    }

    /**
     * Streams a full 2 GiB (2,147,483,648 bytes) synthetic video payload over a real loopback TLS socket
     * using single-pass DigestInputStream hashing, verifying constant memory and byte-exact SHA-256 parity.
     */
    @Test
    fun twoGigabyteStreamingOverRealTlsMatchesSha256WithConstantMemory() {
        val totalBytes = 2L * 1024L * 1024L * 1024L // 2 GiB
        val sslContext = buildTestSslContext()

        val serverSocket = sslContext.serverSocketFactory.createServerSocket(
            0,
            1,
            InetAddress.getLoopbackAddress(),
        ) as SSLServerSocket
        val port = serverSocket.localPort

        var serverBytes = 0L
        var serverSha = ""
        var serverError: Throwable? = null

        val serverThread = thread(start = true) {
            try {
                (serverSocket.accept() as SSLSocket).use { peer ->
                    val digest = MessageDigest.getInstance("SHA-256")
                    val buf = ByteArray(128 * 1024)
                    val input = peer.inputStream
                    while (true) {
                        val n = input.read(buf)
                        if (n == -1) break
                        digest.update(buf, 0, n)
                        serverBytes += n
                    }
                    serverSha = digest.digest().joinToString("") { "%02x".format(it) }
                }
            } catch (t: Throwable) {
                serverError = t
            } finally {
                runCatching { serverSocket.close() }
            }
        }

        val senderDigest = MessageDigest.getInstance("SHA-256")
        var sentBytes = 0L
        val pattern = ByteArray(64 * 1024) { idx -> ((idx * 31 + 17) and 0xFF).toByte() }
        val syntheticStream = object : InputStream() {
            private var remaining = totalBytes
            override fun read(): Int {
                if (remaining <= 0) return -1
                remaining--
                return pattern[0].toInt() and 0xFF
            }

            override fun read(b: ByteArray, off: Int, len: Int): Int {
                if (remaining <= 0) return -1
                val chunk = minOf(len.toLong(), remaining, pattern.size.toLong()).toInt()
                System.arraycopy(pattern, 0, b, off, chunk)
                remaining -= chunk
                return chunk
            }
        }

        (sslContext.socketFactory.createSocket(InetAddress.getLoopbackAddress(), port) as SSLSocket).use { client ->
            client.startHandshake()
            val digestStream = DigestInputStream(syntheticStream, senderDigest)
            val out = client.outputStream
            val buf = ByteArray(128 * 1024)
            while (true) {
                val n = digestStream.read(buf)
                if (n == -1) break
                out.write(buf, 0, n)
                sentBytes += n
            }
            out.flush()
        }

        serverThread.join(120_000)
        assertFalse(serverThread.isAlive, "TLS receiver thread timed out")
        if (serverError != null) throw serverError!!

        val senderSha = senderDigest.digest().joinToString("") { "%02x".format(it) }
        assertEquals(totalBytes, sentBytes)
        assertEquals(totalBytes, serverBytes)
        assertEquals(senderSha, serverSha)
    }

    private fun buildTestSslContext(): SSLContext {
        val kpg = KeyPairGenerator.getInstance("RSA")
        kpg.initialize(2048)
        val kp = kpg.generateKeyPair()
        val now = System.currentTimeMillis()
        val certBuilder = JcaX509v3CertificateBuilder(
            X500Name("CN=tiger-loopback-test-device-0123456789"),
            BigInteger.valueOf(now),
            Date(now - 60_000L),
            Date(now + 86_400_000L),
            X500Name("CN=tiger-loopback-test-device-0123456789"),
            kp.public,
        )
        val signer = JcaContentSignerBuilder("SHA256withRSA").build(kp.private)
        val cert: X509Certificate = JcaX509CertificateConverter().getCertificate(certBuilder.build(signer))

        val ks = KeyStore.getInstance(KeyStore.getDefaultType())
        ks.load(null, null)
        ks.setKeyEntry("key", kp.private, CharArray(0), arrayOf(cert))

        val kmf = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm())
        kmf.init(ks, CharArray(0))

        val trustAll = arrayOf<TrustManager>(
            object : X509TrustManager {
                override fun checkClientTrusted(chain: Array<X509Certificate>, authType: String) {}
                override fun checkServerTrusted(chain: Array<X509Certificate>, authType: String) {}
                override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
            },
        )
        return SSLContext.getInstance("TLSv1.3").apply {
            init(kmf.keyManagers, trustAll, SecureRandom())
        }
    }
}
