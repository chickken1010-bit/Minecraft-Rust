# Build and test checklist

- [ ] Pin upstream source revision and audit license/submodules.
- [ ] Install matching JDK, Gradle wrapper, Android SDK and NDK.
- [ ] Build debug APK in CI.
- [ ] Install and launch on Android 8+ ARM64.
- [ ] Verify Microsoft login and offline profile.
- [ ] Install Minecraft 1.21.1 vanilla, then Fabric.
- [ ] Verify touch-control editing and saved layouts.
- [ ] Verify mod and resource-pack enable/disable.
- [ ] Inject a known failing optional mod; verify quarantine, retained file, retry cap and restore.
- [ ] Simulate JVM/renderer failure; verify no random mod quarantine.
- [ ] Test multiplayer on servers permitting the selected account mode.

Current container audit: Java 21 and Git present; Gradle, Rust/Cargo, Android SDK/NDK and ADB absent. GitHub clone failed because DNS/network is unavailable. No APK/device test can be claimed yet.