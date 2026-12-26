use crate::scenario::{AuthenticatedIdentity, Phase, Recipient, Scenario};
use anyhow::{anyhow, bail, Context, Result};
use chrono::{DateTime, Utc};
use futures_util::StreamExt;
use reqwest::{Client, Method};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File, OpenOptions},
    io::Write,
    path::Path,
    sync::{atomic::{AtomicU64, Ordering}, Arc, Mutex},
    time::{Duration, Instant},
};
use tokio::{sync::oneshot, task::JoinHandle, time::timeout};
use uuid::Uuid;

#[derive(Clone)]
struct EventLog {
    file: Arc<Mutex<File>>,
    sequence: Arc<AtomicU64>,
    started: Instant,
    experiment_id: String,
    trial_id: String,
    scenario_id: String,
}

#[derive(Serialize)]
struct EventEnvelope {
    schema_version: &'static str,
    event_id: String,
    experiment_id: String,
    trial_id: String,
    scenario_id: String,
    component: &'static str,
    event_type: String,
    sequence: u64,
    occurred_at_utc: DateTime<Utc>,
    monotonic_ns: u64,
    clock_domain: &'static str,
    request_id: Option<String>,
    recipient_id: Option<String>,
    flight_id: Option<String>,
    proxy_id: Option<String>,
    evidence: Evidence,
    payload: Value,
}

#[derive(Serialize)]
struct Evidence { grade: &'static str, source: &'static str, correlation_keys: Vec<String> }

impl EventLog {
    fn new(path: &Path, experiment_id: String, trial_id: String, scenario_id: String) -> Result<Self> {
        let file = OpenOptions::new().create(true).append(true).open(path)
            .with_context(|| format!("open event log {}", path.display()))?;
        Ok(Self { file: Arc::new(Mutex::new(file)), sequence: Arc::new(AtomicU64::new(0)),
            started: Instant::now(), experiment_id, trial_id, scenario_id })
    }

    fn emit(&self, event_type: &str, recipient_id: Option<&str>, request_id: Option<&str>, payload: Value) -> Result<()> {
        let mut file = self.file.lock().map_err(|_| anyhow!("event log mutex poisoned"))?;
        let seq = self.sequence.fetch_add(1, Ordering::SeqCst) + 1;
        let event = EventEnvelope {
            schema_version: "1.0.0",
            event_id: Uuid::new_v4().to_string(),
            experiment_id: self.experiment_id.clone(),
            trial_id: self.trial_id.clone(),
            scenario_id: self.scenario_id.clone(),
            component: "runner-rust",
            event_type: event_type.to_owned(),
            sequence: seq,
            occurred_at_utc: Utc::now(),
            monotonic_ns: self.started.elapsed().as_nanos().min(u64::MAX as u128) as u64,
            clock_domain: "runner-rust-process",
            request_id: request_id.map(str::to_owned),
            recipient_id: recipient_id.map(str::to_owned),
            flight_id: None,
            proxy_id: None,
            evidence: Evidence {
                // Runner observations describe client-side events, not proxy-internal attachment.
                grade: "U",
                source: "runner-rust-client-observation-no-attachment-visibility",
                correlation_keys: vec![
                    "experiment_id".to_owned(),
                    "trial_id".to_owned(),
                    "recipient_id".to_owned(),
                    "request_id".to_owned(),
                ],
            },
            payload,
        };
        serde_json::to_writer(&mut *file, &event)?;
        file.write_all(b"\n")?;
        file.flush()?;
        Ok(())
    }
}

#[derive(Serialize)]
struct RecipientResult {
    recipient_id: String,
    phase: String,
    repetition: u32,
    status: Option<u16>,
    response_headers: BTreeMap<String, String>,
    body_bytes: u64,
    body_sha256: String,
    origin_request_id: Option<String>,
    elapsed_ms: u128,
    first_chunk_ms: Option<u128>,
    error: Option<String>,
}

#[derive(Serialize)]
pub struct RunSummary {
    schema_version: &'static str,
    scenario_id: String,
    proxy_profile: String,
    repetitions_requested: u32,
    phases_requested: Vec<String>,
    recipient_results: Vec<RecipientResult>,
    output_directory: String,
}

#[derive(Deserialize)]
struct OriginEvents { events: Vec<OriginEvent> }
#[derive(Deserialize)]
struct OriginEvent {
    event_type: String,
    experiment_id: String,
}

