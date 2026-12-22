#!/usr/bin/env python3
"""Apply Minecraft Rust's reversible Lite-download option for 1.21.1 background music."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()


def replace_once(relative: str, old: str, new: str, label: str) -> None:
    path = root / relative
    if not path.is_file():
        raise SystemExit(f"Lite-download patch target is missing: {relative}")
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label} in {relative}, found {count}")
    path.write_text(content.replace(old, new, 1), encoding="utf-8")


# Add a visible toggle in Launcher Settings > Download.
adapter = "FCL/src/main/java/com/tungsten/fcl/ui/setting/LauncherSettingAdapter.kt"
replace_once(
    adapter,
    "    SWITCH_ALLOW_SCREENSHOTS,\n",
    "    SWITCH_ALLOW_SCREENSHOTS,\n    SWITCH_LITE_MUSIC_DOWNLOAD,\n",
    "Lite-download setting tag",
)
replace_once(
    adapter,
    """            Row.ButtonRow(
                R.string.settings_launcher_mod_cache,
""",
    """            Row.SwitchRow(
                R.string.settings_launcher_lite_music_download,
                { prefs.getBoolean("liteMusicAssets", true) },
                LauncherSettingTag.SWITCH_LITE_MUSIC_DOWNLOAD,
                R.string.settings_launcher_lite_music_download_desc,
                group = SettingGroup.Download
            ),
            Row.ButtonRow(
                R.string.settings_launcher_mod_cache,
""",
    "Lite-download settings row",
)

page = "FCL/src/main/java/com/tungsten/fcl/ui/setting/LauncherSettingPage.java"
replace_once(
    page,
    """            case SWITCH_ALLOW_SCREENSHOTS:
                sharedPreferences.edit().putBoolean("allowScreenshots", checked).apply();
                break;
""",
    """            case SWITCH_ALLOW_SCREENSHOTS:
                sharedPreferences.edit().putBoolean("allowScreenshots", checked).apply();
                break;
            case SWITCH_LITE_MUSIC_DOWNLOAD:
                sharedPreferences.edit().putBoolean("liteMusicAssets", checked).apply();
                Toast.makeText(
                        getContext(),
                        checked
                                ? R.string.settings_launcher_lite_music_download_enabled
                                : R.string.settings_launcher_lite_music_download_disabled,
                        Toast.LENGTH_LONG
                ).show();
                break;
""",
    "Lite-download setting persistence",
)

asset_task = "FCL/src/main/java/com/tungsten/fclcore/download/game/GameAssetDownloadTask.java"
replace_once(
    asset_task,
    "import com.google.gson.JsonParseException;\n",
    "import com.google.gson.JsonParseException;\nimport com.tungsten.fcl.FCLApp;\n",
    "Android preference access for Lite downloads",
)
replace_once(
    asset_task,
    """        int progress = 0;
        for (AssetObject assetObject : index.getObjects().values()) {
            if (isCancelled())
                throw new InterruptedException();
""",
    """        String gameVersion = dependencyManager.getGameRepository().getGameVersion(version).orElse(null);
        boolean liteMusicAssets = FCLApp.getAppContext()
                .getSharedPreferences("launcher", 0)
                .getBoolean("liteMusicAssets", true);

        int progress = 0;
        for (java.util.Map.Entry<String, AssetObject> assetEntry : index.getObjects().entrySet()) {
            AssetObject assetObject = assetEntry.getValue();
            if (isCancelled())
                throw new InterruptedException();

            // Background music is optional during first launch; missing tracks are downloaded
            // automatically on the next dependency check after Lite mode is turned off.
            if (MinecraftRustAssetPolicy.shouldSkipAsset(
                    gameVersion, assetEntry.getKey(), liteMusicAssets)) {
                updateProgress(++progress, index.getObjects().size());
                continue;
            }
""",
    "Skip optional 1.21.1 background music assets",
)

repo_root = Path(__file__).resolve().parent.parent
policy_source = repo_root / "patches" / "MinecraftRustAssetPolicy.java"
policy_test = repo_root / "patches" / "MinecraftRustAssetPolicyTest.java"
if not policy_source.is_file() or not policy_test.is_file():
    raise SystemExit("Minecraft Rust asset policy source or tests are missing")
policy_target = root / "FCL/src/main/java/com/tungsten/fclcore/download/game/MinecraftRustAssetPolicy.java"
test_target = root / "FCL/src/test/java/com/tungsten/fclcore/download/game/MinecraftRustAssetPolicyTest.java"
policy_target.parent.mkdir(parents=True, exist_ok=True)
test_target.parent.mkdir(parents=True, exist_ok=True)
policy_target.write_text(policy_source.read_text(encoding="utf-8"), encoding="utf-8")
test_target.write_text(policy_test.read_text(encoding="utf-8"), encoding="utf-8")

strings = {
    "values": {
        "settings_launcher_lite_music_download": "Lite downloads (skip background music)",
        "settings_launcher_lite_music_download_desc": "Saves about 520 MiB on Minecraft 1.21.1. Gameplay sounds and music-disc audio stay. Turn this off to download background music later.",
        "settings_launcher_lite_music_download_enabled": "Lite downloads enabled. Background music will be fetched later if you turn this off.",
        "settings_launcher_lite_music_download_disabled": "Full asset downloads enabled. Missing background music will download on the next game launch.",
    },
    "values-vi": {
        "settings_launcher_lite_music_download": "Tải gọn (bỏ nhạc nền)",
        "settings_launcher_lite_music_download_desc": "Tiết kiệm khoảng 520 MiB cho Minecraft 1.21.1. Âm thanh gameplay và nhạc đĩa vẫn được giữ. Tắt tùy chọn này để tải nhạc nền sau.",
        "settings_launcher_lite_music_download_enabled": "Đã bật tải gọn. Nhạc nền sẽ được tải nếu sau này bạn tắt tùy chọn này.",
        "settings_launcher_lite_music_download_disabled": "Đã bật tải đầy đủ. Nhạc nền còn thiếu sẽ được tải ở lần khởi chạy game tiếp theo.",
    },
}
for folder, entries in strings.items():
    path = root / "FCL/src/main/res" / folder / "strings.xml"
    if not path.is_file():
        raise SystemExit(f"Missing localization file: {path}")
    content = path.read_text(encoding="utf-8")
    if any(f'name="{key}"' in content for key in entries):
        raise SystemExit(f"Lite-download strings already exist in {folder}; refusing duplicates")
    if content.count("</resources>") != 1:
        raise SystemExit(f"Unexpected resources root in {path}")
    insertion = "".join(f'    <string name="{key}">{value}</string>\n' for key, value in entries.items())
    path.write_text(content.replace("</resources>", insertion + "</resources>", 1), encoding="utf-8")

print("Applied optional 1.21.1 Lite downloads: skip only background music; all gameplay sounds and music-disc assets remain.")
