# REMNANT V5 — Phase 10 Evidence and Reproduction Index

**Prepared:** 2026-12-21  
**Purpose:** Single navigation point for the audited V5 evidence strata.  
**Important:** Do not pool results from different phases or workflows into one independent sample. Each artifact records a distinct experiment, configuration and source revision.

## 1. Evidence index

### Phase 5 — Initial proxy adapters

| Evidence | Workflow | Artifact | SHA-256 | Audited scope |
|---|---|---:|---|---|
| Pilot adapter matrix | [Pilot Campaign #48551784255](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784255) | 16408976947 | `a4c19605cc5e06650c982a5344d1a9cc47ddf324aab2a917eadce84e0ec27cb1` | 75 analysis reports; 3,775 valid recipient rows across five adapter configurations |
| Trickster PCF positive control | [PCF Instrumentation #48551784238](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238) | 16409770077 | `0ce7d9d9e5bddee4aaf21280ac2741e01fb62211af4cee8fc87ee5acc458e41f` | Five T2 trials; direct PCF AddClient registrations; registration is not complete-stream proof |
| Progressive schedule classification | [Progressive Validation #48551784141](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141) | 16408971597 | `951ae9afdf27f4fd81ffd88b6fe2f5e2e492b2770386436850cca774fc70e632` | 39 T1/T2 cells classified observational timeouts; zero counted trials |

### Phase 6 — Varnish and Apache Traffic Server

| Evidence | Workflow | Artifact | SHA-256 | Audited scope |
|---|---|---:|---|---|
| Advanced proxy research | [Phase 6 Campaign #38](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48575346297) | 16418922732 | `02386bc98035f7e8ce235f54f13428b47717896b17650c78f3cbff4da46ba0ff` | Varnish 9.1.0 and ATS 10.2.1 pilot/confirmatory controls, ATS open-read-retry, native logs and provenance |
| Later ATS native logging closeout | [Phase 6 Research #127](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48710407020) | 16486521016 | `5d0f6a249220f68beda696bfe8d5e2e1d1e05a98e9ba660c504fb4be644dd41e` | ATS raw transaction log/parser parity and runtime logging audit |

### Phase 7 — Cross-proxy E10, Varnish T1 and diagnostics

| Evidence | Workflow | Artifact | SHA-256 | Audited scope |
|---|---|---:|---|---|
| Cross-proxy E10 campaign | [Cross-Proxy E10 #48595994176](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994176) | 16427174010 | `8606efcc6c3b51b178d3216cf5127f6d25a5fad141f84848173230e5a5b6dcdd` | Eight valid five-trial E10 cells; 40 trials/120 recipient rows |
| Progressive validation | [Progressive Validation #48595994131](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994131) | 16428369183 | `dc5e59a444fe0f7612fdb13ca9b3f15a9da3d5dbebc4eb85dabf83116773b195` | Preserves NGINX/Trickster observational timeout classifications |
| Trickster PCF instrumentation | [PCF Instrumentation #48595994044](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994044) | 16427489206 | `b26330927b0cb4e432eb7b4a9fa8d467292ac1fcf793a258a9905b59ceca6da4` | Five homogeneous T2 trials; direct registration events at AddClient |
| Varnish T1 confirmatory | [Varnish T1 #48595969027](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595969027) | 16427283823 | `64745877b08cebe33d68e1bdf39b3e2409f9b159d9a0226b33ceb85bf356d5c0` | Four cells × 100 trials; baseline vs tenant-partitioned VCL |
| Cross-tenant differential rerun | [Pilot rerun #49508256462](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49508256462) | 17031615163 | `727611e0885cd1e055e144d85c57e6d6a708cc9e4e74a1e7c1241f581e1e7f8d` | 100 repetitions per condition across five proxy modes; configuration-specific no-Vary/Vary comparison |
| NGINX tenant-keyed control | [Pilot Campaign #49866770050](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49866770050) | 17031808481 | `5bdaafa6bc157e3fd190ec8431858277ae7901ce3bca2f4602bc48ce30cef12c` | Tenant added to explicit NGINX cache key; 100-repetition controls |
| NGINX tenant+plan control | [Pilot Campaign #49875052924](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49875052924) | 17037935956 | `76e6abd647c0fdb9d1afe66a3e42beca84d3744b9f58337ba4f7291b0e3e4e21` | Tenant+plan key pilot; 13 scenarios/155 rows; plan-key omission differential |

The Varnish T2 diagnostic history is maintained separately in [the Varnish T2 diagnostic report](../phase-7/varnish-t2-diagnostic-2026-12-11.md). Its partial and complete runs are not pooled into the eight-cell cross-proxy pilot or the four-cell T1 confirmatory experiment.

### Phase 8 — Trusted-identity pilot

| Evidence | Workflow | Artifact | SHA-256 | Audited scope |
|---|---|---:|---|---|
| Trusted-identity NGINX pilot | [Pilot Campaign #50655499870](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50655499870) | 17377349254 | `ab0c87eeffe05f1fd2f3d80f16c4bbcf9643a1848bcee6265e805a89ba647f23` | Five I03 spoofed-tenant repetitions and invalid-credential warm-cache control |

### Phase 9 — Trusted-identity pilot and confirmatory campaign

| Evidence | Workflow | Artifact | SHA-256 | Audited scope |
|---|---|---:|---|---|
| I01–I06 pilot | [Pilot Campaign #50666213481](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50666213481) | 17382831453 | `950199105ef0236b0eb2238e3054a9b61d17df7cf6c98e045aa33d02bcb514a2` | Five-repetition trusted-key matrix, I05 invalid control and I06 claim-keyed negative control |
| Trickster PCF positive control | [PCF Instrumentation #50666213437](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50666213437) | 17382263103 | `eb351d3b45016c664274f8b32c4246557e7411c05824ed35ad801d6aed586d53` | Five T2 trials; direct AddClient registrations before gate release |
| I01–I06 confirmatory campaign | [Phase 9 Confirmatory #50672412530](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50672412530) | 17384698440 | `e0e877ead17513604986848cb817743df7ccf542876081e7c39c51803d289867` | 30 repetitions per cell; 300 valid recipient rows across I01–I04/I06; 30 I05 warm-cache sequences |

The Phase 9 confirmatory archive contains 328 files and 4,188,944 uncompressed bytes. Its ZIP digest was independently recomputed and matched the GitHub artifact digest. The detailed audit is in [Phase 9 confirmatory execution and evidence audit](../phase-9/phase-9-confirmatory-execution-and-evidence-audit-2026-12-20.md).

## 2. Reproduction principles

1. **Use the recorded source revision.** Do not assume the current branch HEAD reproduces an older artifact. The artifact's provenance manifest is authoritative for its own source revision, scenario hash and runtime.
2. **Use the recorded adapter and image.** Preserve image digest, proxy configuration hash, Compose hash and runtime metadata. Do not replace pinned images with floating tags.
3. **Use synthetic data only.** Do not substitute real credentials, production tokens, customer data or third-party targets.
4. **Reset per trial.** Use the harness's clean cache namespace, experiment identifiers and origin/proxy reset procedures. Do not allow prior cache state to leak across repetitions.
5. **Run validation before campaigns.** Execute the Rust formatting/tests/Clippy and Python Ruff/pytest checks required by the workflow before the relevant adapter campaign.
6. **Preserve all outputs.** Keep raw runner/origin JSONL, scenario snapshots, manifests, recipient rows, analysis reports, logs and partial/invalid trial files.
7. **Re-run the frozen oracle.** Do not change oracle rules to obtain a desired classification. Any protocol, scenario, timing, image or acceptance-rule change requires a dated amendment before rerunning the affected confirmatory cell.
8. **Audit the artifact.** Verify ZIP digest, inspect raw and summarized records, check exact denominators, validate provenance and perform the bounded sanitization scan before accepting a result.
9. **Separate evidence from workflow status.** A passing workflow may mean an unsupported schedule was safely classified and archived. Report that cell as unsupported/timeout, not as a correctness pass.
10. **Keep cohorts as the statistical unit.** Do not treat leader/follower rows within one trial as independent samples.

## 3. Suggested clean-checkout validation sequence

From the repository root, use the exact commands encoded in the relevant workflow files. The following commands are the common language-level checks; adapter campaign scripts and Compose commands are workflow-specific.

### Rust runner

```bash
cd v5/runner-rust
cargo fmt --all
cargo test --all
cargo clippy --all-targets --all-features -- -D warnings
cd ../..
```

### Python analysis

```bash
cd v5/analysis-python
python -m pip install -e '.[dev]'
ruff check .
pytest -q
cd ../..
```

### Go origin

Use the Go Origin workflow and its pinned Go version. Run race-enabled tests and go vet exactly as declared by that workflow; do not substitute a locally installed toolchain without recording its version.

### Proxy campaigns

Run the relevant workflow rather than combining adapters in one manually improvised command:
- Phase 5: Pilot Campaign, Progressive Validation and Trickster PCF Instrumentation.
- Phase 6: Phase 6 Research Campaign and adapter smoke.
- Phase 7: Phase 7 Cross-Proxy E10 and Varnish T1 Confirmatory Controls.
- Phase 9: Phase 9 Confirmatory Campaign.

Each workflow is versioned under .github/workflows. Preserve the workflow run and artifact identifiers alongside any new reproduction.

## 4. Reproduction status versus independent reproduction

The repository contains automated campaign reruns and reproducibility manifests. These are engineering reproducibility records produced through the same project-controlled GitHub Actions environment. They are not an independent second-operator reproduction, external replication or third-party audit. The manuscript must retain this distinction.

## 5. Artifact integrity notes

- SHA-256 values in Section 1 identify the archived ZIP files as recorded in the corresponding closeout reports.
- Artifact availability may be subject to GitHub retention settings. If an artifact expires, the source run and digest remain useful provenance but do not recreate the missing bytes.
- A digest match verifies byte identity, not the correctness of the experiment or the truth of every interpretation.
- Sanitization scans are bounded by the patterns and file types searched. They are not a mathematical guarantee that every possible secret representation is absent.

## 6. Reproduction limitations

The full E01–E10 × proxy × phase matrix has not been completed. NGINX and selected standard Trickster E10 schedules have observational timeouts. Varnish E10 T2 remains intermittent, with the internal mechanism unresolved. The trusted-identity confirmatory campaign covers the synthetic NGINX adapter only. These limitations are part of the research record and must remain in any reproduction or publication summary.
