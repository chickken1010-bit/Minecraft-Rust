from __future__ import annotations
import hashlib, json, tomllib, zipfile
from pathlib import Path
from typing import Any

def analyze_jar(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    digest = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    out = {"file_name": p.name, "size_bytes": p.stat().st_size, "sha256": digest.hexdigest(),
           "valid_jar": False, "minecraft_versions": [], "loaders": [], "mod_id": None,
           "mod_name": None, "mod_version": None, "dependencies": [], "metadata_files": [], "warnings": []}
    try:
        with zipfile.ZipFile(p) as z:
            bad = z.testzip()
            if bad:
                out["warnings"].append("Corrupt ZIP member: " + bad)
                return out
            names = set(z.namelist())
            out["valid_jar"] = "META-INF/MANIFEST.MF" in names or any(n.endswith((".class",".json",".toml")) for n in names)
            known = {"fabric.mod.json","quilt.mod.json","mcmod.info","META-INF/mods.toml","META-INF/neoforge.mods.toml","META-INF/MANIFEST.MF"}
            out["metadata_files"] = sorted(names & known)
            if "fabric.mod.json" in names:
                d = json.loads(z.read("fabric.mod.json"))
                out["loaders"].append("Fabric")
                out["mod_id"], out["mod_name"], out["mod_version"] = d.get("id"), d.get("name"), d.get("version")
                for key, value in d.get("depends", {}).items():
                    if key == "minecraft":
                        out["minecraft_versions"].extend(value if isinstance(value,list) else [str(value)])
                    else:
                        out["dependencies"].append({"id":key,"version":value})
            for filename, loader in (("META-INF/mods.toml","Forge"),("META-INF/neoforge.mods.toml","NeoForge")):
                if filename not in names: continue
                d = tomllib.loads(z.read(filename).decode("utf-8"))
                out["loaders"].append(loader)
                mods = d.get("mods", [])
                if mods:
                    m = mods[0]
                    out["mod_id"] = out["mod_id"] or m.get("modId")
                    out["mod_name"] = out["mod_name"] or m.get("displayName")
                    out["mod_version"] = out["mod_version"] or m.get("version")
                for group in d.get("dependencies", {}).values():
                    if isinstance(group,list):
                        for dep in group:
                            out["dependencies"].append({"id":dep.get("modId"),"version":dep.get("versionRange"),"mandatory":dep.get("mandatory",True)})
            if "mcmod.info" in names:
                raw = json.loads(z.read("mcmod.info"))
                entries = raw if isinstance(raw,list) else raw.get("modList",[])
                if entries:
                    m = entries[0]
                    out["mod_id"] = out["mod_id"] or m.get("modid")
                    out["mod_name"] = out["mod_name"] or m.get("name")
                    out["mod_version"] = out["mod_version"] or m.get("version")
                    if m.get("mcversion"): out["minecraft_versions"].append(str(m["mcversion"]))
                    out["loaders"].append("Forge (legacy)")
    except (zipfile.BadZipFile,OSError,UnicodeDecodeError,json.JSONDecodeError,tomllib.TOMLDecodeError) as e:
        out["warnings"].append(type(e).__name__ + ": " + str(e))
        return out
    out["loaders"] = sorted(set(out["loaders"]))
    out["minecraft_versions"] = sorted(set(out["minecraft_versions"]))
    if not out["loaders"]: out["warnings"].append("Không tìm thấy metadata loader đã biết.")
    if not out["minecraft_versions"]: out["warnings"].append("Không xác định được Minecraft version từ metadata.")
    if not out["dependencies"]: out["warnings"].append("Không tìm thấy dependency khai báo.")
    return out
