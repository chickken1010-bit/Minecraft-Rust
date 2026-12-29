import json
import zipfile

from app.analyzer import MAX_UNCOMPRESSED_BYTES, analyze_jar


def make_jar(path, entries):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n")
        for name, value in entries.items():
            archive.writestr(name, value)


def test_fabric_metadata(tmp_path):
    path = tmp_path / "fabric.jar"
    make_jar(path, {"fabric.mod.json": json.dumps({
        "id": "samplemod", "name": "Sample Mod", "version": "1.2.3",
        "depends": {"minecraft": ["1.20.1"], "fabricloader": ">=0.14"},
    })})
    result = analyze_jar(path)
    assert result["valid_jar"] and "Fabric" in result["loaders"]
    assert result["mod_id"] == "samplemod"
    assert "1.20.1" in result["minecraft_versions"]
    assert any(dep["id"] == "fabricloader" for dep in result["dependencies"])


def test_forge_metadata(tmp_path):
    path = tmp_path / "forge.jar"
    make_jar(path, {"META-INF/mods.toml": (
        'modLoader="javafml"\nloaderVersion="[47,)"\n[[mods]]\n'
        'modId="forgemod"\ndisplayName="Forge Mod"\nversion="2.0"\n'
        '[[dependencies.forgemod]]\nmodId="minecraft"\nmandatory=true\n'
        'versionRange="[1.20.1]"\n'
    )})
    result = analyze_jar(path)
    assert "Forge" in result["loaders"] and result["mod_id"] == "forgemod"
    assert " [1.20.1]".strip() in result["minecraft_versions"]


def test_bad_zip(tmp_path):
    path = tmp_path / "bad.jar"
    path.write_bytes(b"not a jar")
    result = analyze_jar(path)
    assert not result["valid_jar"] and result["sha256"]


def test_unknown_loader_warns(tmp_path):
    path = tmp_path / "plain.jar"
    make_jar(path, {})
    result = analyze_jar(path)
    assert not result["loaders"] and result["warnings"]


def test_oversized_archive_rejected_before_decompression(tmp_path, monkeypatch):
    path = tmp_path / "large.jar"
    make_jar(path, {"payload.bin": b"x"})
    monkeypatch.setattr("app.analyzer.MAX_UNCOMPRESSED_BYTES", 0)
    result = analyze_jar(path)
    assert not result["valid_jar"]
    assert any("size limit" in warning for warning in result["warnings"])


def test_malformed_fabric_metadata_returns_warning(tmp_path):
    path = tmp_path / "malformed.jar"
    make_jar(path, {"fabric.mod.json": "{ definitely not json"})
    result = analyze_jar(path)
    assert not result["loaders"]
    assert any("JSONDecodeError" in warning for warning in result["warnings"])



def test_archive_entry_count_limit(tmp_path, monkeypatch):
    path = tmp_path / "many.jar"
    make_jar(path, {"payload.bin": b"x"})
    monkeypatch.setattr("app.analyzer.MAX_ARCHIVE_ENTRIES", 1)
    result = analyze_jar(path)
    assert not result["valid_jar"]
    assert any("too many ZIP entries" in warning for warning in result["warnings"])


def test_suspicious_compression_ratio_rejected(tmp_path, monkeypatch):
    path = tmp_path / "compressed.jar"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\\n")
        archive.writestr("payload.bin", b"A" * 4096)
    monkeypatch.setattr("app.analyzer.MAX_COMPRESSION_RATIO", 1)
    result = analyze_jar(path)
    assert not result["valid_jar"]
    assert any("compression ratio" in warning for warning in result["warnings"])


def test_oversized_metadata_rejected(tmp_path, monkeypatch):
    path = tmp_path / "metadata-too-large.jar"
    make_jar(path, {"fabric.mod.json": json.dumps({"id": "x"})})
    monkeypatch.setattr("app.analyzer.MAX_METADATA_BYTES", 1)
    result = analyze_jar(path)
    assert not result["valid_jar"]
    assert any("metadata file too large" in warning for warning in result["warnings"])
