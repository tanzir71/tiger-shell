/*
 * SPDX-FileCopyrightText: 2015 Albert Vaca Cintora <albertvaka@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
 * Adapted for Tiger Shell: uses private app SharedPreferences instead of androidx.preference.
 */
package com.tanziro.tigershell.link.kde.helpers.security

import android.content.Context
import android.content.SharedPreferences
import android.security.keystore.KeyProperties
import android.util.Base64
import android.util.Log
import androidx.core.content.edit
import java.security.KeyFactory
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.PrivateKey
import java.security.PublicKey
import java.security.spec.ECGenParameterSpec
import java.security.spec.PKCS8EncodedKeySpec
import java.security.spec.X509EncodedKeySpec

object RsaHelper {
    private const val PREFS_NAME = "tiger_link_identity"

    private fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    fun initialiseRsaKeys(context: Context) {
        val settings = prefs(context)

        if (!settings.contains("publicKey") || !settings.contains("privateKey")) {
            val keyPair: KeyPair
            val keyAlgorithm: String
            try {
                keyAlgorithm = KeyProperties.KEY_ALGORITHM_EC
                val generator = KeyPairGenerator.getInstance(keyAlgorithm)
                val spec = ECGenParameterSpec("secp384r1")
                generator.initialize(spec)
                keyPair = generator.generateKeyPair()
            } catch (e: Exception) {
                Log.e("TigerLink/RsaHelper", "Exception generating key pair", e)
                return
            }

            val publicKey = keyPair.public.encoded
            val privateKey = keyPair.private.encoded

            settings.edit {
                putString("publicKey", Base64.encodeToString(publicKey, 0))
                putString("privateKey", Base64.encodeToString(privateKey, 0))
                putString("keyAlgorithm", keyAlgorithm)
            }
        }
    }

    private fun algorithmFromSettings(pref: SharedPreferences): String =
        pref.getString("keyAlgorithm", KeyProperties.KEY_ALGORITHM_RSA)!!

    fun getPublicKey(context: Context): PublicKey {
        val settings = prefs(context)
        val publicKeyBytes = Base64.decode(settings.getString("publicKey", ""), 0)
        return KeyFactory.getInstance(algorithmFromSettings(settings))
            .generatePublic(X509EncodedKeySpec(publicKeyBytes))
    }

    fun getPrivateKey(context: Context): PrivateKey {
        val settings = prefs(context)
        val privateKeyBytes = Base64.decode(settings.getString("privateKey", ""), 0)
        return KeyFactory.getInstance(algorithmFromSettings(settings))
            .generatePrivate(PKCS8EncodedKeySpec(privateKeyBytes))
    }
}
