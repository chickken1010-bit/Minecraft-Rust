# Minecraft Rust

[![Rust core CI](https://github.com/chickken1010-bit/Minecraft-Rust/actions/workflows/rust.yml/badge.svg)](https://github.com/chickken1010-bit/Minecraft-Rust/actions/workflows/rust.yml) [![Android debug APK](https://github.com/chickken1010-bit/Minecraft-Rust/actions/workflows/android.yml/badge.svg)](https://github.com/chickken1010-bit/Minecraft-Rust/actions/workflows/android.yml)

Android launcher project for Minecraft: Java Edition 1.21.1.

> Status: a first Android debug APK has been built and archived by GitHub Actions. Real-device installation, gameplay and Safe Launch integration are still pending.

## Goals
- Standalone Android APK; no separate Pojav/FCL installation.
- Microsoft and offline account modes.
- Custom touch controls: drag, resize, opacity, bindings, saved layouts, virtual mouse, keyboard/gamepad.
- Mobile Lite downloads for Minecraft 1.21.1: skip background music (about 520 MiB) while keeping gameplay sound effects and music-disc audio; full assets can be fetched later from Settings > Download.
- Mod and resource-pack management.
- Safe Launch: quarantine a strongly identified failing optional mod without deleting it, retry a bounded number of times, and allow restoring it.
- Rust for launcher policy/services; retain JVM, Android and graphics components needed to run Java Edition.

## Strategy
Do not rewrite the JVM or Android graphics stack in Rust. Use a maintained Android launcher/backend as the compatibility base, then brand and extend it. Fold Craft Launcher (FCL) is the selected pinned compatibility base: its documentation lists Microsoft/offline accounts, mod/resource-pack management, customizable controls and Amethyst-Android backend. FCL is GPL-3.0; preserve notices, comply with source-distribution obligations and use our own signing key for modified builds.

## Safe Launch rules
1. Never automatically delete a mod.
2. Auto-quarantine only with high-confidence attribution to a specific optional mod.
3. Preserve the original JAR and metadata; disable only within the affected profile.
4. Bound retries; never loop indefinitely.
5. Do not hide JVM, renderer, launcher or core game failures by disabling random mods.
6. Offer safe mode when attribution is weak and provide a restore control.

## Repository layout
- crates/rust-core: Rust policy library, initial Safe Launch decision logic.
- docs: architecture and test plan.
- .github/workflows: Rust core CI and Android debug APK pipeline.

## Current build boundary
The local build container does not include Gradle, Rust/Cargo, Android SDK/NDK or ADB, and direct GitHub cloning is unavailable there. GitHub Actions now provides remote Rust tests and an Android debug build; check the Actions tab for verified results. No device-level gameplay test has been completed yet.

## Upstream candidate
https://github.com/FCL-Team/FoldCraftLauncher
Build instructions: https://fcl-team.github.io/en/docs/building

## License
Project-specific code is GPL-3.0 unless a file says otherwise. Upstream components retain their own licenses and notices.


## Android build pipeline

The Android CI pipeline checks out a pinned Fold Craft Launcher compatibility base,
applies the Minecraft Rust application ID, localized launcher label, and custom pixel-block icon, removes upstream signing
material, and builds a debug APK using the CI runner's own debug key. The artifact is
a development build, not a production release and not yet a claim that all Minecraft
Rust-specific features are integrated.

- Upstream compatibility base: [FCL-Team/FoldCraftLauncher](https://github.com/FCL-Team/FoldCraftLauncher)
- Pinned upstream revision: `8756404718b34241f496241bc701540615974995`
- Android module: `:FCL`
- Build task: `:FCL:assembleDebug`
- App ID in the prepared CI checkout: `com.minecraftrust.launcher`
- CI artifacts are temporary (14 days) and signed with an ephemeral CI debug key.

Do not use, copy, or publish the upstream repository's signing keystores or private
key material. Before any public release, replace the debug signing configuration with
a project-owned release key stored only in protected signing secrets, review all
upstream and dependency licenses, and publish the corresponding source.

See [UPSTREAM_AND_LICENSES.md](docs/UPSTREAM_AND_LICENSES.md) for provenance and
the GPL-3.0 compliance checklist.


Feature-by-feature implementation and verification status: [docs/FEATURE_STATUS.md](docs/FEATURE_STATUS.md).

Safe Mode behavior and remaining automatic recovery work: [docs/SAFE_LAUNCH.md](docs/SAFE_LAUNCH.md).
