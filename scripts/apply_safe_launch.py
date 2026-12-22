#!/usr/bin/env python3
"""Apply the user-confirmed, reversible Safe Mode fallback to the pinned FCL base."""
from pathlib import Path
import sys

repo_root = Path(__file__).resolve().parent.parent
upstream = Path(sys.argv[1]).resolve()


def replace_once(relative_path: str, old: str, new: str, label: str) -> None:
    path = upstream / relative_path
    if not path.is_file():
        raise SystemExit(f"Safe Launch patch target is missing: {relative_path}")
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label} in {relative_path}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


# Pass the active profile's game directory from the running game menu to the crash page.
replace_once(
    "FCL/src/main/java/com/tungsten/fcl/control/GameMenu.java",
    "JVMCrashActivity.startCrashActivity(true, activity, exitCode, fclBridge.getLogPath());",
    "JVMCrashActivity.startCrashActivity(true, activity, exitCode, fclBridge.getLogPath(), fclBridge.getGameDir());",
    "active game directory handoff",
)

crash_file = "FCL/src/main/java/com/tungsten/fcl/activity/JVMCrashActivity.kt"
replace_once(
    crash_file,
    "import android.content.Intent\n",
    "import android.content.Intent\nimport android.app.AlertDialog\nimport android.widget.Toast\n",
    "crash activity imports",
)
replace_once(
    crash_file,
    "    private var exitCode = 0\n",
    "    private var exitCode = 0\n    private var gameDir: String? = null\n",
    "active game directory field",
)
replace_once(
    crash_file,
    '        logPath = intent.extras!!.getString("logPath").toString()\n',
    '        logPath = intent.extras!!.getString("logPath").toString()\n'
    '        gameDir = intent.extras!!.getString("gameDir")\n'
    '        binding.safeMode.visibility = if (game && !gameDir.isNullOrBlank()) View.VISIBLE else View.GONE\n'
    '        binding.safeMode.setOnClickListener(this)\n',
    "Safe Mode visibility",
)

restart_block = """        if (v === binding.restart) {
            val intent = Intent(this, SplashActivity::class.java)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK or Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED)
            if (intent.component != null) {
                intent.setAction(Intent.ACTION_MAIN)
                intent.addCategory(Intent.CATEGORY_LAUNCHER)
            }
            finish()
            startActivity(intent)
            Process.killProcess(Process.myPid())
            exitProcess(10)
        }
"""
replace_once(
    crash_file,
    restart_block,
    """        if (v === binding.safeMode) {
            confirmSafeMode()
            return
        }
        if (v === binding.restart) {
            restartLauncher()
        }
""",
    "Safe Mode click handling",
)

anchor = "    override fun onClick(v: View?) {\n"
functions = """    private fun confirmSafeMode() {
        val activeGameDir = gameDir
        if (activeGameDir.isNullOrBlank()) return

        AlertDialog.Builder(this)
            .setTitle(R.string.safe_launch_title)
            .setMessage(R.string.safe_launch_confirm)
            .setNegativeButton(android.R.string.cancel, null)
            .setPositiveButton(R.string.safe_launch_disable) { _, _ ->
                try {
                    val result = SafeModeModDisabler.disableAllMods(activeGameDir)
                    if (result.disabledMods.isEmpty()) {
                        Toast.makeText(this, R.string.safe_launch_no_mods, Toast.LENGTH_LONG).show()
                    } else {
                        Toast.makeText(
                            this,
                            getString(R.string.safe_launch_success, result.disabledMods.size),
                            Toast.LENGTH_LONG
                        ).show()
                    }
                    restartLauncher()
                } catch (e: Exception) {
                    Logging.LOG.log(Level.WARNING, "Safe Mode failed", e)
                    showErrorDialog(this, R.string.safe_launch_failed, e.message)
                }
            }
            .show()
    }

    private fun restartLauncher() {
        val launcherIntent = Intent(this, SplashActivity::class.java)
        launcherIntent.addFlags(
            Intent.FLAG_ACTIVITY_NEW_TASK or
                Intent.FLAG_ACTIVITY_CLEAR_TASK or
                Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED
        )
        if (launcherIntent.component != null) {
            launcherIntent.setAction(Intent.ACTION_MAIN)
            launcherIntent.addCategory(Intent.CATEGORY_LAUNCHER)
        }
        finish()
        startActivity(launcherIntent)
        Process.killProcess(Process.myPid())
        exitProcess(10)
    }

"""
replace_once(crash_file, anchor, functions + anchor, "Safe Mode confirmation and launcher restart helpers")

