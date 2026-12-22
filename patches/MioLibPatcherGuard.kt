package com.tungsten.fclcore.launch

import java.io.File
import java.util.jar.JarFile

/**
 * Optional MioLibPatcher must never be allowed to abort the JVM before Minecraft starts.
 * Verify the exact premain class before adding -javaagent to the command line.
 */
internal object MioLibPatcherGuard {
    private const val ENTRYPOINT = "com/mio/libpatcher/MainAgent.class"

    @JvmStatic
    fun hasEntrypoint(jarPath: String?): Boolean {
        if (jarPath.isNullOrBlank()) return false
        val jar = File(jarPath)
        if (!jar.isFile || jar.length() <= 0L) return false

        return try {
            JarFile(jar).use { it.getJarEntry(ENTRYPOINT) != null }
        } catch (_: Exception) {
            false
        }
    }
}
