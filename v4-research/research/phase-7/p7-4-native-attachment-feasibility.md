# Phase 7.4 — Native Attachment Instrumentation Feasibility

**Date:** 2026-12-10  
**Source revision:** `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`

## Objective

Determine which tested proxies expose a defensible native event for follower registration/attachment, distinguish that event from client dispatch/origin correlation, and record what additional equivalence controls are required before instrumentation supports behavioral claims.

## Evidence reviewed

### Trickster Progressive 2.2.0 — direct registration positive control

Workflow [Trickster PCF Instrumentation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994044) uploaded artifact `16427489206` (SHA-256 `b26330927b0cb4e432eb7b4a9fa8d467292ac1fcf793a258a9905b59ceca6da4`).

The instrumented `ProgressiveCollapseForwarder.AddClient` call site emits `pcf_client_registered` immediately after incrementing the active-client count. The verifier recorded:
- six PCF candidate evaluations;
- one session-not-created decision;
- five sessions created;
- 15 client registrations total (leader plus two followers per session);
- five session-copy-finished events; and
- 10 follower registrations across five T2 trials, with both followers registered before the relevant origin gate release in every trial.

**Evidence grade A:** direct evidence of client registration at this specific internal call site. It does not prove complete stream delivery, correct representation, or successful downstream completion. The separate homogeneous recipient report had 10 `correct_reuse` follower rows and five intentionally inconclusive leader rows.

### Varnish 9.1.0

VSL request/backend transaction links, backend request counts and client response observations remain grade C for attachment inference. No direct busy-object waiter-registration event was established in this adapter. Backend sharing and response timing are not substitutes for a native waiter registration event.

### Apache Traffic Server 10.2.1

ATS transaction/cache metrics and client/origin correlation remain grade C/U for attachment inference. No direct read-while-writer follower-registration event was established.

## Behavior-preservation and overhead gate

Instrumentation was built with no intended cache-decision or delivery change, pinned to Trickster v2.2.0, and its image/config/source provenance was captured. A matched homogeneous large-first-chunk T2 positive-control comparison was completed with five repetitions per arm. The instrumented and uninstrumented outcome counts were identical: 10 `correct_reuse` follower rows and five intentionally inconclusive leader rows in each arm. Median first-chunk latency was 1 ms in both arms for leaders and followers; leader median elapsed time was 16 ms uninstrumented and 18 ms instrumented (+12.5%), while follower median elapsed time was 3 ms in both arms. The runs were sequential, not randomized or paired; CPU/memory was not measured.

Therefore:
- the PCF registration event is suitable as a direct call-site observability result for this build;
- it supports functional outcome equivalence only for the homogeneous T2 positive control, not a universal zero-perturbation claim;
- it must not be used to upgrade the separate, uninstrumented mixed E10 T2 result; and
- no universal attachment-event abstraction is claimed across proxies.

## Disposition

P7.4 is closed for the bounded positive-control scope. Trickster provides a useful direct registration event, and the instrumented/uninstrumented homogeneous T2 outcomes matched. Latency deltas are descriptive only; CPU/memory and randomized paired overhead controls remain follow-on work. Varnish and ATS remain indirect at the available adapter surfaces.