old_companion = """        @JvmStatic
        fun startCrashActivity(game: Boolean, context: Context, exitCode: Int, logPath: String?) {
            val intent = Intent(context, JVMCrashActivity::class.java)
            val bundle = Bundle()
            bundle.putBoolean("isGame", game)
            bundle.putInt("exitCode", exitCode)
            bundle.putString("logPath", logPath)
            intent.putExtras(bundle)
            intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TASK)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(intent)
        }
"""
new_companion = """        @JvmStatic
        fun startCrashActivity(game: Boolean, context: Context, exitCode: Int, logPath: String?) {
            startCrashActivity(game, context, exitCode, logPath, null)
        }

        @JvmStatic
        fun startCrashActivity(
            game: Boolean,
            context: Context,
            exitCode: Int,
            logPath: String?,
            gameDir: String?
        ) {
            val intent = Intent(context, JVMCrashActivity::class.java)
            val bundle = Bundle()
            bundle.putBoolean("isGame", game)
            bundle.putInt("exitCode", exitCode)
            bundle.putString("logPath", logPath)
            bundle.putString("gameDir", gameDir)
            intent.putExtras(bundle)
            intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TASK)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(intent)
        }
"""
replace_once(crash_file, old_companion, new_companion, "crash activity overload with game directory")

layout_file = "FCL/src/main/res/layout/activity_jvm_crash.xml"
replace_once(
    layout_file,
    '    <com.tungsten.fcllibrary.component.view.FCLButton\n        android:id="@+id/restart"',
    '    <com.tungsten.fcllibrary.component.view.FCLButton\n'
    '        android:id="@+id/safe_mode"\n'
    '        style="@style/FCLCrashButton"\n'
    '        android:text="@string/safe_launch_button"\n'
    '        app:layout_constraintBottom_toTopOf="@+id/restart"\n'
    '        app:layout_constraintEnd_toEndOf="parent"\n'
    '        app:layout_constraintStart_toEndOf="@+id/split" />\n\n'
    '    <com.tungsten.fcllibrary.component.view.FCLButton\n        android:id="@+id/restart"',
    "Safe Mode crash page button",
)

localized_strings = {
    "values": {
        "safe_launch_button": "Safe Mode (disable mods)",
        "safe_launch_title": "Start in Safe Mode?",
        "safe_launch_confirm": "This temporarily disables enabled .jar files in the active profile mods folder. Original files are preserved as .jar.disabled and can be re-enabled in Mod Manager. You will return to the launcher; press Play to retry.",
        "safe_launch_disable": "Disable mods and return",
        "safe_launch_success": "Safe Mode: disabled %1$d mods. Re-enable them in Mod Manager after testing.",
        "safe_launch_no_mods": "No enabled mod JARs were found. Returning to the launcher.",
        "safe_launch_failed": "Safe Mode could not finish. The launcher attempted to restore any files it had moved; check the crash log.",
    },
    "values-vi": {
        "safe_launch_button": "Chế độ an toàn (tắt mod)",
        "safe_launch_title": "Khởi động chế độ an toàn?",
        "safe_launch_confirm": "Thao tác này tạm thời tắt các tệp .jar đang bật trong thư mục mods của hồ sơ hiện tại. Tệp gốc được giữ nguyên với đuôi .jar.disabled và có thể bật lại trong Trình quản lý mod. Ứng dụng sẽ quay về launcher; nhấn Chơi để thử lại.",
        "safe_launch_disable": "Tắt mod và quay lại",
        "safe_launch_success": "Chế độ an toàn: đã tắt %1$d mod. Có thể bật lại trong Trình quản lý mod sau khi kiểm tra.",
        "safe_launch_no_mods": "Không tìm thấy tệp mod JAR nào đang bật. Đang quay về launcher.",
        "safe_launch_failed": "Không thể hoàn tất chế độ an toàn. Launcher đã thử khôi phục các tệp đã di chuyển; hãy kiểm tra nhật ký lỗi.",
    },
}
for folder, entries in localized_strings.items():
    strings_path = upstream / "FCL" / "src" / "main" / "res" / folder / "strings.xml"
    if not strings_path.is_file():
        raise SystemExit(f"Missing Safe Mode string resources: {strings_path}")
    text = strings_path.read_text(encoding="utf-8")
    if any(f'name="{key}"' in text for key in entries):
        raise SystemExit(f"Safe Mode strings already exist in {folder}; refusing duplicate resources")
    insertion = "".join(f'    <string name="{key}">{value}</string>\n' for key, value in entries.items())
    if text.count("</resources>") != 1:
        raise SystemExit(f"Unexpected resources root in {strings_path}")
    strings_path.write_text(text.replace("</resources>", insertion + "</resources>", 1), encoding="utf-8")

# Copy the tested, profile-scoped filesystem helper and its JVM unit tests into FCL.
helper_source = repo_root / "patches" / "SafeModeModDisabler.kt"
test_source = repo_root / "patches" / "SafeModeModDisablerTest.kt"
if not helper_source.is_file() or not test_source.is_file():
    raise SystemExit("Safe Mode helper or tests are missing from the Minecraft Rust repository")
