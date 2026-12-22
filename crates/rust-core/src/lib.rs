//! Policy primitives for Minecraft Rust. Android/JVM integration must supply crash
//! attribution and perform filesystem operations.
#![forbid(unsafe_code)]

use std::collections::BTreeSet;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum FailureKind {
    SuspectedMod {
        mod_id: String,
        confidence: AttributionConfidence,
    },
    CoreOrUnknown {
        detail: String,
    },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AttributionConfidence {
    High,
    Low,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Decision {
    RetryWithout {
        mod_id: String,
    },
    OfferSafeMode {
        reason: String,
    },
    Stop {
        reason: String,
    },
    LaunchNormally,
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct LaunchState {
    pub disabled_mods: BTreeSet<String>,
    pub recovery_retries: u8,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SafeLaunchPolicy {
    pub max_retries: u8,
}

impl Default for SafeLaunchPolicy {
    fn default() -> Self {
        Self { max_retries: 3 }
    }
}

impl SafeLaunchPolicy {
    pub fn decide(&self, state: &LaunchState, failure: Option<&FailureKind>) -> Decision {
        let Some(failure) = failure else {
            return Decision::LaunchNormally;
        };

        match failure {
            FailureKind::SuspectedMod {
                mod_id,
                confidence: AttributionConfidence::High,
            } => {
                if mod_id.trim().is_empty() || mod_id.trim() != mod_id.as_str() {
                    return Decision::OfferSafeMode {
                        reason: "Invalid or unnormalized mod identifier from crash classifier"
                            .into(),
                    };
                }
                if state.disabled_mods.contains(mod_id) {
                    return Decision::Stop {
                        reason: format!(
                            "Mod {mod_id} is already disabled; refusing a recovery loop"
                        ),
                    };
                }
                if state.recovery_retries >= self.max_retries {
                    return Decision::OfferSafeMode {
                        reason: "Safe Launch retry limit reached".into(),
                    };
                }
                Decision::RetryWithout {
                    mod_id: mod_id.clone(),
                }
            }
            FailureKind::SuspectedMod {
                mod_id,
                confidence: AttributionConfidence::Low,
            } => Decision::OfferSafeMode {
                reason: format!(
                    "Possible mod failure ({mod_id}), but evidence is insufficient for automatic quarantine"
                ),
            },
            FailureKind::CoreOrUnknown { detail } => Decision::Stop {
                reason: format!(
                    "Core or unknown failure; do not mask it by disabling mods: {detail}"
                ),
            },
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn high_confidence_failure() -> FailureKind {
        FailureKind::SuspectedMod {
            mod_id: "bad".into(),
            confidence: AttributionConfidence::High,
        }
    }

    #[test]
    fn no_failure_launches_normally() {
        assert_eq!(
            SafeLaunchPolicy::default().decide(&LaunchState::default(), None),
            Decision::LaunchNormally
        );
    }

    #[test]
    fn high_confidence_mod_isolated() {
        assert_eq!(
            SafeLaunchPolicy::default()
                .decide(&LaunchState::default(), Some(&high_confidence_failure())),
            Decision::RetryWithout {
                mod_id: "bad".into()
            }
        );
    }

    #[test]
    fn low_confidence_offers_safe_mode() {
        let failure = FailureKind::SuspectedMod {
            mod_id: "maybe".into(),
            confidence: AttributionConfidence::Low,
        };
        assert!(matches!(
            SafeLaunchPolicy::default().decide(&LaunchState::default(), Some(&failure)),
            Decision::OfferSafeMode { .. }
        ));
    }

    #[test]
    fn core_failure_stops() {
        let failure = FailureKind::CoreOrUnknown {
            detail: "JVM init".into(),
        };
        assert!(matches!(
            SafeLaunchPolicy::default().decide(&LaunchState::default(), Some(&failure)),
            Decision::Stop { .. }
        ));
    }

    #[test]
    fn retry_limit_is_bounded() {
        let state = LaunchState {
            recovery_retries: 3,
            ..Default::default()
        };
        assert!(matches!(
            SafeLaunchPolicy::default().decide(&state, Some(&high_confidence_failure())),
            Decision::OfferSafeMode { .. }
        ));
    }

    #[test]
    fn already_disabled_mod_stops_recovery_loop() {
        let mut state = LaunchState::default();
        state.disabled_mods.insert("bad".into());
        assert!(matches!(
            SafeLaunchPolicy::default().decide(&state, Some(&high_confidence_failure())),
            Decision::Stop { .. }
        ));
    }

    #[test]
    fn empty_mod_id_is_never_quarantined() {
        let failure = FailureKind::SuspectedMod {
            mod_id: "  ".into(),
            confidence: AttributionConfidence::High,
        };
        assert!(matches!(
            SafeLaunchPolicy::default().decide(&LaunchState::default(), Some(&failure)),
            Decision::OfferSafeMode { .. }
        ));
    }

    #[test]
    fn unnormalized_mod_id_is_never_quarantined() {
        let failure = FailureKind::SuspectedMod {
            mod_id: " bad ".into(),
            confidence: AttributionConfidence::High,
        };
        assert!(matches!(
            SafeLaunchPolicy::default().decide(&LaunchState::default(), Some(&failure)),
            Decision::OfferSafeMode { .. }
        ));
    }

    #[test]
    fn custom_retry_limit_is_respected() {
        let policy = SafeLaunchPolicy { max_retries: 1 };
        let state = LaunchState {
            recovery_retries: 1,
            ..Default::default()
        };
        assert!(matches!(
            policy.decide(&state, Some(&high_confidence_failure())),
            Decision::OfferSafeMode { .. }
        ));
    }

    #[test]
    fn retry_is_allowed_below_limit() {
        let policy = SafeLaunchPolicy { max_retries: 2 };
        let state = LaunchState {
            recovery_retries: 1,
            ..Default::default()
        };
        assert_eq!(
            policy.decide(&state, Some(&high_confidence_failure())),
            Decision::RetryWithout {
                mod_id: "bad".into()
            }
        );
    }
}
