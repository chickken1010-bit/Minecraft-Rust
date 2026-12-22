# Feature status

Status is intentionally conservative: "upstream capability" means the pinned FCL
base contains the feature, not that Minecraft Rust has completed device verification.

| Area | Current state | Remaining work |
|---|---|---|
| Android launcher | 0.1.0 debug APK built; next build is ARM64-only and prebundles only Java 21, LWJGL 3.3.3 and JNA 5.14.0 for the 1.21.1 target | Verify compact APK install/launch on device; older MC versions may need extra runtimes |
| Microsoft account | Available in upstream FCL | Test real Microsoft/Xbox/Minecraft Java entitlement flow on device |
| Offline account | Available in upstream FCL | Test local launch; offline accounts only join servers configured for offline-mode |
| Minecraft Java 1.21.1 | Java 21/Fabric target; optional MioLibPatcher premain guard added; Lite mode skips only background music (about 519.8 MiB) and preserves gameplay sounds/music discs | Verify on device; toggle off to fetch missing music on the next dependency check |
| Mod loaders | Upstream supports common loaders including Fabric, Forge and NeoForge | Test compatibility on Android with representative mod sets |
| Mod manager | Upstream ModManager exposes disableMod/enableMod using a reversible `.disabled` suffix | Connect crash attribution to profile-specific quarantine and restore UI |
| Resource packs | Upstream resource management exists | Verify install, enable/disable and in-game application |
| Touch controls | Upstream customizable controls and virtual mouse exist | Test editor interactions, saved layouts and reset behavior |
| Keyboard / mouse / gamepad | Upstream input support exists | Verify with physical peripherals on device |
| Rust Safe Launch policy | Rust decision core implemented; 9 unit tests pass in GitHub Actions | Integrate into Android launch lifecycle and persist recovery state |
| User-confirmed Safe Mode fallback | Integrated in crash-page patch; 4 JVM filesystem tests pass; 0.1.0 APK verified | Emulator/device smoke test pending; retry is manual via Play button |\n| Automatic per-mod crash recovery | Not integrated yet | High-confidence crash attribution, Rust policy integration, single-mod quarantine and bounded relaunch |
| PvP HUD utilities | Not implemented in Minecraft Rust | Implement CPS/FPS/Armor HUD/Keystrokes/Crosshair/Sprint/Zoom where compatible |
| Performance | No Minecraft Rust device profile yet | Benchmark RAM, FPS, thermals and renderer compatibility on target phones |
| Device verification | Not completed | Install APK and run end-to-end tests on real Android hardware |

## Safe Launch implementation boundary

The Rust core decides whether to launch normally, retry without a strongly identified
mod, offer Safe Mode, or stop on a core/unknown failure. It does not itself inspect
crash logs or move files. The Android integration must use FCL's profile-aware mod
manager and preserve the original mod so users can restore it. Until that integration
and device testing are complete, Safe Launch is a tested policy prototype, not an
active in-game recovery feature.
