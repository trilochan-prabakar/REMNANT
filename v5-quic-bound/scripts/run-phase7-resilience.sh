#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/out/phase7"
CLIENT_NS="qb7-client"; SERVER_NS="qb7-server"
IP_FORWARD_OLD="$(sysctl -n net.ipv4.ip_forward)"
mkdir -p "$OUT"; chmod 700 "$OUT"
cleanup(){ sudo ip netns del "$CLIENT_NS" 2>/dev/null || true; sudo ip netns del "$SERVER_NS" 2>/dev/null || true; sudo ip link del qb7-client-host 2>/dev/null || true; sudo ip link del qb7-server-host 2>/dev/null || true; sudo sysctl -w "net.ipv4.ip_forward=$IP_FORWARD_OLD" >/dev/null 2>&1 || true; }
trap cleanup EXIT INT TERM
cleanup
for cmd in ip tc tcpdump tshark setpriv; do command -v "$cmd" >/dev/null || { echo "missing $cmd" >&2; exit 1; }; done
sudo ip netns add "$CLIENT_NS"; sudo ip netns add "$SERVER_NS"
sudo ip link add qb7-client-host type veth peer name qb7-client0
sudo ip link set qb7-client0 netns "$CLIENT_NS"
sudo ip link add qb7-server-host type veth peer name qb7-server0
sudo ip link set qb7-server0 netns "$SERVER_NS"
sudo ip addr add 10.77.1.1/24 dev qb7-client-host; sudo ip link set qb7-client-host up
sudo ip addr add 10.77.2.1/24 dev qb7-server-host; sudo ip link set qb7-server-host up
sudo ip -n "$CLIENT_NS" addr add 10.77.1.2/24 dev qb7-client0
sudo ip -n "$CLIENT_NS" link set lo up; sudo ip -n "$CLIENT_NS" link set qb7-client0 up
sudo ip -n "$CLIENT_NS" route add default via 10.77.1.1
sudo ip -n "$SERVER_NS" addr add 10.77.2.2/24 dev qb7-server0
sudo ip -n "$SERVER_NS" link set lo up; sudo ip -n "$SERVER_NS" link set qb7-server0 up
sudo ip -n "$SERVER_NS" route add default via 10.77.2.1
sudo sysctl -w net.ipv4.ip_forward=1 >/dev/null
bash "$ROOT/scripts/generate-multi-tenant-cert.sh"
(cd "$ROOT/backend-go" && go build -o "$OUT/backend" .)
(cd "$ROOT/gateway-go" && go build -o "$OUT/gateway" .)
for i in {0..9}; do
  letter=$(printf "\\$(printf '%03o' $((97+i)))"); tenant="tenant-$letter"
  sudo ip netns exec "$SERVER_NS" setpriv --reuid="$(id -u)" --regid="$(id -g)" --clear-groups "$OUT/backend" -tenant "$tenant" -listen "127.0.0.1:$((9101+i))" -events "$OUT/backend-$tenant.jsonl" >"$OUT/backend-$tenant.log" 2>&1 &
done
for i in {0..9}; do
  port=$((9101+i)); ready=0
  for attempt in {1..50}; do
    if sudo ip netns exec "$SERVER_NS" curl -fsS "http://127.0.0.1:$port/healthz" >/dev/null; then ready=1; break; fi
    sleep .1
  done
  [[ "$ready" == 1 ]] || { echo "backend $port not ready" >&2; exit 1; }