#[derive(Serialize)]
struct OriginConfig<'a> {
    experiment_id: &'a str,
    trial_id: &'a str,
    scenario_id: &'a str,
    status: u16,
    headers: &'a BTreeMap<String, String>,
    chunks: Vec<String>,
    body_variants_by_header: BTreeMap<String, BTreeMap<String, String>>,
    chunk_variants_by_header: BTreeMap<String, BTreeMap<String, Vec<String>>>,
    hold_headers: bool,
    hold_body: bool,
    gate_after_first_chunk: bool,
}

#[derive(Serialize)]
struct IdentityRegistration<'a> {
    experiment_id: &'a str,
    credentials: &'a BTreeMap<String, AuthenticatedIdentity>,
}

pub async fn execute(
    scenario: Scenario,
    proxy_url: &str,
    control_url: &str,
    token: Option<&str>,
    output_dir: &Path,
    max_concurrency: usize,
) -> Result<RunSummary> {
    let client = Client::builder()
        .connect_timeout(Duration::from_secs(5))
        .pool_max_idle_per_host(max_concurrency)
        .build()?;
    let proxy_url = proxy_url.trim_end_matches('/');
    let control_url = control_url.trim_end_matches('/');
    let mut all_results = Vec::new();

    for repetition in 1..=scenario.repetitions {
        for phase in &scenario.phase_plan {
            let trial_id = format!("trial-{:04}-{}", repetition, phase.as_str());
            let experiment_id = format!("exp-{}", Uuid::new_v4().simple());
            let event_path = output_dir.join(format!("{}-{}.jsonl", trial_id, phase.as_str()));
            let events = EventLog::new(&event_path, experiment_id.clone(), trial_id.clone(), scenario.scenario_id.clone())?;
            events.emit("trial_started", None, None, json!({"phase":phase.as_str(),"repetition":repetition,"proxy_profile":scenario.proxy_profile}))?;

            if let Some(identity) = &scenario.identity_profile {
                let registration = IdentityRegistration {
                    experiment_id: &experiment_id,
                    credentials: &identity.credentials,
                };
                control_post(&client, control_url, token, "/v1/control/identities", Some(&registration))
                    .await
                    .context("register trusted synthetic identities")?;
                events.emit(
                    "trusted_identity_mapping_registered",
                    None,
                    None,
                    json!({"mode":identity.mode,"credential_profiles":identity.credentials.len()}),
                )?;
            }

            let chunks = build_chunks(&scenario);
            let origin_config = OriginConfig {
                experiment_id: &experiment_id, trial_id: &trial_id, scenario_id: &scenario.scenario_id,
                status: scenario.origin_profile.status, headers: &scenario.origin_profile.headers, chunks,
                body_variants_by_header: scenario.origin_profile.body_variants_by_context.iter().map(|(key, variants)| (
                    format!("X-Remnant-Context-{}", safe_header_suffix(key)),
                    variants.iter().map(|(value, variant)| (value.clone(), format!("REMNANT-V5:{}:{}\n", scenario.scenario_id, variant))).collect()
                )).collect(),
                chunk_variants_by_header: scenario.origin_profile.chunk_variants_by_context.iter().map(|(key, variants)| (
                    format!("X-Remnant-Context-{}", safe_header_suffix(key)),
                    variants.iter().map(|(value, chunks)| (
                        value.clone(),
                        chunks.iter().enumerate().map(|(index, variant)| format!(
                            "REMNANT-V5:{}:{}:{}\n",
                            scenario.scenario_id,
                            scenario.origin_profile.chunks[index].chunk_id,
                            variant
                        )).collect()
                    )).collect()
                )).collect(),
                hold_headers: matches!(phase, Phase::T0),
                hold_body: matches!(phase, Phase::T1),
                gate_after_first_chunk: matches!(phase, Phase::T2),
            };
            control_post(&client, control_url, token, "/v1/control/experiments", Some(&origin_config)).await
                .context("create controlled origin experiment")?;

            let mut recipients = Vec::with_capacity(1 + scenario.cohort.followers.len());
            recipients.push(scenario.cohort.leader.clone());
            recipients.extend(scenario.cohort.followers.clone());
            if let Some(identity) = &scenario.identity_profile {
                for recipient in &mut recipients {
                    let mapped = identity.credentials.get(&recipient.credential_profile)
                        .context("recipient credential mapping disappeared after validation")?;
                    recipient.credential_token = Some(mapped.token.clone());
                }
            }
            anyhow::ensure!(recipients.len() <= max_concurrency, "cohort size {} exceeds max-concurrency {}", recipients.len(), max_concurrency);

            let (header_tx, header_rx) = oneshot::channel();
            let (first_tx, first_rx) = oneshot::channel();
            let (started_tx, started_rx) = oneshot::channel();
            let leader = recipients[0].clone();
            let leader_id = leader.recipient_id.clone();
            let phase_label = phase.as_str().to_owned();
            let leader_url = response_url(proxy_url, &experiment_id);
            let leader_client = client.clone();
            let leader_events = events.clone();
            let completion_ms = scenario.timeouts_ms.response_completion;
            let leader_context = RequestContext {
                client: leader_client,
                url: leader_url,
                recipient: leader,
                phase: phase_label,
                repetition,
                events: leader_events,
                completion_ms,
            };
            let leader_task = tokio::spawn(async move {
                capture_request(leader_context, started_tx, Some(header_tx), Some(first_tx)).await
            });

            if let Err(error) = wait_signal(started_rx, scenario.timeouts_ms.follower_observation, "leader dispatch").await {
                return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
            }
            if let Err(error) = wait_origin_event(&client, control_url, token, &experiment_id, "origin_request_received", scenario.timeouts_ms.origin_gate).await {
                return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
            }

            match phase {
                Phase::T0 => {
                    let (follower_tasks, follower_started) = spawn_followers(FollowerLaunch {
                        client: &client,
                        proxy_url,
                        experiment_id: &experiment_id,
                        recipients: &recipients[1..],
                        phase: phase.as_str(),
                        repetition,
                        events: &events,
                        completion_ms,
                    });
                    wait_all_started(follower_started, scenario.timeouts_ms.follower_observation).await?;
                    release(&client, control_url, token, &experiment_id, "release-headers").await?;
                    events.emit("phase_transition", None, None, json!({"phase":"T0","action":"headers_released"}))?;
                    let leader_result = await_task(leader_task, completion_ms).await?;
                    let follower_results = collect_tasks(follower_tasks, completion_ms).await;
                    all_results.push(leader_result);
                    all_results.extend(follower_results);
                }
                Phase::T1 => {
                    if let Err(error) = wait_origin_event(&client, control_url, token, &experiment_id, "origin_headers_flushed", scenario.timeouts_ms.origin_gate).await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    let header_info = match wait_signal(header_rx, scenario.timeouts_ms.follower_observation, "leader client response headers before T1 followers").await {
                        Ok(value) => value,
                        Err(error) => return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await,
                    };
                    events.emit("leader_headers_observed", Some(&leader_id), None, json!({"status":header_info.status}))?;
                    events.emit("t1_client_header_barrier_observed", Some(&leader_id), None, json!({
                        "barrier":"response_headers_observed",
                        "origin_headers_flushed":true,
                        "body_held":true,
                        "client_header_visibility_required":true,
                        "status":header_info.status
                    }))?;
                    let (follower_tasks, follower_started, follower_headers) = spawn_followers_with_headers(FollowerLaunch {
                        client: &client,
                        proxy_url,
                        experiment_id: &experiment_id,
                        recipients: &recipients[1..],
                        phase: phase.as_str(),
                        repetition,
                        events: &events,
                        completion_ms,
                    });
                    if let Err(error) = wait_all_started(follower_started, scenario.timeouts_ms.follower_observation).await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    if let Err(error) = wait_all_headers(follower_headers, scenario.timeouts_ms.follower_observation, "follower response headers before T1 body release").await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    events.emit("t1_follower_headers_observed", None, None, json!({"follower_count":recipients.len()-1,"body_still_held":true}))?;
                    if let Err(error) = release(&client, control_url, token, &experiment_id, "release-body").await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    events.emit("phase_transition", None, None, json!({"phase":"T1","action":"body_released"}))?;
                    let leader_result = await_task(leader_task, completion_ms).await?;
                    let follower_results = collect_tasks(follower_tasks, completion_ms).await;
                    all_results.push(leader_result);
                    all_results.extend(follower_results);
                }
                Phase::T2 => {
                    if let Err(error) = wait_origin_event(&client, control_url, token, &experiment_id, "origin_chunk_sent", scenario.timeouts_ms.origin_gate).await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    let header_info = match wait_signal(header_rx, scenario.timeouts_ms.follower_observation, "leader client response headers before T2 followers").await {
                        Ok(value) => value,
                        Err(error) => return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await,
                    };
                    events.emit("leader_headers_observed", Some(&leader_id), None, json!({"status":header_info.status}))?;
                    events.emit("t2_first_chunk_barrier_wait_entered", Some(&leader_id), None, json!({
                        "barrier":"leader_first_client_body_chunk",
                        "timeout_ms":scenario.timeouts_ms.follower_observation,
                        "leader_response_headers_observed":true,
                        "origin_first_chunk_event_observed":true
                    }))?;
                    let first_info = match wait_signal(first_rx, scenario.timeouts_ms.follower_observation, "leader client first body chunk before T2 followers").await {
                        Ok(value) => value,
                        Err(error) => return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await,
                    };
                    events.emit("leader_first_chunk_observed", Some(&leader_id), None, json!({"bytes":first_info.bytes}))?;
                    events.emit("t2_client_first_chunk_barrier_observed", Some(&leader_id), None, json!({
                        "barrier":"response_chunk_observed",
                        "origin_first_chunk_sent":true,
                        "later_chunks_held":true,
                        "client_first_chunk_visibility_required":true,
                        "bytes":first_info.bytes
                    }))?;
                    let (follower_tasks, follower_started, follower_headers) = spawn_followers_with_headers(FollowerLaunch {
                        client: &client,
                        proxy_url,
                        experiment_id: &experiment_id,
                        recipients: &recipients[1..],
                        phase: phase.as_str(),
                        repetition,
                        events: &events,
                        completion_ms,
                    });
                    if let Err(error) = wait_all_started(follower_started, scenario.timeouts_ms.follower_observation).await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    if let Err(error) = wait_all_headers(follower_headers, scenario.timeouts_ms.follower_observation, "follower response headers before T2 later-chunk release").await {
                        return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                    }
                    events.emit("t2_follower_headers_observed", None, None, json!({"follower_count":recipients.len()-1,"later_chunks_still_held":true}))?;
                    let later_chunks = scenario.origin_profile.chunks.len().saturating_sub(1);
                    for _ in 0..later_chunks {
                        if let Err(error) = release(&client, control_url, token, &experiment_id, "release-chunk").await {
                            return fail_trial(TrialFailure { client: &client, base: control_url, token, experiment_id: &experiment_id, output_dir, trial_id: &trial_id, phase: phase.as_str(), events: &events }, error).await;
                        }
                    }
                    events.emit("phase_transition", None, None, json!({"phase":"T2","action":"later_chunks_released","release_count":later_chunks}))?;
                    let leader_result = await_task(leader_task, completion_ms).await?;
                    let follower_results = collect_tasks(follower_tasks, completion_ms).await;
                    all_results.push(leader_result);
                    all_results.extend(follower_results);
                }
            }

            let origin_event_path = output_dir.join(format!("origin-{}-{}.jsonl", trial_id, phase.as_str()));
            let origin_event_count = persist_origin_events(
                &client, control_url, token, &experiment_id, &origin_event_path,
            ).await?;
            events.emit("origin_events_persisted", None, None, json!({
                "count":origin_event_count,
                "file":origin_event_path.file_name().and_then(|v|v.to_str()).unwrap_or("origin-events.jsonl")
            }))?;
            let _ = control_delete(&client, control_url, token, &format!("/v1/control/experiments/{}/delete", experiment_id)).await;
            events.emit("trial_finished", None, None, json!({"phase":phase.as_str(),"repetition":repetition}))?;
        }
    }

    let summary = RunSummary {
        schema_version: "1.0.0", scenario_id: scenario.scenario_id.clone(),
        proxy_profile: scenario.proxy_profile.clone(), repetitions_requested: scenario.repetitions,
        phases_requested: scenario.phase_plan.iter().map(|p|p.as_str().to_owned()).collect(),
        recipient_results: all_results, output_directory: output_dir.display().to_string(),
    };
    let result_path = output_dir.join("recipient-results.json");
    fs::write(&result_path, serde_json::to_vec_pretty(&summary)?)?;
    let manifest = json!({
        "schema_version":"1.0.0",
        "scenario_id":scenario.scenario_id,
        "proxy_profile":scenario.proxy_profile,
        "seed":scenario.seed,
        "policy_profile": {"shared_cache":scenario.policy_profile.shared_cache,"protocol_baseline":scenario.policy_profile.protocol_baseline,"application_policy":scenario.policy_profile.application_policy},
        "scenario_notes":scenario.notes,
        "results_file":"recipient-results.json",
        "event_files": list_event_files(output_dir)?,
        "note":"Event files and scenario snapshot are primary evidence; this manifest is a convenience index."
    });
    fs::write(output_dir.join("run-manifest.json"), serde_json::to_vec_pretty(&manifest)?)?;
    Ok(summary)
}

