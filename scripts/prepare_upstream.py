#!/usr/bin/env python3
"""Prepare a private CI checkout of the pinned FCL upstream as Minecraft Rust.

This deliberately does not copy upstream signing keys or publish upstream artifacts as
an official release. It applies Minecraft Rust identity, theme and About/first-run branding,
and lets Android Gradle Plugin use the CI-generated debug key.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
gradle = root / "FCL" / "build.gradle.kts"
strings = root / "FCL" / "src" / "main" / "res" / "values" / "strings.xml"
manifest = root / "FCL" / "src" / "main" / "AndroidManifest.xml"
icon = root / "FCL" / "src" / "main" / "res" / "drawable" / "minecraft_rust_icon.xml"
if not gradle.is_file() or not strings.is_file():
    raise SystemExit("Pinned upstream checkout is incomplete: expected FCL Gradle and strings files")

g = gradle.read_text(encoding="utf-8")
old_id = 'applicationId = "com.tungsten.fcl"'
if g.count(old_id) != 1:
    raise SystemExit("Expected exactly one upstream applicationId declaration; refusing unsafe patch")
g = g.replace(old_id, 'applicationId = "com.minecraftrust.launcher"', 1)

for old, new in (
    ('versionCode = 1354', 'versionCode = 1'),
    ('versionName = "1.3.5.4"', 'versionName = "0.1.0"'),
):
    if g.count(old) != 1:
        raise SystemExit(f"Expected exactly one upstream version declaration: {old}")
    g = g.replace(old, new, 1)

# Remove only the upstream private-key signing override from the debug build type.
m = re.search(r'(?ms)(^    buildTypes \{.*?^        getByName\("debug"\) \{)(.*?)(^        \})', g)
if not m:
    raise SystemExit("Could not safely locate the debug build type")
debug_body = m.group(2)
line = '            signingConfig = signingConfigs.getByName("FCLKey")\n'
if debug_body.count(line) != 1:
    raise SystemExit("Expected exactly one upstream debug signing override; refusing unsafe patch")
debug_body = debug_body.replace(line, "", 1)
g = g[:m.start(2)] + debug_body + g[m.end(2):]
gradle.write_text(g, encoding="utf-8")

old_label = '<string name="app_name" translatable="false">Fold Craft Launcher</string>'
new_label = '<string name="app_name" translatable="false">Minecraft Rust</string>'
changed_labels = 0
for strings_file in root.glob("FCL/src/main/res/values*/strings.xml"):
    localized = strings_file.read_text(encoding="utf-8")
    count = localized.count(old_label)
    if count:
        strings_file.write_text(localized.replace(old_label, new_label), encoding="utf-8")
        changed_labels += count
if changed_labels < 1:
    raise SystemExit("No upstream launcher labels found; refusing unsafe patch")

# Give the standalone package its own simple pixel-block launcher icon.
if not manifest.is_file():
    raise SystemExit("Android manifest not found")
mtext = manifest.read_text(encoding="utf-8")
if mtext.count('android:icon="@mipmap/ic_launcher"') != 1 or mtext.count('android:roundIcon="@mipmap/ic_launcher"') != 1:
    raise SystemExit("Unexpected launcher icon declarations; refusing unsafe patch")
mtext = mtext.replace('android:icon="@mipmap/ic_launcher"', 'android:icon="@drawable/minecraft_rust_icon"', 1)
mtext = mtext.replace('android:roundIcon="@mipmap/ic_launcher"', 'android:roundIcon="@drawable/minecraft_rust_icon"', 1)
manifest.write_text(mtext, encoding="utf-8")
icon.write_text("""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#111827" android:pathData="M0,0h108v108h-108z"/>
    <path android:fillColor="#334155" android:pathData="M54,13 L94,34 L94,77 L54,98 L14,77 L14,34 Z"/>
    <path android:fillColor="#22C55E" android:pathData="M14,34 L54,13 L94,34 L54,55 Z"/>
    <path android:fillColor="#64748B" android:pathData="M14,34 L54,55 L54,98 L14,77 Z"/>
    <path android:fillColor="#1F2937" android:pathData="M54,55 L94,34 L94,77 L54,98 Z"/>
    <path android:fillColor="#F97316" android:pathData="M34,39 L44,29 L76,61 L66,71 Z"/>
    <path android:fillColor="#FDBA74" android:pathData="M30,31 L44,23 L53,32 L40,42 Z"/>
