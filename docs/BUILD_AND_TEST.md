# Build and test checklist

## Automated CI

- [x] Pin the FCL compatibility source revision: `8756404718b34241f496241bc701540615974995`.
- [x] Add a CI preparation script for the Minecraft Rust app ID, localized label, pixel-block icon and safe debug signing.
- [x] Add a GitHub Actions Android debug APK workflow.
- [x] Run Rust core tests in GitHub Actions (10 tests passing on commit `5b0ffc6df0135c88f549853acc2ac758b8f4687a`).
- [x] Build and archive a first Android debug APK (all four ABIs; artifact ZIP integrity checked locally).\n- [x] Configure an ARM64-only APK and retain the Minecraft 1.21.1 runtime stack (Java 21, LWJGL 3.3.3, JNA 5.14.0) to reduce package and extracted-runtime footprint.\n- [x] Verify the APK package ID, launcher label, icon and v2/v3 signature on the first build.\n- [x] Build Minecraft Rust version 0.1.0 with expanded About/first-run branding checks.\n- [x] Verify package ID, visible app label, custom icon and APK v2/v3 signatures with Android build tools.\n- [x] Add `cargo fmt --all -- --check` to Rust CI; formatting and 10 unit tests pass.\n- [x] Run the isolated Safe Mode JVM filesystem regression suite (4 tests pass).\n- [ ] Run MioLibPatcher archive validation tests and verify the optional agent is skipped when its premain class is missing.
- [ ] Verify the 1.21.1 Lite download toggle skips only background music and that switching it off downloads missing tracks on the next dependency check.\n- [ ] The full upstream FCL JVM suite still has 2 unrelated `ControlConverterTest` golden-test failures (72 tests, 2 failures); those tests are not part of the Safe Mode patch.

## Mobile download-size optimization

The official Minecraft 1.21.1 asset index contains 3,900 objects totaling about 764.6 MiB. Background music accounts for about 519.8 MiB. Lite mode skips only `minecraft/sounds/music/**`; gameplay sound effects, music-disc audio, textures and language files remain. The setting defaults on and can be turned off in Launcher Settings > Download; the next dependency check fetches any missing music. This is a download optimization, not a deletion of assets already present.

The Android package is built for ARM64 and prebundles the 1.21.1 stack (Java 21, LWJGL 3.3.3 and JNA 5.14.0) rather than unused Java/LWJGL runtime bundles.

## Required device verification

- [ ] Install and launch on Android 8+; verify the target phone architecture.\n- [ ] Emulator smoke test: the Linux runner could not boot an x86_64 emulator without hardware acceleration; the smoke workflow now uses the current macOS 26 ARM64 runner for a native-emulator retry.
- [ ] Verify Microsoft login and offline profile.
- [ ] Install Minecraft 1.21.1 vanilla, then Fabric.
- [ ] Verify touch-control editing, saved layouts, reset and virtual mouse.
- [ ] Verify mod and resource-pack enable/disable.
- [ ] Integrate crash attribution with profile-scoped reversible mod quarantine.
- [ ] Inject a known failing optional mod; verify quarantine, retained original file, bounded retry and restore.
- [ ] Simulate JVM/renderer failure; verify no random mod quarantine and Safe Mode is offered.
- [ ] Test multiplayer on servers permitting the selected account mode.

## Build commands

The Android CI pipeline uses the pinned upstream checkout and runs:

```bash
./gradlew --no-daemon -Darch=arm64 --stacktrace :FCL:assembleDebug
```

The Rust workspace test command is:

```bash
cargo test --workspace
```

The local assistant build container lacks Gradle, Rust/Cargo, Android SDK/NDK and ADB.
GitHub Actions is the available remote build environment. A successful APK CI build
still does not replace real-device installation, login, gameplay or recovery tests.
