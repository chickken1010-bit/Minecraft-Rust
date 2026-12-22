package com.tungsten.fclcore.launch

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.nio.file.Files
import java.util.jar.JarEntry
import java.util.jar.JarOutputStream

class MioLibPatcherGuardTest {
    @Test
    fun rejectsMissingJar() {
        assertFalse(MioLibPatcherGuard.hasEntrypoint(null))
        assertFalse(MioLibPatcherGuard.hasEntrypoint(""))
        assertFalse(MioLibPatcherGuard.hasEntrypoint("/no/such/MioLibPatcher.jar"))
    }

    @Test
    fun rejectsEmptyAndCorruptFiles() {
        val empty = Files.createTempFile("miolib-empty", ".jar").toFile()
        val corrupt = Files.createTempFile("miolib-corrupt", ".jar").toFile()
        try {
            corrupt.writeText("not a jar")
            assertFalse(MioLibPatcherGuard.hasEntrypoint(empty.absolutePath))
            assertFalse(MioLibPatcherGuard.hasEntrypoint(corrupt.absolutePath))
        } finally {
            empty.delete()
            corrupt.delete()
        }
    }

    @Test
    fun rejectsJarWithoutPremainClass() {
        val jar = createJar("some/Other.class")
        try {
            assertFalse(MioLibPatcherGuard.hasEntrypoint(jar.absolutePath))
        } finally {
            jar.delete()
        }
    }

    @Test
    fun acceptsJarWithExpectedPremainClass() {
        val jar = createJar("com/mio/libpatcher/MainAgent.class")
        try {
            assertTrue(MioLibPatcherGuard.hasEntrypoint(jar.absolutePath))
        } finally {
            jar.delete()
        }
    }

    private fun createJar(entryName: String): File {
        val file = Files.createTempFile("miolib-guard", ".jar").toFile()
        JarOutputStream(file.outputStream()).use { output ->
            output.putNextEntry(JarEntry(entryName))
            output.write(byteArrayOf(0x01, 0x02, 0x03))
            output.closeEntry()
        }
        return file
    }
}
