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

s = strings.read_text(encoding="utf-8")
old_label = '<string name="app_name" translatable="false">Fold Craft Launcher</string>'
if s.count(old_label) != 1:
    raise SystemExit("Expected exactly one launcher label; refusing unsafe patch")
strings.write_text(s.replace(old_label, '<string name="app_name" translatable="false">Minecraft Rust</string>', 1), encoding="utf-8")

# Never use or ship upstream signing material. Debug builds are signed by the CI runner.
for name in ("key-store.jks", "debug-key.jks", "private_key.pepk"):
    p = root / name
    if p.exists():
        p.unlink()

print("Prepared Minecraft Rust CI checkout: app ID + app label changed; upstream signing files removed.")
