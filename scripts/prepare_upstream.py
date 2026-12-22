#!/usr/bin/env python3
"""Prepare a private CI checkout of the pinned FCL upstream as Minecraft Rust.

This deliberately does not copy upstream signing keys or publish upstream artifacts as
an official release. It changes only the app ID and visible launcher label, and lets
Android Gradle Plugin use the CI-generated debug key.
"""
from pathlib import Path
import re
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

# Never use or ship upstream signing material. Debug builds are signed by the CI runner.
for name in ("key-store.jks", "debug-key.jks", "private_key.pepk"):
    p = root / name
    if p.exists():
        p.unlink()

print("Prepared Minecraft Rust CI checkout: app ID + app label changed; upstream signing files removed.")
