package com.tungsten.fclcore.download.game;

/**
 * Mobile download policy for Minecraft Rust's 1.21.1 profile.
 * Background music is optional at startup and can be fetched later by disabling Lite mode.
 */
public final class MinecraftRustAssetPolicy {
    private MinecraftRustAssetPolicy() {
    }

    public static boolean shouldSkipAsset(String gameVersion, String assetLocation, boolean liteMusicEnabled) {
        return liteMusicEnabled
                && "1.21.1".equals(gameVersion)
                && assetLocation != null
                && assetLocation.startsWith("minecraft/sounds/music/");
    }
}