#[derive(Deserialize)]
struct HeaderInfo { status: u16, #[allow(dead_code)] headers: BTreeMap<String,String> }
#[derive(Deserialize)]
struct FirstChunkInfo { bytes: usize }

fn build_chunks(s: &Scenario) -> Vec<String> {
    if s.origin_profile.chunks.is_empty() {
        vec![format!("REMNANT-V5:{}:{}\n", s.scenario_id, s.origin_profile.body_variant)]
    } else {
        s.origin_profile.chunks.iter().map(|c| format!("REMNANT-V5:{}:{}:{}\n", s.scenario_id, c.chunk_id, c.body_variant)).collect()
    }
}

fn response_url(base: &str, experiment_id: &str) -> String {
    format!("{}/v1/response?experiment_id={}", base, experiment_id)
}

async fn control_post<T: Serialize + ?Sized>(
    client: &Client, base: &str, token: Option<&str>, path: &str, body: Option<&T>,
) -> Result<Value> {
    let mut req = client.post(format!("{}{}", base, path));
    if let Some(t) = token { req = req.header("X-Remnant-Control-Token", t); }
    if let Some(b) = body { req = req.json(b); }
    let response = req.send().await.with_context(|| format!("control request {}", path))?;
    let status = response.status();
    let payload: Value = response.json().await.unwrap_or(Value::Null);
    if !status.is_success() { bail!("origin control {} returned {}: {}", path, status, payload); }
    Ok(payload)
}

async fn persist_origin_events(
    client: &Client,
    base: &str,
    token: Option<&str>,
    experiment_id: &str,
    path: &Path,
) -> Result<usize> {
    let mut request = client.get(format!("{}/v1/control/events?after=0&limit=5000", base));
    if let Some(value) = token {
        request = request.header("X-Remnant-Control-Token", value);
    }
    let payload: Value = request.send().await?.error_for_status()?.json().await?;
    let origin_events = payload.get("events").and_then(Value::as_array)
        .context("origin event endpoint returned no events array")?;
    let mut file = OpenOptions::new().create(true).append(true).open(path)?;
    let mut count = 0;
    for event in origin_events {
        if event.get("experiment_id").and_then(Value::as_str) == Some(experiment_id) {
            serde_json::to_writer(&mut file, event)?;
            file.write_all(b"\n")?;
            count += 1;
        }
    }
    file.flush()?;
    Ok(count)
}

async fn control_delete(client: &Client, base: &str, token: Option<&str>, path: &str) -> Result<()> {
    let mut request = client.delete(format!("{}{}", base, path));
    if let Some(value) = token { request = request.header("X-Remnant-Control-Token", value); }
    request.send().await?.error_for_status()?;
    Ok(())
}

async fn release(client: &Client, base: &str, token: Option<&str>, experiment_id: &str, action: &str) -> Result<()> {
    control_post::<Value>(client, base, token, &format!("/v1/control/experiments/{}/{}", experiment_id, action), None).await?;
    Ok(())
}

struct TrialFailure<'a> {
    client: &'a Client,
    base: &'a str,
    token: Option<&'a str>,
    experiment_id: &'a str,
    output_dir: &'a Path,
    trial_id: &'a str,
    phase: &'a str,
    events: &'a EventLog,
}

