use anyhow::{bail, Context, Result};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, fs, path::Path};

const MAX_CONTEXT_CHUNK_VARIANT_BYTES: usize = 64 * 1024;

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Scenario {
    pub schema_version: String,
    pub scenario_id: String,
    pub description: String,
    pub proxy_profile: String,
    pub origin_profile: OriginProfile,
    pub cohort: Cohort,
    pub phase_plan: Vec<Phase>,
    pub policy_profile: PolicyProfile,
    #[serde(default)]
    pub identity_profile: Option<IdentityProfile>,
    pub repetitions: u32,
    pub timeouts_ms: Timeouts,
    pub seed: Option<i64>,
    #[serde(default)]
    pub notes: Vec<String>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct OriginProfile {
    pub status: u16,
    pub headers: BTreeMap<String, String>,
    pub body_variant: String,
    #[serde(default)]
    pub body_variants_by_context: BTreeMap<String, BTreeMap<String, String>>,
    #[serde(default)]
    pub chunk_variants_by_context: BTreeMap<String, BTreeMap<String, Vec<String>>>,
    #[serde(default)]
    pub chunks: Vec<ChunkSpec>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ChunkSpec {
    pub chunk_id: String,
    pub body_variant: String,
    pub release_gate: String,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Cohort {
    pub leader: Recipient,
    pub followers: Vec<Recipient>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Recipient {
    pub recipient_id: String,
    pub principal_label: String,
    pub request_context: BTreeMap<String, String>,
    pub credential_profile: String,
    #[serde(skip)]
    pub credential_token: Option<String>,
    #[serde(default)]
    pub vary_values: BTreeMap<String, String>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "UPPERCASE")]
pub enum Phase {
    T0,
    T1,
    T2,
}

impl Phase {
    pub fn as_str(&self) -> &'static str {
        match self { Self::T0 => "T0", Self::T1 => "T1", Self::T2 => "T2" }
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PolicyProfile {
    pub shared_cache: bool,
    pub protocol_baseline: String,
    pub application_policy: String,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct IdentityProfile {
    pub mode: String,
    pub credentials: BTreeMap<String, AuthenticatedIdentity>,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct AuthenticatedIdentity {
    pub principal: String,
    pub tenant: String,
    pub plan: String,
    pub token: String,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Timeouts {
    pub origin_gate: u64,
    pub follower_observation: u64,
    pub response_completion: u64,
}

pub fn load(path: &Path) -> Result<Scenario> {
    let raw = fs::read_to_string(path).with_context(|| format!("read scenario {}", path.display()))?;
    let scenario: Scenario = serde_yaml::from_str(&raw).context("parse scenario YAML")?;
    validate(&scenario)?;
    Ok(scenario)
}

pub fn validate(s: &Scenario) -> Result<()> {
    if s.schema_version != "1.0.0" { bail!("unsupported schema_version: {}", s.schema_version); }
    if !valid_id(&s.scenario_id) { bail!("scenario_id must contain 1-128 safe characters"); }
    if s.description.trim().is_empty() || s.description.len() > 1000 { bail!("description must be 1-1000 characters"); }
    if s.proxy_profile.trim().is_empty() { bail!("proxy_profile is required"); }
    if !matches!(s.policy_profile.protocol_baseline.as_str(), "rfc9111_shared_cache" | "private_cache" | "proxy_specific") { bail!("unsupported protocol_baseline"); }
    if !matches!(s.policy_profile.application_policy.as_str(), "same_principal_only" | "tenant_isolated" | "tenant_plan_isolated" | "declared_shareable" | "representation_only" | "custom_frozen_rule") { bail!("unsupported application_policy"); }
    if !(200..=599).contains(&s.origin_profile.status) { bail!("controlled origin supports final response status 200-599"); }
    if s.cohort.followers.len() > 64 { bail!("cohort supports at most 64 followers"); }
    if s.phase_plan.is_empty() { bail!("phase_plan cannot be empty"); }
    if s.phase_plan.iter().any(|p| matches!(p, Phase::T2)) && s.origin_profile.chunks.len() < 2 { bail!("T2 requires at least two configured origin chunks"); }
    if s.repetitions == 0 || s.repetitions > 10_000 { bail!("repetitions must be 1-10000"); }
    if s.timeouts_ms.origin_gate == 0 || s.timeouts_ms.follower_observation == 0 || s.timeouts_ms.response_completion == 0 {
        bail!("all timeout values must be positive");
    }
    if s.origin_profile.chunks.len() > 128 { bail!("origin profile supports at most 128 chunks"); }
    if !s.origin_profile.chunk_variants_by_context.is_empty() {
        if s.origin_profile.chunks.is_empty() {
            bail!("chunk_variants_by_context requires at least one configured chunk");
        }
        if !s.origin_profile.body_variants_by_context.is_empty() {
            bail!("use body_variants_by_context or chunk_variants_by_context, not both");
        }
        for (context, variants) in &s.origin_profile.chunk_variants_by_context {
            if context.trim().is_empty() || variants.is_empty() {
                bail!("chunk variant context and values must be non-empty");
            }
            for (value, chunks) in variants {
                if value.trim().is_empty() || chunks.len() != s.origin_profile.chunks.len()
                    || chunks.iter().any(|chunk| chunk.trim().is_empty() || chunk.len() > MAX_CONTEXT_CHUNK_VARIANT_BYTES) {
                    bail!("chunk variant for {context}={value} must provide one non-empty value per configured chunk");
                }
            }
        }
    }
    if !s.origin_profile.chunks.is_empty()
        && !s.origin_profile.body_variants_by_context.is_empty()
        && s.origin_profile.chunk_variants_by_context.is_empty() {
        bail!("chunked scenarios must use chunk_variants_by_context to preserve progressive boundaries");
    }
    let body_size: usize = if s.origin_profile.chunks.is_empty() { s.origin_profile.body_variant.len() } else {
        s.origin_profile.chunks.iter().map(|c| c.body_variant.len() + c.chunk_id.len() + s.scenario_id.len() + 16).sum()
    };
    let variant_size = s.origin_profile.chunk_variants_by_context.values()
        .flat_map(|values| values.values())
        .map(|chunks| chunks.iter().map(String::len).sum::<usize>())
        .max().unwrap_or(0);
    if body_size.max(variant_size) > 4 * 1024 * 1024 { bail!("synthetic origin body exceeds Go origin's 4 MiB limit"); }
    if s.origin_profile.headers.len() > 64 { bail!("origin profile supports at most 64 headers"); }
    let mut ids = std::collections::HashSet::new();
    for recipient in std::iter::once(&s.cohort.leader).chain(s.cohort.followers.iter()) {
        if !valid_id(&recipient.recipient_id) { bail!("invalid recipient_id: {}", recipient.recipient_id); }
        if !ids.insert(&recipient.recipient_id) { bail!("duplicate recipient_id: {}", recipient.recipient_id); }
        if !valid_id(&recipient.principal_label) || !valid_id(&recipient.credential_profile) { bail!("recipient principal and credential profile must be safe synthetic labels"); }
    }
    if let Some(identity) = &s.identity_profile {
        if identity.mode != "trusted_gateway" { bail!("unsupported identity_profile mode"); }
        if identity.credentials.is_empty() || identity.credentials.len() > 64 {
            bail!("trusted identity profile requires 1-64 credential mappings");
        }
        let mut credential_tokens = std::collections::HashSet::new();
        for (profile, mapped) in &identity.credentials {
            if !valid_id(profile) || !valid_id(&mapped.principal)
                || !valid_id(&mapped.tenant) || !valid_id(&mapped.plan)
                || !valid_id(&mapped.token) || mapped.token.len() < 16 {
                bail!("identity credential profiles, tokens and mapped labels must be safe synthetic values");
            }
            if !credential_tokens.insert(&mapped.token) {
                bail!("trusted identity credential tokens must be unique");
            }
        }
        for recipient in std::iter::once(&s.cohort.leader).chain(s.cohort.followers.iter()) {
            if !identity.credentials.contains_key(&recipient.credential_profile) {
                bail!("recipient {} has no trusted identity mapping for credential profile {}",
                    recipient.recipient_id, recipient.credential_profile);
            }
        }
    }
    let mut phases = std::collections::HashSet::new();
    for phase in &s.phase_plan {
        if !phases.insert(phase.as_str()) { bail!("duplicate phase: {}", phase.as_str()); }
    }
    for chunk in &s.origin_profile.chunks {
        if !matches!(chunk.release_gate.as_str(), "headers" | "chunk_1" | "chunk_2" | "complete") {
            bail!("unsupported chunk release_gate: {}", chunk.release_gate);
        }
    }
    Ok(())
}

fn valid_id(v: &str) -> bool {
    !v.is_empty() && v.len() <= 128 && v.chars().all(|c| c.is_ascii_alphanumeric() || "._:-".contains(c))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn phase_names_are_stable() {
        assert_eq!(Phase::T0.as_str(), "T0");
        assert_eq!(Phase::T1.as_str(), "T1");
        assert_eq!(Phase::T2.as_str(), "T2");
    }

    #[test]
    fn phase_one_e10_example_parses() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility.example.yaml");
        let scenario: Scenario = serde_yaml::from_str(raw).expect("example YAML parses");
        validate(&scenario).expect("example scenario validates");
        assert_eq!(scenario.scenario_id, "E10_MIXED_ELIGIBILITY");
        assert_eq!(scenario.cohort.followers.len(), 1);
    }

    #[test]
    fn progressive_variant_scenarios_preserve_all_chunk_boundaries() {
        let scenarios = [
            include_str!("../../research/phase-1/examples/E03-no-store-response-t1.example.yaml"),
            include_str!("../../research/phase-1/examples/E03-no-store-response-t2.example.yaml"),
            include_str!("../../research/phase-1/examples/E10-mixed-eligibility-progressive.example.yaml"),
            include_str!("../../research/phase-1/examples/E10-mixed-eligibility-progressive-t2.example.yaml"),
            include_str!("../../research/phase-1/examples/E10-mixed-eligibility-progressive-t2-large-first-chunk.example.yaml"),
            include_str!("../../research/phase-1/examples/E10-all-ineligible-progressive-t2-large-first-chunk.example.yaml"),
        ];
        for raw in scenarios {
            let scenario: Scenario = serde_yaml::from_str(raw).expect("progressive YAML parses");
            validate(&scenario).expect("progressive scenario validates");
            assert_eq!(scenario.origin_profile.chunk_variants_by_context.len(), 1);
            assert_eq!(
                scenario.origin_profile.chunk_variants_by_context.values().next().unwrap().values().next().unwrap().len(),
                scenario.origin_profile.chunks.len()
            );
        }
    }

    #[test]
    fn large_chunk_variants_are_accepted_for_t2_visibility_controls() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility-progressive-t2-large-first-chunk.example.yaml");
        let scenario: Scenario = serde_yaml::from_str(raw).expect("large T2 YAML parses");
        validate(&scenario).expect("8 KiB tenant-specific chunk variants validate");
        let first_chunk = &scenario.origin_profile.chunk_variants_by_context["tenant"]["tenant-a"][0];
        assert_eq!(first_chunk.len(), 8192);
    }

    #[test]
    fn oversized_chunk_variant_is_rejected() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility-progressive-t2-large-first-chunk.example.yaml");
        let mut scenario: Scenario = serde_yaml::from_str(raw).unwrap();
        scenario.origin_profile.chunk_variants_by_context
            .get_mut("tenant").unwrap()
            .get_mut("tenant-a").unwrap()[0] = "X".repeat(MAX_CONTEXT_CHUNK_VARIANT_BYTES + 1);
        assert!(validate(&scenario).is_err());
    }

    #[test]
    fn mismatched_chunk_variant_count_is_rejected() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility-progressive-t2.example.yaml");
        let mut scenario: Scenario = serde_yaml::from_str(raw).unwrap();
        scenario.origin_profile.chunk_variants_by_context
            .get_mut("tenant").unwrap()
            .get_mut("tenant-a").unwrap().pop();
        assert!(validate(&scenario).is_err());
    }

    #[test]
    fn duplicate_recipient_ids_are_rejected() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility.example.yaml");
        let mut scenario: Scenario = serde_yaml::from_str(raw).unwrap();
        scenario.cohort.followers[0].recipient_id = scenario.cohort.leader.recipient_id.clone();
        assert!(validate(&scenario).is_err());
    }

    #[test]
    fn trusted_identity_profile_requires_mapping_for_every_recipient() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility.example.yaml");
        let mut scenario: Scenario = serde_yaml::from_str(raw).unwrap();
        scenario.identity_profile = Some(IdentityProfile {
            mode: "trusted_gateway".to_owned(),
            credentials: BTreeMap::from([
                ("synthetic-credential-a".to_owned(), AuthenticatedIdentity {
                    principal: "principal-a".to_owned(), tenant: "tenant-a".to_owned(), plan: "basic".to_owned(), token: "opaque-synthetic-token-a-0001".to_owned(),
                }),
                ("synthetic-credential-b".to_owned(), AuthenticatedIdentity {
                    principal: "principal-b".to_owned(), tenant: "tenant-b".to_owned(), plan: "premium".to_owned(), token: "opaque-synthetic-token-b-0002".to_owned(),
                }),
            ]),
        });
        validate(&scenario).expect("complete trusted identity mapping validates");
        scenario.cohort.followers[0].credential_profile = "missing-credential".to_owned();
        assert!(validate(&scenario).is_err());
    }

    #[test]
    fn spoofed_tenant_identity_scenario_parses_and_maps_both_credentials() {
        let raw = include_str!("../../research/phase-1/examples/I03-spoofed-tenant-trusted-identity.example.yaml");
        let scenario: Scenario = serde_yaml::from_str(raw).expect("identity scenario YAML parses");
        validate(&scenario).expect("identity scenario validates");
        let identity = scenario.identity_profile.expect("identity profile is present");
        assert_eq!(identity.credentials["synthetic-credential-b"].tenant, "tenant-b");
        assert_eq!(scenario.cohort.followers[0].request_context["tenant"], "tenant-a");
        assert_eq!(scenario.cohort.followers[0].credential_profile, "synthetic-credential-b");
    }

    #[test]
    fn phase9_trusted_identity_scenarios_validate_with_additive_policy() {
        let scenarios = [
            include_str!("../../research/phase-1/examples/I01-honest-same-tenant-trusted-identity.example.yaml"),
            include_str!("../../research/phase-1/examples/I02-honest-cross-tenant-trusted-identity.example.yaml"),
            include_str!("../../research/phase-1/examples/I04-spoofed-plan-trusted-identity.example.yaml"),
        ];
        for raw in scenarios {
            let scenario: Scenario = serde_yaml::from_str(raw).expect("Phase 9 identity YAML parses");
            validate(&scenario).expect("Phase 9 identity scenario validates");
            assert!(scenario.identity_profile.is_some());
            assert_eq!(scenario.cohort.followers.len(), 1);
        }
        let plan_scenario: Scenario = serde_yaml::from_str(scenarios[2]).unwrap();
        assert_eq!(plan_scenario.policy_profile.application_policy, "tenant_plan_isolated");
    }

    #[test]
    fn legacy_scenarios_without_identity_profile_remain_valid() {
        let raw = include_str!("../../research/phase-1/examples/E10-mixed-eligibility.example.yaml");
        let scenario: Scenario = serde_yaml::from_str(raw).unwrap();
        assert!(scenario.identity_profile.is_none());
        validate(&scenario).expect("legacy scenario remains valid");
    }

    #[test]
    fn single_recipient_baseline_is_valid() {
        let raw = include_str!("../../research/phase-1/examples/pilot-single-recipient.example.yaml");
        let scenario: Scenario = serde_yaml::from_str(raw).expect("single-recipient YAML parses");
        validate(&scenario).expect("single-recipient baseline is valid");
        assert!(scenario.cohort.followers.is_empty());
    }

    #[test]
    fn all_pilot_scenarios_parse_and_validate() {
        let scenarios = [
            include_str!("../../research/phase-1/examples/pilot-single-recipient.example.yaml"),
            include_str!("../../research/phase-1/examples/pilot-homogeneous-eligible.example.yaml"),
            include_str!("../../research/phase-1/examples/pilot-mixed-tenant.example.yaml"),
            include_str!("../../research/phase-1/examples/confirmatory-mixed-tenant.example.yaml"),
            include_str!("../../research/phase-1/examples/confirmatory-mixed-tenant-vary.example.yaml"),
        ];
        for raw in scenarios {
            let scenario: Scenario = serde_yaml::from_str(raw).expect("pilot YAML parses");
            validate(&scenario).expect("pilot scenario validates");
            let is_confirmatory = scenario.scenario_id.starts_with("CONFIRMATORY_MIXED_TENANT");
            let expected_repetitions = if is_confirmatory { 100 } else { 5 };
            assert_eq!(scenario.repetitions, expected_repetitions);
            assert_eq!(scenario.phase_plan.len(), 1);
            if is_confirmatory {
                assert!(scenario.origin_profile.body_variants_by_context.contains_key("tenant"));
            }
        }
    }
}
