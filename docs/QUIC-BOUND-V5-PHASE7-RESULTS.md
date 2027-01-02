# QUIC-BOUND V5 — Phase 7: Network Impairment and Resilience

## Objective

Evaluate whether request-level tenant isolation remains intact under controlled network delay, jitter, loss, packet reordering, and bandwidth constraints. Compare the correct per-request-authority gateway with the explicitly injected connection-scoped routing fault.

## Isolation and method

The campaign creates two short-lived Linux network namespaces (qb7-client and qb7-server) joined through dedicated veth interfaces and a host-side forwarding path. Linux traffic control (tc netem) is attached only to the dedicated veth interfaces. It does not modify the host's normal physical or loopback interface. Namespace and veth cleanup is registered on script exit.

Eight trials are run: safe and injected-fault routing under each of four profiles:
- Delay and jitter: 40 ms ± 8 ms.
- Delay and packet loss: 15 ms plus 0.3% loss.
- Delay and reordering: 20 ms plus 5% reordering.
- Rate limit: 5 Mbit/s.

Each trial uses one HTTP/3 connection, ten tenant authorities, one leader request and 30 concurrent follower requests. Client records, decrypted TShark wire records, gateway routing records, and backend receipts are correlated by experiment ID, authority, stream ID, and connection instance. The Phase 7 validator requires qdisc configuration and counters, packet capture, decrypted wire evidence, and the Phase 6 request-level oracle summary for every trial.

## Expected interpretation

The safe mode must produce zero wrong-tenant backend deliveries. The injected fault is expected to route the 27 follower requests for tenants B–J to the leader's tenant A; this is a positive control proving the experiment can expose the deliberately faulty behaviour. Any incomplete evidence, missing trial, or unexpected routing count fails the campaign rather than being treated as safe.

## Reproduction

Run on Ubuntu with Go 1.24, Python dependencies from browser/requirements.txt, tcpdump, tshark, and iproute2 installed:

    bash v5-quic-bound/scripts/run-phase7-resilience.sh

The script uses network namespaces and requires permission to create namespaces, veth devices, forwarding rules, and qdiscs (typically root/CAP_NET_ADMIN). Raw keylogs are excluded from CI artifacts.

## Results

CI results will be appended after the first successful full campaign. The configured impairments are test inputs, not claims about real-world network conditions or external proxy vulnerabilities.