async fn fail_trial<T>(context: TrialFailure<'_>, cause: anyhow::Error) -> Result<T> {
    let TrialFailure { client, base, token, experiment_id, output_dir, trial_id, phase, events } = context;
    let reason = cause.to_string();
    let _ = events.emit("schedule_observation_failed", None, None, json!({
        "phase": phase,
        "reason": reason,
        "trial_results_counted": 0,
    }));

    let abort_path = format!("/v1/control/experiments/{}/abort", experiment_id);
    let abort_error = control_post::<Value>(client, base, token, &abort_path, None)
        .await.err().map(|error| error.to_string());

    let origin_event_path = output_dir.join(format!("origin-{}-{}.jsonl", trial_id, phase));
    let persisted = persist_origin_events(client, base, token, experiment_id, &origin_event_path).await;
    let persisted_count = persisted.as_ref().ok().copied();
    let persist_error = persisted.err().map(|error| error.to_string());

    let delete_path = format!("/v1/control/experiments/{}/delete", experiment_id);
    let delete_error = control_delete(client, base, token, &delete_path)
        .await.err().map(|error| error.to_string());

    let _ = events.emit("failure_cleanup_completed", None, None, json!({
        "phase": phase,
        "origin_event_count": persisted_count,
        "origin_event_file": origin_event_path.file_name().and_then(|value| value.to_str()),
        "abort_error": abort_error,
        "persist_error": persist_error,
        "delete_error": delete_error,
    }));
    let _ = events.emit("trial_aborted", None, None, json!({
        "phase": phase,
        "reason": reason,
    }));

    Err(cause)
}