helper_target = upstream / "FCL/src/main/java/com/tungsten/fcl/activity/SafeModeModDisabler.kt"
test_target = upstream / "FCL/src/test/java/com/tungsten/fcl/activity/SafeModeModDisablerTest.kt"
helper_target.parent.mkdir(parents=True, exist_ok=True)
test_target.parent.mkdir(parents=True, exist_ok=True)
helper_target.write_text(helper_source.read_text(encoding="utf-8"), encoding="utf-8")
test_target.write_text(test_source.read_text(encoding="utf-8"), encoding="utf-8")

# Validate the optional MioLibPatcher premain class before injecting -javaagent.
# A missing/corrupt optional patcher must never prevent vanilla/Fabric from starting.
default_launcher = upstream / "FCL/src/main/java/com/tungsten/fclcore/launch/DefaultLauncher.java"
default_text = default_launcher.read_text(encoding="utf-8")
old_agent_block = """        if (MioLibPatcherManager.isEnabled()) {
            res.add("-javaagent:" + FCLPath.LIB_PATCHER_PATH);
            MioLibPatcherManager.getJvmOptions().forEach(res::add);
        }
"""
new_agent_block = """        // Minecraft Rust 1.21.1 compatibility build: do not inject the optional
        // MioLibPatcher javaagent. The installed plugin may be stale or incomplete,
        // and a failing premain aborts the JVM before Minecraft can start.
        // Keep the plugin files/settings intact; only skip its JVM injection.
        if (MioLibPatcherManager.isEnabled()) {
            LOG.warning("Minecraft Rust: optional MioLibPatcher javaagent is disabled "
                    + "for launch stability; continuing without it.");
        }
"""
if default_text.count(old_agent_block) != 1:
    raise SystemExit("Expected exactly one MioLibPatcher injection block; refusing unsafe patch")
default_text = default_text.replace(old_agent_block, new_agent_block, 1)
default_launcher.write_text(default_text, encoding="utf-8")

# Do not launch through MioLaunchWrapper unless the extracted JAR really contains
# its entrypoint. A stale/corrupt optional wrapper otherwise aborts Java before MC.
replace_once(
    "FCL/src/main/java/com/tungsten/fclcore/launch/DefaultLauncher.java",
    "        classpath.add(FCLPath.MIO_LAUNCH_WRAPPER);\\n        File jar = repository.getVersionJar(version);",
    """        // Validate the optional wrapper's actual entrypoint before using it.
        File mioWrapperJar = new File(FCLPath.MIO_LAUNCH_WRAPPER);
        boolean useMioWrapper = false;
        if (mioWrapperJar.isFile()) {
            try (java.util.jar.JarFile wrapper = new java.util.jar.JarFile(mioWrapperJar)) {
                useMioWrapper = wrapper.getEntry("mio/Wrapper.class") != null;
            } catch (Exception e) {
                LOG.log(Level.WARNING, "Minecraft Rust: invalid MioLaunchWrapper.jar; launching without optional wrapper", e);
            }
        }
        if (useMioWrapper) {
            classpath.add(mioWrapperJar.getAbsolutePath());
        } else {
            LOG.warning("Minecraft Rust: mio.Wrapper is unavailable; skipping optional launch wrapper.");
        }
        File jar = repository.getVersionJar(version);""",
    "MioLaunchWrapper classpath validation",
)
replace_once(
    "FCL/src/main/java/com/tungsten/fclcore/launch/DefaultLauncher.java",
    '        res.add("mio.Wrapper");\\n        res.add(version.getMainClass());',
    '        if (useMioWrapper) {\\n            res.add("mio.Wrapper");\\n        }\\n        res.add(version.getMainClass());',
    "conditional MioLaunchWrapper main class",
)

guard_source = repo_root / "patches" / "MioLibPatcherGuard.kt"
guard_test_source = repo_root / "patches" / "MioLibPatcherGuardTest.kt"
if not guard_source.is_file() or not guard_test_source.is_file():
    raise SystemExit("MioLibPatcher guard or tests are missing")
guard_target = upstream / "FCL/src/main/java/com/tungsten/fclcore/launch/MioLibPatcherGuard.kt"
guard_test_target = upstream / "FCL/src/test/java/com/tungsten/fclcore/launch/MioLibPatcherGuardTest.kt"
guard_target.parent.mkdir(parents=True, exist_ok=True)
guard_test_target.parent.mkdir(parents=True, exist_ok=True)
guard_target.write_text(guard_source.read_text(encoding="utf-8"), encoding="utf-8")
guard_test_target.write_text(guard_test_source.read_text(encoding="utf-8"), encoding="utf-8")

print("Applied reversible Safe Mode fallback and guarded optional MioLibPatcher injection.")
