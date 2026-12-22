package com.tungsten.fcl.activity

import java.io.File
import java.io.IOException
import java.nio.file.Files
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

class SafeModeModDisablerTest {
    private lateinit var gameRoot: File
    private lateinit var mods: File

    @Before
    fun setUp() {
        gameRoot = Files.createTempDirectory("minecraft-rust-safe-mode").toFile()
        mods = File(gameRoot, "mods").apply { mkdirs() }
    }

    @After
    fun tearDown() {
        gameRoot.deleteRecursively()
    }

    @Test
    fun disablesOnlyDirectJarFilesAndWritesRestoreReport() {
        File(mods, "example.jar").writeText("mod")
        File(mods, "readme.txt").writeText("keep")
        val nested = File(mods, "nested").apply { mkdirs() }
        File(nested, "nested.jar").writeText("keep nested")

        val result = SafeModeModDisabler.disableAllMods(gameRoot.absolutePath)

        assertEquals(listOf("example.jar"), result.disabledMods)
        assertFalse(File(mods, "example.jar").exists())
        assertTrue(File(mods, "example.jar.disabled").exists())
        assertTrue(File(mods, "readme.txt").exists())
        assertTrue(File(nested, "nested.jar").exists())
        assertTrue(result.reportFile?.isFile == true)
    }

    @Test
    fun doesNotOverwriteExistingDisabledFile() {
        val original = File(mods, "example.jar").apply { writeText("original") }
        val disabled = File(mods, "example.jar.disabled").apply { writeText("existing") }

        val failure = runCatching {
            SafeModeModDisabler.disableAllMods(gameRoot.absolutePath)
        }.exceptionOrNull()

        assertTrue(failure is IOException)
        assertTrue(original.isFile)
        assertEquals("original", original.readText())
        assertEquals("existing", disabled.readText())
    }

    @Test
    fun rollsBackMovesWhenRestoreReportCannotBeWritten() {
        val original = File(mods, "example.jar").apply { writeText("original") }
        File(gameRoot, "minecraft-rust-safe-launch.txt").mkdir()

        runCatching {
            SafeModeModDisabler.disableAllMods(gameRoot.absolutePath)
        }.onSuccess {
            throw AssertionError("Expected report creation to fail")
        }

        assertTrue(original.isFile)
        assertEquals("original", original.readText())
        assertFalse(File(mods, "example.jar.disabled").exists())
    }

    @Test
    fun refusesSymlinkModsDirectory() {
        val outside = Files.createTempDirectory("minecraft-rust-outside").toFile()
        val outsideMods = File(outside, "mods").apply { mkdirs() }
        val externalJar = File(outsideMods, "external.jar").apply { writeText("keep") }
        val localMods = File(gameRoot, "mods")
        localMods.delete()
        Files.createSymbolicLink(localMods.toPath(), outsideMods.toPath())

        val failure = runCatching {
            SafeModeModDisabler.disableAllMods(gameRoot.absolutePath)
        }.exceptionOrNull()

        assertTrue(failure is IOException)
        assertTrue(externalJar.isFile)
        Files.delete(localMods.toPath())
        outside.deleteRecursively()
    }

    @Test
    fun refusesSymlinkReportAndRollsBack() {
        val external = Files.createTempFile("minecraft-rust-outside-report", ".txt").toFile()
            .apply { writeText("keep") }
        val report = File(gameRoot, "minecraft-rust-safe-launch.txt")
        Files.createSymbolicLink(report.toPath(), external.toPath())
        val original = File(mods, "example.jar").apply { writeText("original") }

        val failure = runCatching {
            SafeModeModDisabler.disableAllMods(gameRoot.absolutePath)
        }.exceptionOrNull()

        assertTrue(failure is IOException)
        assertTrue(original.isFile)
        assertEquals("original", original.readText())
        assertEquals("keep", external.readText())
        Files.delete(report.toPath())
        external.delete()
    }

    @Test
    fun emptyModsDirectoryIsAValidNoOp() {
        val result = SafeModeModDisabler.disableAllMods(gameRoot.absolutePath)

        assertTrue(result.disabledMods.isEmpty())
        assertEquals(null, result.reportFile)
    }
}