async fn wait_origin_event(client: &Client, base: &str, token: Option<&str>, experiment_id: &str, event_type: &str, timeout_ms: u64) -> Result<()> {
    let deadline = Duration::from_millis(timeout_ms);
    timeout(deadline, async {
        loop {
            let mut req = client.get(format!("{}/v1/control/events?after=0&limit=5000", base));
            if let Some(t) = token { req = req.header("X-Remnant-Control-Token", t); }
            let events: OriginEvents = req.send().await?.error_for_status()?.json().await?;
            if events.events.iter().any(|e| e.experiment_id == experiment_id && e.event_type == event_type) { return Ok::<(), anyhow::Error>(()); }
            tokio::time::sleep(Duration::from_millis(10)).await;
        }
    }).await.context("timed out waiting for origin arrival event")??;
    Ok(())
}

async fn wait_signal<T>(rx: oneshot::Receiver<T>, timeout_ms: u64, label: &str) -> Result<T> {
    timeout(Duration::from_millis(timeout_ms), rx).await
        .with_context(|| format!("timed out waiting for {}", label))?
        .map_err(|_| anyhow!("{} channel closed", label))
}

struct FollowerLaunch<'a> {
    client: &'a Client,
    proxy_url: &'a str,
    experiment_id: &'a str,
    recipients: &'a [Recipient],
    phase: &'a str,
    repetition: u32,
    events: &'a EventLog,
    completion_ms: u64,
}

