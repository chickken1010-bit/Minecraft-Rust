from __future__ import annotations

import hashlib
import json
import tomllib
import zipfile
from pathlib import Path
from typing import Any

# Defensive limits for untrusted ZIP/JAR input. This analyzer never loads classes
# or executes code from the uploaded archive.
MAX_ARCHIVE_ENTRIES = 10_000
MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024
MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200


def analyze_jar(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    digest = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)

    out: dict[str, Any] = {
        "file_name": p.name,
        "size_bytes": p.stat().st_size,
        "sha256": digest.hexdigest(),
        "valid_jar": False,
        "minecraft_versions": [],
        "loaders": [],
        "mod_id": None,
        "mod_name": None,
        "mod_version": None,
        "dependencies": [],
        "metadata_files": [],
        "warnings": [],
    }

    try:
        with zipfile.ZipFile(p) as z:
            infos = z.infolist()
            if len(infos) > MAX_ARCHIVE_ENTRIES:
                out["warnings"].append("Archive rejected: too many ZIP entries.")
                return out

            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                out["warnings"].append("Archive rejected: uncompressed size limit exceeded.")
                return out

            for info in infos:
                if info.file_size > MAX_METADATA_BYTES and info.filename in {
                    "fabric.mod.json", "quilt.mod.json", "mcmod.info",
                    "META-INF/mods.toml", "META-INF/neoforge.mods.toml",
                }:
                    out["warnings"].append("Archive rejected: metadata file too large.")
                    return out
                if info.file_size > 0 and info.compress_size == 0:
                    out["warnings"].append("Archive rejected: invalid compression size.")
                    return out
                if info.compress_size > 0 and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                    out["warnings"].append("Archive rejected: suspicious compression ratio.")
                    return out

            bad = z.testzip()
            if bad:
                out["warnings"].append("Corrupt ZIP member: " + bad)
                return out

            names = {info.filename for info in infos}
            out["valid_jar"] = (
                "META-INF/MANIFEST.MF" in names
                or any(n.endswith((".class", ".json", ".toml")) for n in names)
            )
            known = {
                "fabric.mod.json", "quilt.mod.json", "mcmod.info",
                "META-INF/mods.toml", "META-INF/neoforge.mods.toml",
                "META-INF/MANIFEST.MF",
            }
            out["metadata_files"] = sorted(names & known)

            if "fabric.mod.json" in names:
                d = json.loads(z.read("fabric.mod.json"))
                out["loaders"].append("Fabric")
                out["mod_id"] = d.get("id")
                out["mod_name"] = d.get("name")
                out["mod_version"] = d.get("version")
                for key, value in d.get("depends", {}).items():
                    if key == "minecraft":
                        out["minecraft_versions"].extend(
                            value if isinstance(value, list) else [str(value)]
                        )
                    else:
                        out["dependencies"].append({"id": key, "version": value})

            for filename, loader in (
                ("META-INF/mods.toml", "Forge"),
                ("META-INF/neoforge.mods.toml", "NeoForge"),
            ):
                if filename not in names:
                    continue
                d = tomllib.loads(z.read(filename).decode("utf-8"))
                out["loaders"].append(loader)
                mods = d.get("mods", [])
                if mods:
                    mod = mods[0]
                    out["mod_id"] = out["mod_id"] or mod.get("modId")
                    out["mod_name"] = out["mod_name"] or mod.get("displayName")
                    out["mod_version"] = out["mod_version"] or mod.get("version")
                for group in d.get("dependencies", {}).values():
                    if isinstance(group, list):
                        for dep in group:
                            if dep.get("modId") == "minecraft":
                                out["minecraft_versions"].append(dep.get("versionRange"))
                            else:
                                out["dependencies"].append({
                                    "id": dep.get("modId"),
                                    "version": dep.get("versionRange"),
                                    "mandatory": dep.get("mandatory", True),
                                })

            if "mcmod.info" in names:
                raw = json.loads(z.read("mcmod.info"))
                entries = raw if isinstance(raw, list) else raw.get("modList", [])
                if entries:
                    mod = entries[0]
                    out["mod_id"] = out["mod_id"] or mod.get("modid")
                    out["mod_name"] = out["mod_name"] or mod.get("name")
                    out["mod_version"] = out["mod_version"] or mod.get("version")
                    if mod.get("mcversion"):
                        out["minecraft_versions"].append(str(mod["mcversion"]))
                    out["loaders"].append("Forge (legacy)")

    except (
        zipfile.BadZipFile, OSError, UnicodeDecodeError, json.JSONDecodeError,
        tomllib.TOMLDecodeError, KeyError, TypeError, AttributeError,
    ) as exc:
        out["warnings"].append(type(exc).__name__ + ": " + str(exc))
        return out

    out["loaders"] = sorted(set(out["loaders"]))
    out["minecraft_versions"] = sorted(
        {str(v) for v in out["minecraft_versions"] if v}
    )
    if not out["loaders"]:
        out["warnings"].append("Không tìm thấy metadata loader đã biết.")
    if not out["minecraft_versions"]:
        out["warnings"].append("Không xác định được Minecraft version từ metadata.")
    if not out["dependencies"]:
        out["warnings"].append("Không tìm thấy dependency khai báo.")
    return out
