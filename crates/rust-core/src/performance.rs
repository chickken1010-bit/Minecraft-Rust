//! Conservative low-end Android graphics and memory recommendations.
 //! These are policy values; the Android launcher must apply them to the active
 //! FCL profile before they affect gameplay.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PerformanceProfile {
    pub java_heap_mb: u16,
    pub render_distance_chunks: u8,
    pub simulation_distance_chunks: u8,
    pub target_fps: u8,
    pub entity_distance_percent: u8,
    pub particles_minimal: bool,
    pub clouds_enabled: bool,
    pub shaders_enabled: bool,
    pub mipmap_levels: u8,
}

impl PerformanceProfile {
    /// Snapdragon 439-class baseline. RAM tiers are based on total device RAM,
    /// not free RAM; callers should still leave Android enough memory to operate.
    pub fn snapdragon_439(total_ram_gb: u8) -> Self {
        let (java_heap_mb, render_distance_chunks, simulation_distance_chunks) =
            if total_ram_gb <= 2 {
                (640, 4, 3)
            } else if total_ram_gb == 3 {
                (768, 5, 3)
            } else {
                (1024, 6, 4)
            };

        Self {
            java_heap_mb,
            render_distance_chunks,
            simulation_distance_chunks,
            target_fps: 30,
            entity_distance_percent: 50,
            particles_minimal: true,
            clouds_enabled: false,
            shaders_enabled: false,
            mipmap_levels: 0,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn two_gb_devices_get_the_lightest_profile() {
        let p = PerformanceProfile::snapdragon_439(2);
        assert_eq!(p.java_heap_mb, 640);
        assert_eq!(p.render_distance_chunks, 4);
        assert_eq!(p.simulation_distance_chunks, 3);
    }

    #[test]
    fn three_gb_devices_get_balanced_profile() {
        let p = PerformanceProfile::snapdragon_439(3);
        assert_eq!(p.java_heap_mb, 768);
        assert_eq!(p.render_distance_chunks, 5);
    }

    #[test]
    fn four_gb_devices_get_a_bit_more_headroom() {
        let p = PerformanceProfile::snapdragon_439(4);
        assert_eq!(p.java_heap_mb, 1024);
        assert_eq!(p.render_distance_chunks, 6);
    }

    #[test]
    fn expensive_effects_are_off_by_default() {
        let p = PerformanceProfile::snapdragon_439(3);
        assert!(p.particles_minimal);
        assert!(!p.clouds_enabled);
        assert!(!p.shaders_enabled);
        assert_eq!(p.mipmap_levels, 0);
        assert_eq!(p.target_fps, 30);
        assert_eq!(p.entity_distance_percent, 50);
    }
}