struct RequestContext {
    client: Client,
    url: String,
    recipient: Recipient,
    phase: String,
    repetition: u32,
    events: EventLog,
    completion_ms: u64,
}

fn spawn_followers(launch: FollowerLaunch<'_>) -> (Vec<JoinHandle<Result<RecipientResult>>>, Vec<oneshot::Receiver<()>>) {
    let mut tasks = Vec::new();
    let mut signals = Vec::new();
    for recipient in launch.recipients {
        let (started_tx, started_rx) = oneshot::channel();
        signals.push(started_rx);
        let context = RequestContext {
            client: launch.client.clone(),
            url: response_url(launch.proxy_url, launch.experiment_id),
            recipient: recipient.clone(),
            phase: launch.phase.to_owned(),
            repetition: launch.repetition,
            events: launch.events.clone(),
            completion_ms: launch.completion_ms,
        };
        tasks.push(tokio::spawn(capture_request(context, started_tx, None, None)));
    }
    (tasks, signals)
}

type FollowersWithHeaders = (
    Vec<JoinHandle<Result<RecipientResult>>>,
    Vec<oneshot::Receiver<()>>,
    Vec<oneshot::Receiver<HeaderInfo>>,
);

fn spawn_followers_with_headers(launch: FollowerLaunch<'_>) -> FollowersWithHeaders {
    let mut tasks = Vec::new();
    let mut started_signals = Vec::new();
    let mut header_signals = Vec::new();
    for recipient in launch.recipients {
        let (started_tx, started_rx) = oneshot::channel();
        let (headers_tx, headers_rx) = oneshot::channel();
        started_signals.push(started_rx);
        header_signals.push(headers_rx);
        let context = RequestContext {
            client: launch.client.clone(),
            url: response_url(launch.proxy_url, launch.experiment_id),
            recipient: recipient.clone(),
            phase: launch.phase.to_owned(),
            repetition: launch.repetition,
            events: launch.events.clone(),
            completion_ms: launch.completion_ms,
        };
        tasks.push(tokio::spawn(capture_request(context, started_tx, Some(headers_tx), None)));
    }
    (tasks, started_signals, header_signals)
}

