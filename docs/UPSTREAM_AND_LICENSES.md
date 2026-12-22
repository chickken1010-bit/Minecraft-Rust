# Upstream base and license obligations

## Compatibility base

Minecraft Rust currently uses [Fold Craft Launcher (FCL)](https://github.com/FCL-Team/FoldCraftLauncher)
as its Android compatibility base. FCL describes itself as an Android Minecraft Java
Edition launcher built on HMCL core functionality and the Amethyst-Android runtime
backend. The upstream project already provides account handling, game version
management, mod loaders, resource management, customizable touch controls, and
renderer support. Minecraft Rust must add and verify its own identity, UX, and
Safe Launch behavior rather than claim these upstream capabilities as original work.

Pinned CI source revision: `8756404718b34241f496241bc701540615974995`.

## Required attribution and licensing

FCL is licensed under GNU GPL version 3. A distributed modified launcher must comply
with GPL-3.0, including preserving notices, marking modifications, providing the
complete corresponding source and build scripts to recipients, and licensing covered
derivative work under GPL-3.0-compatible terms. Review every bundled component
separately; FCL's dependency list includes components with different licenses,
including LGPL, AGPL, MPL, BSD, MIT, Apache, and other terms.

Do not remove upstream copyright notices. Do not imply that FCL or its contributors
endorse Minecraft Rust. Keep an explicit About / Open Source attribution screen in
the finished app.

## Signing and credentials

The upstream repository contains signing-related files. The Minecraft Rust CI
preparation script removes `key-store.jks`, `debug-key.jks`, and
`private_key.pepk` from its temporary checkout. The debug APK is signed with the
runner-generated Android debug key. Never reuse upstream signing credentials.
A production release requires a new project-owned keystore held in protected
secrets; no signing secret belongs in Git.

## Current integration boundary

The Rust crate in this repository currently defines and tests a policy decision model.
It is not yet called by FCL's Android/JVM launch lifecycle. The Android integration
still needs to:
1. Collect launch exit status and crash logs without treating every crash as a mod fault.
2. Attribute a failure to a specific mod only when evidence is strong.
3. Move only that mod into a profile-local quarantine directory using an atomic,
   reversible filesystem operation; never delete the original.
4. Persist the disabled-mod reason and provide a restore/re-enable UI.
5. Retry a bounded number of times, then offer a user-visible Safe Mode.
6. Preserve the original logs and clearly distinguish JVM, renderer, launcher, and
   game-core failures from suspected mod failures.

The current CI artifact is a development integration build. It does not establish
that Safe Launch, the Rust core, or all requested Minecraft Rust features are wired
into the Android application.

## Release checklist

- [ ] Integrate Rust policy into Android launch/recovery orchestration.
- [ ] Add profile-scoped reversible mod quarantine and restore UI.
- [ ] Add instrumentation tests for crash attribution and retry behavior.
- [ ] Verify Microsoft login and offline-mode behavior on a real device.
- [ ] Verify Minecraft Java 1.21.1 startup and gameplay on a real device.
- [ ] Verify mod loaders, resource packs, touch controls, keyboard, mouse, and gamepad.
- [ ] Audit dependency notices and provide complete corresponding source.
- [ ] Create a project-owned release signing key and signed release build.
- [ ] Test install, upgrade, launch, recovery, and uninstall on target Android devices.