</vector>
""", encoding="utf-8")



# Apply the Minecraft Rust forest-green accent and branded splash screen.
colors_file = root / "FCL" / "src" / "main" / "res" / "values" / "colors.xml"
themes_file = root / "FCL" / "src" / "main" / "res" / "values" / "themes.xml"
if not colors_file.is_file() or not themes_file.is_file():
    raise SystemExit("Missing upstream theme resources")
colors_text = colors_file.read_text(encoding="utf-8")
for old, new in (
    ('<color name="default_theme_color">#7797CF</color>', '<color name="default_theme_color">#2D6A4F</color>'),
    ('<color name="default_theme_color_dark">#4E77C1</color>', '<color name="default_theme_color_dark">#1B4332</color>'),
):
    if colors_text.count(old) != 1:
        raise SystemExit(f"Expected exactly one upstream theme color: {old}")
    colors_text = colors_text.replace(old, new, 1)
colors_file.write_text(colors_text, encoding="utf-8")

themes_text = themes_file.read_text(encoding="utf-8")
for old, new in (
    ('<item name="colorOnPrimary">@color/default_theme_color</item>', '<item name="colorOnPrimary">@color/white</item>'),
    ('<item name="colorOnSecondary">@color/default_theme_color</item>', '<item name="colorOnSecondary">@color/white</item>'),
    ('<item name="windowSplashScreenAnimatedIcon">@mipmap/ic_launcher_foreground</item>', '<item name="windowSplashScreenAnimatedIcon">@drawable/minecraft_rust_icon</item>'),
    ('<item name="windowSplashScreenBackground">@color/white</item>', '<item name="windowSplashScreenBackground">#111827</item>'),
):
    if themes_text.count(old) != 1:
        raise SystemExit(f"Expected exactly one upstream theme item: {old}")
    themes_text = themes_text.replace(old, new, 1)
themes_file.write_text(themes_text, encoding="utf-8")

# Replace the remaining first-run/About identity strings in English and Vietnamese.
localized_branding = {
    "values": {
        "splash_agreement": "Minecraft Rust needs storage access to manage game files. This permission is used for game data only.",
        "splash_permission_msg": "No storage permission, please grant Minecraft Rust the permission.",
        "notification_permission": "Minecraft Rust needs notification permission to help prevent issues during game installation or startup.",
        "splash_title": "Welcome to Minecraft Rust",
        "about_launcher": "Minecraft Rust",
        "about_developer": "Minecraft Rust Project",
        "about_desc": "Minecraft Rust is an Android launcher for Minecraft: Java Edition. It is based on Fold Craft Launcher (FCL), HMCL core functionality and the Amethyst-Android runtime backend. FCL is developed by FCL-Team; Minecraft Rust is independently maintained and is not endorsed by FCL-Team. This modified launcher is licensed under GPL-3.0. Third-party components retain their respective licenses.",
    },
    "values-vi": {
        "splash_agreement": "Minecraft Rust cần quyền truy cập bộ nhớ để quản lý tệp trò chơi. Quyền này chỉ được dùng cho dữ liệu trò chơi.",
        "splash_permission_msg": "Chưa có quyền lưu trữ, vui lòng cấp quyền cho Minecraft Rust.",
        "notification_permission": "Minecraft Rust cần quyền gửi thông báo để hạn chế sự cố khi cài đặt hoặc khởi động trò chơi.",
        "splash_title": "Chào mừng đến với Minecraft Rust",
        "about_launcher": "Minecraft Rust",
        "about_developer": "Dự án Minecraft Rust",
        "about_desc": "Minecraft Rust là trình khởi chạy Minecraft: Java Edition trên Android. Ứng dụng dựa trên Fold Craft Launcher (FCL), chức năng lõi HMCL và backend Amethyst-Android. FCL do FCL-Team phát triển; Minecraft Rust được duy trì độc lập và không được FCL-Team bảo trợ. Trình khởi chạy sửa đổi này được cấp phép GPL-3.0. Các thành phần bên thứ ba giữ nguyên giấy phép tương ứng.",
    },
}
for folder, replacements in localized_branding.items():
    strings_file = root / "FCL" / "src" / "main" / "res" / folder / "strings.xml"
    if not strings_file.is_file():
        raise SystemExit(f"Missing localization resource file: {strings_file}")
    localized = strings_file.read_text(encoding="utf-8")
    for key, value in replacements.items():
        pattern = re.compile(r'(<string name="' + re.escape(key) + r'"[^>]*>).*?(</string>)', re.S)
        localized, count = pattern.subn(lambda match: match.group(1) + value + match.group(2), localized, count=1)
        if count != 1:
            raise SystemExit(f"Could not patch exactly one localized string: {folder}/{key}")
    strings_file.write_text(localized, encoding="utf-8")

# Never use or ship upstream signing material. Debug builds are signed by the CI runner.
for name in ("key-store.jks", "debug-key.jks", "private_key.pepk"):
    p = root / name
    if p.exists():
        p.unlink()

# This distribution targets Minecraft 1.21.1 on the user's ARM64 Android phone.
# Keep only the runtime versions visible in the supplied 1.21.1 launch log to avoid
# shipping/extracting unused Java and LWJGL bundles in the initial install.
java_assets = root / "FCL" / "src" / "main" / "jreAssets" / "app_runtime" / "java"
if not (java_assets / "jre21").is_dir():
    raise SystemExit("Expected bundled Java 21 runtime for Minecraft 1.21.1")
for runtime_name in ("jre8", "jre17", "jre25"):
    unused_runtime = java_assets / runtime_name
    if unused_runtime.exists():
        shutil.rmtree(unused_runtime)

lwjgl_assets = root / "FCL" / "src" / "main" / "assets" / "app_runtime" / "lwjgl"
unused_lwjgl = lwjgl_assets / "3.4.1"
if unused_lwjgl.exists():
    shutil.rmtree(unused_lwjgl)
unused_lwjgl_aar = root / "FCL" / "libs" / "lwjgl-3.4.1-natives-release.aar"
if unused_lwjgl_aar.exists():
    unused_lwjgl_aar.unlink()

jna_assets = root / "FCL" / "src" / "main" / "assets" / "app_runtime" / "jna"
if jna_assets.is_dir():
    for jna_version in jna_assets.iterdir():
        if jna_version.is_dir() and jna_version.name != "5.14.0":
            shutil.rmtree(jna_version)

safe_launch_script = Path(__file__).with_name("apply_safe_launch.py")
if not safe_launch_script.is_file():
    raise SystemExit("Safe Launch integration script is missing")
subprocess.run([sys.executable, str(safe_launch_script), str(root)], check=True)

lite_download_script = Path(__file__).with_name("apply_mobile_lite_download.py")
if not lite_download_script.is_file():
    raise SystemExit("Mobile Lite-download integration script is missing")
subprocess.run([sys.executable, str(lite_download_script), str(root)], check=True)

print("Prepared Minecraft Rust CI checkout: identity, 1.21.1 runtime trim, Safe Mode, guarded MioLibPatcher and Lite-download mode applied.")