async fn wait_all_started(signals: Vec<oneshot::Receiver<()>>, timeout_ms: u64) -> Result<()> {
    for signal in signals {
        wait_signal(signal, timeout_ms, "follower dispatch").await?;
    }
    Ok(())
}

async fn wait_all_headers(
    signals: Vec<oneshot::Receiver<HeaderInfo>>,
    timeout_ms: u64,
    label: &str,
) -> Result<Vec<HeaderInfo>> {
    let mut headers = Vec::with_capacity(signals.len());
    for signal in signals {
        headers.push(wait_signal(signal, timeout_ms, label).await?);
    }
    Ok(headers)
}

async fn capture_request(
    context: RequestContext,
    started: oneshot::Sender<()>,
    headers_tx: Option<oneshot::Sender<HeaderInfo>>,
    first_tx: Option<oneshot::Sender<FirstChunkInfo>>,
) -> Result<RecipientResult> {
    let RequestContext { client, url, recipient, phase, repetition, events, completion_ms } = context;
    let start = Instant::now();
    let request_id = Uuid::new_v4().to_string();
    let authorization = recipient.credential_token.as_ref()
        .map(|token| format!("Bearer {token}"))
        .unwrap_or_else(|| format!("Bearer remnant-synthetic-{}", recipient.credential_profile));
    let mut request = client.request(Method::GET, &url).timeout(Duration::from_millis(completion_ms))
        .header("X-Remnant-Recipient", &recipient.recipient_id)
        .header("X-Remnant-Request-ID", &request_id)
        .header("X-Remnant-Principal", &recipient.principal_label)
        .header("X-Remnant-Credential-Profile", &recipient.credential_profile)
        .header("Authorization", authorization);
    for (key,value) in &recipient.request_context {
        request = request.header(format!("X-Remnant-Context-{}", safe_header_suffix(key)), value);
    }
    for (key,value) in &recipient.vary_values {
        request = request.header(key, value);
    }
    let built_request = request.build()?;
    let _ = events.emit("request_dispatched", Some(&recipient.recipient_id), Some(&request_id),
        json!({"phase":phase,"repetition":repetition,"principal_label":recipient.principal_label}));
    let _ = started.send(());
    let response = match client.execute(built_request).await {
        Ok(r) => r,
        Err(e) => {
            let message = safe_error(&e);
            let _ = events.emit("request_failed", Some(&recipient.recipient_id), Some(&request_id), json!({"error":message}));
            return Ok(empty_result(recipient, phase, repetition, start, Some(message)));
        }
    };
    let status = response.status();
    let mut headers = BTreeMap::new();
    for (key,value) in response.headers() {
        if let Ok(v) = value.to_str() { headers.insert(key.to_string(), v.to_owned()); }
    }
    let origin_request_id = headers.get("x-remnant-origin-request").cloned();
    let _ = events.emit("response_headers_observed", Some(&recipient.recipient_id), Some(&request_id),
        json!({"status":status.as_u16(),"origin_request_id":origin_request_id}));
    if let Some(tx) = headers_tx { let _ = tx.send(HeaderInfo{status:status.as_u16(),headers:headers.clone()}); }
    let mut stream = response.bytes_stream();
    let mut body = Vec::new();
    let mut first_chunk_ms = None;
    let mut first_tx = first_tx;
    let mut stream_error = None;
    while let Some(item) = stream.next().await {
        match item {
            Ok(bytes) => {
                let is_first_chunk = first_chunk_ms.is_none();
                if is_first_chunk {
                    first_chunk_ms = Some(start.elapsed().as_millis());
                }
                if body.len().saturating_add(bytes.len()) > 8 * 1024 * 1024 { stream_error = Some("response exceeds 8 MiB runner capture limit".into()); break; }
                body.extend_from_slice(&bytes);
                let _ = events.emit("response_chunk_observed", Some(&recipient.recipient_id), Some(&request_id),
                    json!({"bytes":bytes.len(),"cumulative_bytes":body.len()}));
                if is_first_chunk {
                    if let Some(tx) = first_tx.take() { let _ = tx.send(FirstChunkInfo{bytes:bytes.len()}); }
                }
            }
            Err(e) => { stream_error = Some(safe_error(&e)); break; }
        }
    }
    let elapsed_ms = start.elapsed().as_millis();
    let mut hasher = Sha256::new(); hasher.update(&body); let digest = hex::encode(hasher.finalize());
    let error = stream_error;
    let _ = events.emit(if error.is_some() {"response_incomplete"} else {"response_completed"},
        Some(&recipient.recipient_id), Some(&request_id),
        json!({"status":status.as_u16(),"body_bytes":body.len(),"body_sha256":digest,"elapsed_ms":elapsed_ms,"error":error}));
    Ok(RecipientResult {
        recipient_id:recipient.recipient_id, phase, repetition, status:Some(status.as_u16()),
        response_headers:headers, body_bytes:body.len() as u64, body_sha256:digest,
        origin_request_id, elapsed_ms, first_chunk_ms, error,
    })
}

