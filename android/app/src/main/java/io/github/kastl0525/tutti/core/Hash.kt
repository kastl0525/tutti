package io.github.kastl0525.tutti.core

import java.security.MessageDigest

fun sha256Hex(data: ByteArray): String =
    MessageDigest.getInstance("SHA-256").digest(data).joinToString("") { "%02x".format(it) }
