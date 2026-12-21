/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Tiger Shell contributors
 */
package com.tanziro.tigershell.desk

import java.util.Base64
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class PhoneExtrasProtocolTest {

    @Test
    fun filenameMatchingAndGeneration() {
        assertTrue(PhoneExtrasProtocol.isFolderControlFile("tiger-folder-1.json"))
        assertTrue(PhoneExtrasProtocol.isFolderControlFile("tiger-folder-1234567890123456.json"))
        assertFalse(PhoneExtrasProtocol.isFolderControlFile("tiger-folder-12345678901234567.json"))
        assertFalse(PhoneExtrasProtocol.isFolderControlFile("tiger-folder-abc.json"))
        assertFalse(PhoneExtrasProtocol.isFolderControlFile("../tiger-folder-1.json"))

        assertTrue(PhoneExtrasProtocol.isViewControlFile("tiger-view-42.json"))
        assertFalse(PhoneExtrasProtocol.isViewControlFile("tiger-view-.json"))
        assertTrue(PhoneExtrasProtocol.isFolderControlFile(PhoneExtrasProtocol.nextFolderFilename()))
        assertTrue(PhoneExtrasProtocol.isViewControlFile(PhoneExtrasProtocol.nextViewFilename()))
    }

    @Test
    fun sanitizeUntrustedLeafNames() {
        assertEquals("passwd", PhoneExtrasProtocol.sanitizeLeafName("../../etc/passwd"))
        assertEquals("report.pdf", PhoneExtrasProtocol.sanitizeLeafName("C:\\Users\\x\\report.pdf"))
        assertEquals("secret", PhoneExtrasProtocol.sanitizeLeafName(".secret"))
        assertEquals("file", PhoneExtrasProtocol.sanitizeLeafName("..."))
        assertEquals("a_b.txt", PhoneExtrasProtocol.sanitizeLeafName("a..b.txt"))
        val longName = "ক".repeat(200)
        assertTrue(PhoneExtrasProtocol.sanitizeLeafName(longName).toByteArray(Charsets.UTF_8).size <= 255)
    }

    @Test
    fun folderCodecsMatchDesktopContract() {
        val listReq = PhoneExtrasProtocol.encodeFolderRequest(FolderRequest.ListItems(request = 1)).toString(Charsets.UTF_8)
        assertTrue(listReq.contains("\"v\":1"))
        assertTrue(listReq.contains("\"op\":\"list\""))
        assertTrue(listReq.contains("\"request\":1"))

        val readReq = PhoneExtrasProtocol.encodeFolderRequest(
            FolderRequest.Read(request = 9, id = "child1", offset = 36864L, group = "folder1"),
        ).toString(Charsets.UTF_8)
        assertTrue(readReq.contains("\"group\":\"folder1\""))
        assertTrue(readReq.contains("\"offset\":36864"))

        val listReplyJson = """{"v":1,"request":1,"op":"list","items":[{"id":"abc","name":"Router report.pdf","folder":false,"size":1234,"count":0}],"next":null}"""
        val decoded = PhoneExtrasProtocol.decodeFolderReply(listReplyJson.toByteArray()) as? FolderReply.ListReply
        assertNotNull(decoded)
        assertEquals(1L, decoded.request)
        assertEquals(1, decoded.items.size)
        assertEquals("Router report.pdf", decoded.items[0].name)
        assertNull(decoded.next)

        // Reject wrong version or invalid eof sha256
        assertNull(PhoneExtrasProtocol.decodeFolderReply("""{"v":2,"request":1,"op":"wait"}""".toByteArray()))
        assertNull(PhoneExtrasProtocol.decodeFolderReply("""{"v":1,"request":1,"op":"data","offset":0,"data":"","eof":true,"sha256":"NOTHEX"}""".toByteArray()))

        // Valid zero-byte file EOF with real sha256 of empty bytes
        val emptySha = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        val emptyData = PhoneExtrasProtocol.decodeFolderReply(
            """{"v":1,"request":2,"op":"data","offset":0,"data":"","eof":true,"sha256":"$emptySha"}""".toByteArray(),
        ) as? FolderReply.Data
        assertNotNull(emptyData)
        assertTrue(emptyData.eof)
        assertEquals(emptySha, emptyData.sha256)

        // Reject chunk > 36864 bytes or bad base64
        val oversized = Base64.getEncoder().encodeToString(ByteArray(PhoneExtrasProtocol.MAX_CHUNK_BYTES + 1))
        assertNull(PhoneExtrasProtocol.decodeStrictBase64(oversized, PhoneExtrasProtocol.MAX_CHUNK_BYTES))
        assertNull(PhoneExtrasProtocol.decodeStrictBase64("not base64!!", PhoneExtrasProtocol.MAX_CHUNK_BYTES))
    }

    @Test
    fun viewCodecsEnforceBoundsAndDimensions() {
        val pressReq = PhoneExtrasProtocol.encodeViewRequest(
            ViewRequest.Press(request = 5, session = "s1", frame = "f1", button = "right", x = 0.25, y = 0.75),
        ).toString(Charsets.UTF_8)
        assertTrue(pressReq.contains("\"button\":\"right\""))
        assertTrue(pressReq.contains("\"frame\":\"f1\""))

        val picOk = PhoneExtrasProtocol.decodeViewReply(
            """{"v":1,"request":5,"op":"picture","session":"s1","frame":"f1","width":1280,"height":800,"seconds":1,"jpeg":"AAAA"}""".toByteArray(),
        ) as? ViewReply.Picture
        assertNotNull(picOk)
        assertEquals(1280, picOk.width)
        assertEquals(800, picOk.height)

        // Reject dimensions > 1280x800
        assertNull(
            PhoneExtrasProtocol.decodeViewReply(
                """{"v":1,"request":5,"op":"picture","session":"s1","frame":"f1","width":1281,"height":800,"seconds":1,"jpeg":"AAAA"}""".toByteArray(),
            ),
        )
        assertNull(
            PhoneExtrasProtocol.decodeViewReply(
                """{"v":1,"request":5,"op":"picture","session":"s1","frame":"f1","width":1280,"height":801,"seconds":1,"jpeg":"AAAA"}""".toByteArray(),
            ),
        )
    }

    @Test
    fun requestCorrelatorIsolatesTwoDesksAndCertificateChanges() {
        val corr = RequestCorrelator()
        val req1 = corr.begin("desk-A", "cert-A-1")
        // Same request number from another paired desk must be rejected
        assertFalse(corr.matches("desk-B", "cert-B-1", req1))
        // Delayed reply after re-pairing desk-A with a new certificate must be rejected
        assertFalse(corr.matches("desk-A", "cert-A-2", req1))
        // Matching device + cert + request succeeds exactly once
        assertTrue(corr.consumeIfMatches("desk-A", "cert-A-1", req1))
        assertFalse(corr.consumeIfMatches("desk-A", "cert-A-1", req1))
    }

    @Test
    fun screenCoordMapperHandlesLetterboxZoomPanAndOutOfBounds() {
        // Viewport 400x800 (portrait), image 1280x800 (16:10 -> fitScale = 400/1280 = 0.3125, base 400x250 centered at y=275..525)
        // Tap in top letterbox (y=100) must be ignored
        assertNull(
            ScreenCoordMapper.mapViewportTapToImageFraction(
                tapX = 200f, tapY = 100f,
                viewWidth = 400f, viewHeight = 800f,
                imageWidth = 1280, imageHeight = 800,
                zoom = 1f, panX = 0f, panY = 0f,
            ),
        )
        // Center tap maps to (0.5, 0.5)
        val center = ScreenCoordMapper.mapViewportTapToImageFraction(
            tapX = 200f, tapY = 400f,
            viewWidth = 400f, viewHeight = 800f,
            imageWidth = 1280, imageHeight = 800,
            zoom = 1f, panX = 0f, panY = 0f,
        )
        assertNotNull(center)
        assertEquals(0.5, center.first, 1e-4)
        assertEquals(0.5, center.second, 1e-4)

        // At 2x zoom with panX = +100 (image shifted right by 100px -> viewport center shows left quarter of image, x=0.375)
        val zoomed = ScreenCoordMapper.mapViewportTapToImageFraction(
            tapX = 200f, tapY = 400f,
            viewWidth = 400f, viewHeight = 800f,
            imageWidth = 1280, imageHeight = 800,
            zoom = 2f, panX = 100f, panY = 0f,
        )
        assertNotNull(zoomed)
        assertEquals(0.375, zoomed.first, 1e-4)
        assertEquals(0.5, zoomed.second, 1e-4)

        // Overview rect at 2x zoom covers half the image width
        val ov = ScreenCoordMapper.overviewViewportRect(
            viewWidth = 400f, viewHeight = 250f,
            imageWidth = 1280, imageHeight = 800,
            zoom = 2f, panX = 0f, panY = 0f,
        )
        assertEquals(0.25f, ov.left, 1e-3f)
        assertEquals(0.5f, ov.width, 1e-3f)
    }
}