fn empty_result(recipient: Recipient, phase: String, repetition: u32, start: Instant, error: Option<String>) -> RecipientResult {
    RecipientResult {
        recipient_id:recipient.recipient_id, phase, repetition, status:None,
        response_headers:BTreeMap::new(), body_bytes:0,
        body_sha256:hex::encode(Sha256::digest([])), origin_request_id:None,
        elapsed_ms:start.elapsed().as_millis(), first_chunk_ms:None, error,
    }
}

async fn await_task(task: JoinHandle<Result<RecipientResult>>, timeout_ms: u64) -> Result<RecipientResult> {
    timeout(Duration::from_millis(timeout_ms), task).await
        .context("recipient task timed out")?
        .context("recipient task panicked")?
}

async fn collect_tasks(tasks: Vec<JoinHandle<Result<RecipientResult>>>, timeout_ms: u64) -> Vec<RecipientResult> {
    let mut results = Vec::new();
    for task in tasks {
        match await_task(task, timeout_ms).await {
            Ok(result) => results.push(result),
            Err(error) => results.push(RecipientResult {
                recipient_id:"unknown-task".into(), phase:"unknown".into(), repetition:0, status:None,
                response_headers:BTreeMap::new(), body_bytes:0, body_sha256:String::new(),
                origin_request_id:None, elapsed_ms:0, first_chunk_ms:None, error:Some(error.to_string()),
            }),
        }
    }
    results
}

fn safe_header_suffix(value: &str) -> String {
    let cleaned:String=value.chars().filter(|c|c.is_ascii_alphanumeric()||*c=='-').collect();
    if cleaned.is_empty() {"field".into()} else {cleaned}
}
fn safe_error(error: &reqwest::Error) -> String {
    if error.is_timeout() {"request timeout".into()}
    else if error.is_connect() {"connection error".into()}
    else if error.is_body() {"response body stream error".into()}
    else {"HTTP request error".into()}
}
fn list_event_files(path: &Path) -> Result<Vec<String>> {
    let mut files=Vec::new();
    for entry in fs::read_dir(path)? {
        let entry=entry?;
        if entry.path().extension().is_some_and(|ext|ext=="jsonl") {
            files.push(entry.file_name().to_string_lossy().to_string());
        }
    }
    files.sort();
    Ok(files)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn synthetic_body_is_deterministic() {
        let raw=include_str!("../../research/phase-1/examples/E10-mixed-eligibility.example.yaml");
        let s:Scenario=serde_yaml::from_str(raw).unwrap();
        let a=build_chunks(&s);
        let b=build_chunks(&s);
        assert_eq!(a,b);
        assert_eq!(a.len(),2);
        assert!(a[0].contains("tenant-a-part-1"));
    }

    #[test]
    fn response_url_keeps_experiment_scoped_path() {
        assert_eq!(response_url("http://127.0.0.1:8080","e1"),"http://127.0.0.1:8080/v1/response?experiment_id=e1");
    }

    #[test]
    fn runner_events_do_not_claim_proxy_attachment() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("events.jsonl");
        let log = EventLog::new(
            &path,
            "experiment-1".into(),
            "trial-0001-T0".into(),
            "SCENARIO_1".into(),
        ).unwrap();
        log.emit("request_dispatched", Some("recipient-1"), Some("request-1"), json!({})).unwrap();
        let raw = fs::read_to_string(path).unwrap();
        let event: Value = serde_json::from_str(raw.trim()).unwrap();
        assert_eq!(event["evidence"]["grade"], "U");
        assert_eq!(
            event["evidence"]["source"],
            "runner-rust-client-observation-no-attachment-visibility"
        );
        assert!(event["evidence"]["correlation_keys"].as_array().unwrap().contains(&json!("request_id")));
    }
}
