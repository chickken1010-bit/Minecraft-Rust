# Safe Launch and Safe Mode

> The user-confirmed Safe Mode fallback is wired into the Android APK; all four targeted JVM filesystem regression tests passed. APK package, label, icon and signature checks passed. Emulator and real-device verification are still pending. The automatic Rust-driven per-mod recovery remains unfinished.

## User-confirmed Safe Mode fallback

When a Minecraft game session crashes and the active profile game directory is known,
the crash page offers a Safe Mode action. It is deliberately user-confirmed: the
launcher does not guess which mod caused a crash when attribution is uncertain.

After confirmation, the fallback:
1. Resolves the active profile's game directory and its direct `mods/` child.
2. Selects only regular, non-symlink `.jar` files directly inside that directory.
3. Renames each file to `original-name.jar.disabled`, using an atomic move when the
   filesystem supports it. It refuses to overwrite an existing disabled copy.
4. Writes `minecraft-rust-safe-launch.txt` in the active profile directory with the
   timestamp and list of temporarily disabled mods.
5. Rolls back completed moves if a later move or report write fails.
6. Returns to the launcher. The user can press Play to retry with the profile's mods
   disabled, then re-enable individual mods from the existing Mod Manager.

No mod files are deleted. Other profiles and files outside the active profile's
`mods/` directory are not touched.

## Regression tests

The Android CI runs JVM tests for:
- disabling only direct mod JARs while leaving unrelated and nested files untouched;
- refusing to overwrite an existing `.disabled` file;
- rolling back moved mods if the recovery report cannot be written; and
- treating an empty mods directory as a no-op.

## Remaining automatic recovery work

The Rust Safe Launch policy is a separate decision core. It is not yet wired into
FCL's crash lifecycle. Remaining work is to attribute a crash to a specific mod only
with strong evidence, quarantine only that mod automatically, persist retry counts,
and retry a bounded number of times. Low-confidence or core/JVM/renderer failures
must keep the user in control and must never cause arbitrary mods to be disabled.
