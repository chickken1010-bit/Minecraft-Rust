package com.tungsten.fcl.activity

import java.io.File
import java.io.IOException
import java.nio.charset.StandardCharsets
import java.nio.file.AtomicMoveNotSupportedException
import java.nio.file.Files
import java.nio.file.LinkOption
import java.nio.file.StandardCopyOption
import java.nio.file.StandardOpenOption

/**
 * User-confirmed fallback for a profile whose crash cannot be attributed to one mod.
 *
 * Only direct .jar children of the active profile's mods directory are moved.
 * Every move is reversible through FCL's existing ".disabled" mod convention.
 * No mod is deleted, overwritten, or moved outside the active profile.
 */
internal object SafeModeModDisabler {
    data class Result(
        val disabledMods: List<String>,
        val reportFile: File?
    )

    @Throws(IOException::class)
    fun disableAllMods(gameDirectory: String): Result {
        if (gameDirectory.isBlank()) {
            throw IOException("The active game directory is unavailable.")
        }

        val gameRoot = File(gameDirectory).canonicalFile
        if (!gameRoot.isDirectory) {
            throw IOException("The active game directory does not exist.")
        }

        val modsPath = File(gameRoot, "mods").toPath()
        if (Files.isSymbolicLink(modsPath)) {
            throw IOException("The active profile mods directory cannot be a symbolic link.")
        }
        val modsDirectory = File(gameRoot, "mods").canonicalFile
        if (modsDirectory.parentFile != gameRoot || !modsDirectory.isDirectory) {
            throw IOException("The active profile has no safe mods directory.")
        }

        val jarFiles = modsDirectory.listFiles()
            ?.filter { file ->
                file.isFile &&
                    file.name.endsWith(".jar", ignoreCase = true) &&
                    !Files.isSymbolicLink(file.toPath())
            }
            ?.sortedBy { it.name }
            ?: emptyList()

        if (jarFiles.isEmpty()) {
            return Result(emptyList(), null)
        }

        val moved = mutableListOf<Pair<File, File>>()
        try {
            for (source in jarFiles) {
                val disabled = File(modsDirectory, source.name + ".disabled")
                if (Files.exists(disabled.toPath(), LinkOption.NOFOLLOW_LINKS)) {
                    throw IOException("A disabled copy already exists for ${source.name}; refusing to overwrite it.")
                }
                moveWithoutOverwrite(source, disabled)
                moved.add(source to disabled)
            }

            if (moved.isEmpty()) {
                return Result(emptyList(), null)
            }

            val report = File(gameRoot, "minecraft-rust-safe-launch.txt")
            val reportPath = report.toPath()
            if (Files.exists(reportPath, LinkOption.NOFOLLOW_LINKS) &&
                !Files.isRegularFile(reportPath, LinkOption.NOFOLLOW_LINKS)
            ) {
                throw IOException("The Safe Mode report path is not a regular file.")
            }
            Files.newBufferedWriter(
                reportPath,
                StandardCharsets.UTF_8,
                StandardOpenOption.CREATE,
                StandardOpenOption.APPEND
            ).use { writer ->
                writer.appendLine("Minecraft Rust Safe Mode")
                writer.appendLine("Timestamp: ${System.currentTimeMillis()}")
                writer.appendLine("Profile: ${gameRoot.absolutePath}")
                writer.appendLine("Reason: user-confirmed fallback after a game crash")
                writer.appendLine("Temporarily disabled mods:")
                moved.forEach { (_, disabled) -> writer.appendLine("- ${disabled.name.removeSuffix(".disabled")}") }
                writer.appendLine()
            }

            return Result(moved.map { (original, _) -> original.name }, report)
        } catch (failure: Exception) {
            moved.asReversed().forEach { (original, disabled) ->
                try {
                    moveWithoutOverwrite(disabled, original)
                } catch (rollbackFailure: Exception) {
                    failure.addSuppressed(rollbackFailure)
                }
            }
            if (failure is IOException) {
                throw failure
            }
            throw IOException("Safe Mode could not finish; attempted to restore moved mods.", failure)
        }
    }

    @Throws(IOException::class)
    private fun moveWithoutOverwrite(source: File, target: File) {
        if (Files.exists(target.toPath(), LinkOption.NOFOLLOW_LINKS)) {
            throw IOException("Refusing to overwrite existing file: ${target.name}")
        }
        try {
            Files.move(source.toPath(), target.toPath(), StandardCopyOption.ATOMIC_MOVE)
        } catch (_: AtomicMoveNotSupportedException) {
            if (Files.exists(target.toPath(), LinkOption.NOFOLLOW_LINKS)) {
                throw IOException("Refusing to overwrite existing file: ${target.name}")
            }
            Files.move(source.toPath(), target.toPath())
        }
    }
}