done
run_case(){
  mode="$1"; scenario="$2"; impairment="$3"
  label="${scenario^^}-${mode^^}"
  trial="$OUT/$label"; mkdir -p "$trial"; chmod 700 "$trial"
  sudo tc qdisc del dev qb7-client-host root 2>/dev/null || true
  sudo tc qdisc del dev qb7-server-host root 2>/dev/null || true
  sudo tc qdisc replace dev qb7-client-host root netem $impairment
  sudo tc qdisc replace dev qb7-server-host root netem $impairment
  sudo ip netns exec "$SERVER_NS" setpriv --reuid="$(id -u)" --regid="$(id -g)" --clear-groups "$OUT/gateway" -listen :8443 -cert "$ROOT/certs/multi.pem" -key "$ROOT/certs/multi-key.pem" -tenant-map "$ROOT/config/tenants-10.example.json" -routing "$([[ "$mode" == fault ]] && echo connection-scoped-fault || echo per-request-authority)" -events "$trial/gateway.jsonl" >"$trial/gateway.log" 2>&1 &
  gateway_pid=$!; ready=0
  for attempt in {1..80}; do
    if sudo ip netns exec "$CLIENT_NS" curl -kfsS --resolve tenant-a.lab.test:8443:10.77.2.2 https://tenant-a.lab.test:8443/healthz >/dev/null; then ready=1; break; fi
    sleep .1
  done
  [[ "$ready" == 1 ]] || { cat "$trial/gateway.log" >&2; kill "$gateway_pid" 2>/dev/null || true; exit 1; }
  sudo tcpdump -i qb7-server-host -U -w "$trial/traffic.pcapng" 'udp port 8443' >/dev/null 2>&1 &
  capture_pid=$!; sleep .3
  probe_args=(--host 10.77.2.2 --port 8443 --tenant-count 10 --requests-per-tenant 3 --concurrency 10 --run-label "$label" --cert "$ROOT/certs/multi.pem" --keylog "$trial/keylog.txt" --output "$trial/client.jsonl")
  [[ "$mode" == fault ]] && probe_args+=(--allow-wrong-tenant)
  set +e
  sudo ip netns exec "$CLIENT_NS" setpriv --reuid="$(id -u)" --regid="$(id -g)" --clear-groups python "$ROOT/browser/aioquic_stress_probe.py" "${probe_args[@]}"
  probe_status=$?; set -e
  sleep .5
  sudo kill "$capture_pid" 2>/dev/null || true; wait "$capture_pid" 2>/dev/null || true
  kill "$gateway_pid" 2>/dev/null || true; wait "$gateway_pid" 2>/dev/null || true
  [[ "$probe_status" == 0 ]] || { echo "$label probe failed under impairment" >&2; exit 1; }
  sudo tshark -r "$trial/traffic.pcapng" -q >/dev/null
  python "$ROOT/browser/capture_wire.py" --port 8443 --pcap "$trial/traffic.pcapng" --keylog "$trial/keylog.txt" --output "$trial/wire.jsonl"
  args=(); for letter in {a..j}; do args+=( "$OUT/backend-tenant-$letter.jsonl" ); done
  PYTHONPATH="$ROOT/analysis-python" python "$ROOT/analysis-python/quic_bound/stress.py" --client "$trial/client.jsonl" --wire "$trial/wire.jsonl" --gateway "$trial/gateway.jsonl" --backends "${args[@]}" --mode "$mode" --concurrency 10 --requests-per-tenant 3 --output "$trial/summary.json"
  tc -s qdisc show dev qb7-client-host >"$trial/client-qdisc.txt"
  tc -s qdisc show dev qb7-server-host >"$trial/server-qdisc.txt"
  printf '%s\n' "$impairment" >"$trial/impairment.txt"
}
run_case safe delay 'delay 40ms 8ms'
run_case fault delay 'delay 40ms 8ms'
run_case safe loss 'delay 15ms loss 0.3%'
run_case fault loss 'delay 15ms loss 0.3%'
run_case safe reorder 'delay 20ms reorder 5% 50%'
run_case fault reorder 'delay 20ms reorder 5% 50%'
run_case safe rate 'rate 5mbit'
run_case fault rate 'rate 5mbit'
PYTHONPATH="$ROOT/analysis-python" python "$ROOT/analysis-python/quic_bound/resilience.py" --root "$OUT"
