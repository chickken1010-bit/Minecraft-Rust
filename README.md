# Minecraft Rust

Android launcher project for Minecraft: Java Edition 1.21.1.

> Status: early scaffold only. This repository does not yet contain a runnable Android APK.

## Goals
- Standalone Android APK; no separate Pojav/FCL installation.
- Microsoft and offline account modes.
- Custom touch controls: drag, resize, opacity, bindings, saved layouts, virtual mouse, keyboard/gamepad.
- Mod and resource-pack management.
- Safe Launch: quarantine a strongly identified failing optional mod without deleting it, retry a bounded number of times, and allow restoring it.
- Rust for launcher policy/services; retain JVM, Android and graphics components needed to run Java Edition.

## Strategy
Do not rewrite the JVM or Android graphics stack in Rust. Use a maintained Android launcher/backend as the compatibility base, then brand and extend it. Fold Craft Launcher (FCL) is a candidate: its documentation lists Microsoft/offline accounts, mod/resource-pack management, customizable controls and Amethyst-Android backend. FCL is GPL-3.0; preserve notices, comply with source-distribution obligations and use our own signing key for modified builds.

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
- .github/workflows: Rust core CI. Android CI will be added after pinning the Android source baseline and SDK/NDK versions.

## Current build boundary
Java 21 and Git are present in the current build container. Gradle, Rust/Cargo, Android SDK/NDK and ADB are absent. Direct GitHub cloning also fails due to unavailable DNS/network. No APK has been built or tested yet.

## Upstream candidate
https://github.com/FCL-Team/FoldCraftLauncher
Build instructions: https://fcl-team.github.io/en/docs/building

## License
Project-specific code is GPL-3.0-or-later unless a file says otherwise. Upstream components retain their own licenses and notices.
