/*
 * SPDX-FileCopyrightText: 2023 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: repackaged into com.tanziro.tigershell.link.kde.backends.lan.
 */
package com.tanziro.tigershell.link.kde.backends.lan

import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.util.Log
import java.util.LinkedList

@Suppress("DEPRECATION")
class NsdResolveQueue(private val nsdManager: NsdManager) {
    companion object {
        private const val TAG: String = "TigerLink/NsdResolve"
    }

    private val lock = Any()

    private data class PendingResolve(
        val serviceInfo: NsdServiceInfo,
        val listener: NsdManager.ResolveListener,
    )

    private val resolveRequests = LinkedList<PendingResolve>()

    fun resolveOrEnqueue(serviceInfo: NsdServiceInfo, listener: NsdManager.ResolveListener) {
        synchronized(lock) {
            if (resolveRequests.any { r -> serviceInfo.serviceName == r.serviceInfo.serviceName }) {
                Log.i(TAG, "Not enqueuing duplicate resolve request for ${serviceInfo.serviceName}")
                return
            }
            resolveRequests.addLast(PendingResolve(serviceInfo, ListenerWrapper(listener)))
            if (resolveRequests.size == 1) {
                resolveNextRequest()
            }
        }
    }

    private inner class ListenerWrapper(
        private val listener: NsdManager.ResolveListener,
    ) : NsdManager.ResolveListener {
        override fun onResolveFailed(serviceInfo: NsdServiceInfo, errorCode: Int) {
            try {
                listener.onResolveFailed(serviceInfo, errorCode)
            } catch (e: RuntimeException) {
                Log.w(TAG, "Resolve failure callback threw", e)
            } finally {
                postResolve()
            }
        }

        override fun onServiceResolved(serviceInfo: NsdServiceInfo) {
            try {
                listener.onServiceResolved(serviceInfo)
            } catch (e: RuntimeException) {
                Log.w(TAG, "Resolve success callback threw", e)
            } finally {
                postResolve()
            }
        }

        private fun postResolve() {
            synchronized(lock) {
                if (resolveRequests.isNotEmpty()) {
                    resolveRequests.pop()
                }
                resolveNextRequest()
            }
        }
    }

    private fun resolveNextRequest() {
        if (resolveRequests.isNotEmpty()) {
            val request = resolveRequests.first()
            nsdManager.resolveService(request.serviceInfo, request.listener)
        }
    }
}
