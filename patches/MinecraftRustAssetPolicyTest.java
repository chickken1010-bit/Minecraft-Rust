package com.tungsten.fclcore.download.game;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class MinecraftRustAssetPolicyTest {
    @Test
    public void liteModeSkipsOnlyBackgroundMusicFor1211() {
        assertTrue(MinecraftRustAssetPolicy.shouldSkipAsset(
                "1.21.1", "minecraft/sounds/music/game/ancestry.ogg", true));
    }

    @Test
    public void liteModeKeepsMusicDiscsAndSoundEffects() {
        assertFalse(MinecraftRustAssetPolicy.shouldSkipAsset(
                "1.21.1", "minecraft/sounds/records/13.ogg", true));
        assertFalse(MinecraftRustAssetPolicy.shouldSkipAsset(
                "1.21.1", "minecraft/sounds/entity/player/hurt1.ogg", true));
    }

    @Test
    public void fullModeDownloadsBackgroundMusic() {
        assertFalse(MinecraftRustAssetPolicy.shouldSkipAsset(
                "1.21.1", "minecraft/sounds/music/game/ancestry.ogg", false));
    }

    @Test
    public void otherMinecraftVersionsAreUnchanged() {
        assertFalse(MinecraftRustAssetPolicy.shouldSkipAsset(
                "1.20.1", "minecraft/sounds/music/game/ancestry.ogg", true));
    }

    @Test
    public void unrelatedAssetPathsAreUnchanged() {
        assertFalse(MinecraftRustAssetPolicy.shouldSkipAsset(
                "1.21.1", "minecraft/textures/block/stone.png", true));
    }
}
