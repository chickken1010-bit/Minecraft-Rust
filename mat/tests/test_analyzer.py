import json, zipfile
from app.analyzer import analyze_jar
def make_jar(path,entries):
    with zipfile.ZipFile(path,"w") as z:
        z.writestr("META-INF/MANIFEST.MF","Manifest-Version: 1.0\n")
        for name,value in entries.items(): z.writestr(name,value)
def test_fabric_metadata(tmp_path):
    p=tmp_path/"fabric.jar"
    make_jar(p,{"fabric.mod.json":json.dumps({"id":"samplemod","name":"Sample Mod","version":"1.2.3","depends":{"minecraft":["1.20.1"],"fabricloader":">=0.14"}})})
    r=analyze_jar(p)
    assert r["valid_jar"] and "Fabric" in r["loaders"]
    assert r["mod_id"]=="samplemod" and "1.20.1" in r["minecraft_versions"]
    assert any(d["id"]=="fabricloader" for d in r["dependencies"])
def test_forge_metadata(tmp_path):
    p=tmp_path/"forge.jar"
    make_jar(p,{"META-INF/mods.toml":'modLoader="javafml"\nloaderVersion="[47,)"\n[[mods]]\nmodId="forgemod"\ndisplayName="Forge Mod"\nversion="2.0"\n[[dependencies.forgemod]]\nmodId="minecraft"\nmandatory=true\nversionRange="[1.20.1]"\n'})
    r=analyze_jar(p)
    assert "Forge" in r["loaders"] and r["mod_id"]=="forgemod"
    assert any(d["id"]=="minecraft" for d in r["dependencies"])
def test_bad_zip(tmp_path):
    p=tmp_path/"bad.jar"; p.write_bytes(b"not a jar")
    r=analyze_jar(p)
    assert not r["valid_jar"] and r["sha256"]
def test_unknown_loader_warns(tmp_path):
    p=tmp_path/"plain.jar"; make_jar(p,{})
    r=analyze_jar(p)
    assert not r["loaders"] and r["warnings"]
