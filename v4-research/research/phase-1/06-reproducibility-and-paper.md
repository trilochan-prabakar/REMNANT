# REMNANT V4 Research — Reproducibility and Paper Plan

## Reproducibility
Every result traces to scenario/schema version, trial/seed, proxy/version/image digest/config hash, origin and runner builds, environment metadata, raw JSONL, recipient results and SHA-256 manifest. Pin images; never use floating latest tags in formal experiments. For source builds record commit, compiler, flags and artifact digest.

## Trial isolation
Use fresh cache namespace/unique path per trial; reset proxy/origin; synthetic principals, tenants, credentials and canaries; unique request IDs; actual arrival/response observations; deterministic bodies per scenario/seed; raw events stored before analysis; preserve every failure and inconclusive trial.

## Cross-proxy fairness
Use equivalent logical scenarios, not identical directives. Document native mapping and limitations. Use same origin profiles, recipient contexts and oracle. Run one proxy at a time by default. Do not treat NGINX cache-lock waiters and Trickster progressive followers as identical mechanisms.

## Statistical reporting
Report planned/valid/invalid/inconclusive counts, recipient outcomes, evidence grades, origin request distributions, latency median/IQR/p95 where supported, confidence intervals and exact configuration/artifact hashes.

Pilot: at least 5 trials per primary configuration. Initial baseline: 30 independent trials per primary matrix cell. Thirty zero-failure trials do not establish absence. If a failure occurs, predeclare a confirmation campaign (target 100 trials or justified sample size). Use Wilson/exact binomial intervals for proportions; median/IQR and suitable bootstrap intervals for latency. Randomize execution order where practical and record seeds.

## Laptop resource plan
Known: Intel i7 laptop, integrated graphics, Windows and WSL2. Exact RAM/storage/Docker capacity not verified.
- 8 GB RAM: constrained, one proxy at a time, low concurrency, no dashboards/tracing stack.
- 16 GB: recommended working target; 6–8 GB WSL allocation where host load permits.
- 32 GB: optional parallel work; sequential proxy runs remain preferable for fair comparisons.
- Plan 20–30 GB free disk; 10 GB constrained minimum if avoiding source builds/dashboards.
- Start at 5–10 concurrent clients; increase after measuring CPU/RSS and schedule stability.
- No dedicated GPU required.
These are planning budgets, not vendor minimums.

## AI/ML
AI is optional outside the correctness oracle. It may propose scenarios or cluster failures; formal runs use frozen human-reviewed scenarios. Record model/provider/version, prompt, output, review and corpus hash. Do not send secrets/real traffic to external services. Disclose AI assistance according to venue policy.

## Paper
**Title:** Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.

Sections: Abstract; Introduction; Related Work; RQs/Hypotheses; Architecture; Methodology; Setup; Results; Discussion; Limitations/Threats; Conclusion; Reproducibility/Artifacts.

Engineering alignment: Phase 1 research freeze; Phases 2–4 origin/scheduler/oracle/evidence; Phases 5–6 proxy evaluation; Phases 7–8 fault injection/regression/performance; Phase 9 AI-assisted exploration if valuable; Phase 10 manuscript, artifact package and targeted literature update.

Threats: construct (cache storage vs in-flight sharing), internal timing, external validity, missing internal attachment logs, configuration errors, finite samples, instrumentation effects and AI-generated scenario validity. Authorship reflects actual intellectual and engineering contributions. Prepare the paper regardless of acceptance; select venue after results.
