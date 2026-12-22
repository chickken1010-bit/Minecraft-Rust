# Architecture

1. Pin a maintained Android launcher source revision and audit submodules/licenses.
2. Produce a reproducible debug APK before extensive customization.
3. Integrate Rust policy logic through JNI or a narrow C ABI; keep it independently testable.
4. Add profile-scoped mod quarantine with atomic reversible file moves, crash evidence and retry budget.
5. Verify accounts, Minecraft 1.21.1, controls and resource packs on real ARM64 Android hardware.

FCL is a candidate base because its current documentation describes an Android Java/Kotlin launcher using Amethyst-Android, supporting Microsoft/offline accounts, mod/resource packs and custom controls. Its GPL-3.0 terms and third-party notices must be followed. Do not reuse upstream signing keys.

Safe Launch must distinguish high-confidence mod crashes from JVM, renderer, launcher and core game failures. Low-confidence attribution must not trigger automatic mod disabling. Preserve every mod file and offer restore.