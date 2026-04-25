#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

RESULTS_DIR="${RESULTS_DIR:-$REPO_ROOT/results/seed_router}"
PING_ITERS="${PING_ITERS:-100}"
TCP_ITERS="${TCP_ITERS:-100}"
UDP_ITERS="${UDP_ITERS:-100}"

PING_COUNT="${PING_COUNT:-4}"
TCP_TIME="${TCP_TIME:-10}"
UDP_TIME="${UDP_TIME:-10}"
UDP_BW="${UDP_BW:-50M}"

# safety timeouts so a stuck iperf run does not block forever
PING_TIMEOUT="${PING_TIMEOUT:-15}"
TCP_TIMEOUT="${TCP_TIMEOUT:-25}"
UDP_TIMEOUT="${UDP_TIMEOUT:-25}"

mkdir -p "$RESULTS_DIR/raw" "$RESULTS_DIR/logs" "$RESULTS_DIR/monitoring"

TS="$(date +%Y%m%d_%H%M%S)"
RAW_CSV="$RESULTS_DIR/raw/seed_router_results_${TS}.csv"
RUN_LOG="$RESULTS_DIR/logs/seed_router_run_${TS}.log"

echo "pair,src_router,dst_router,dst_ip,iteration,test_type,latency_avg_ms,packet_loss_pct,tcp_mbps,udp_mbps,jitter_ms,udp_loss_pct" > "$RAW_CSV"

declare -A ROUTER_CONTAINER
declare -A ROUTER_IP

ROUTER_CONTAINER[r1]="as100r-r1-10.0.12.254"
ROUTER_CONTAINER[r2]="as100r-r2-10.0.12.253"
ROUTER_CONTAINER[r3]="as100r-r3-10.0.23.253"
ROUTER_CONTAINER[r4]="as100r-r4-10.0.34.253"
ROUTER_CONTAINER[r5]="as100r-r5-10.0.45.253"
ROUTER_CONTAINER[r6]="as100r-r6-10.0.56.253"

ROUTER_IP[r1]="10.0.12.254"
ROUTER_IP[r2]="10.0.12.253"
ROUTER_IP[r3]="10.0.23.253"
ROUTER_IP[r4]="10.0.34.253"
ROUTER_IP[r5]="10.0.45.253"
ROUTER_IP[r6]="10.0.56.253"

PAIRS=(
  "r1-r2 r1 r2"
  "r1-r3 r1 r3"
  "r3-r2 r3 r2"
  "r3-r6 r3 r6"
  "r1-r6 r1 r6"
  "r2-r5 r2 r5"
  "r4-r5 r4 r5"
  "r4-r6 r4 r6"
  "r6-r1 r6 r1"
)

start_monitoring() {
  if command -v sar >/dev/null 2>&1; then
    sar -u 1 > "$RESULTS_DIR/monitoring/cpu_${TS}.log" &
    SAR_CPU_PID=$!
    sar -r 1 > "$RESULTS_DIR/monitoring/mem_${TS}.log" &
    SAR_MEM_PID=$!
  fi
}

stop_monitoring() {
  kill "${SAR_CPU_PID:-}" "${SAR_MEM_PID:-}" >/dev/null 2>&1 || true
}

cleanup_iperf() {
  for r in r1 r2 r3 r4 r5 r6; do
    sudo docker exec "${ROUTER_CONTAINER[$r]}" pkill -f "iperf3 -s" >/dev/null 2>&1 || true
  done
}

start_iperf_server() {
  local dst_container="$1"
  sudo docker exec "$dst_container" pkill -f "iperf3 -s" >/dev/null 2>&1 || true
  sudo docker exec -d "$dst_container" sh -lc "iperf3 -s -1 > /tmp/iperf_server.log 2>&1"
  sleep 1
}

run_ping() {
  local pair="$1" src="$2" dst="$3"
  local src_c="${ROUTER_CONTAINER[$src]}"
  local dst_ip="${ROUTER_IP[$dst]}"

  for i in $(seq 1 "$PING_ITERS"); do
    out="$(timeout "$PING_TIMEOUT" sudo docker exec "$src_c" ping -c "$PING_COUNT" "$dst_ip" || true)"
    avg="$(echo "$out" | awk -F'/' '/rtt|round-trip/ {print $5}')"
    loss="$(echo "$out" | sed -n 's/.* \([0-9.]\+\)% packet loss.*/\1/p' | tail -1)"
    echo "$pair,$src,$dst,$dst_ip,$i,ping,${avg:-},${loss:-},,,," >> "$RAW_CSV"
    echo "[PING] $pair $i/$PING_ITERS" | tee -a "$RUN_LOG"
  done
}

run_tcp() {
  local pair="$1" src="$2" dst="$3"
  local src_c="${ROUTER_CONTAINER[$src]}"
  local dst_c="${ROUTER_CONTAINER[$dst]}"
  local dst_ip="${ROUTER_IP[$dst]}"

  for i in $(seq 1 "$TCP_ITERS"); do
    cleanup_iperf
    start_iperf_server "$dst_c"
    out="$(timeout "$TCP_TIMEOUT" sudo docker exec "$src_c" iperf3 -c "$dst_ip" -t "$TCP_TIME" 2>/dev/null || true)"
    rate="$(echo "$out" | awk '/receiver/ && /bits\/sec/ {print $(NF-1)}' | tail -1)"
    unit="$(echo "$out" | awk '/receiver/ && /bits\/sec/ {print $NF}' | tail -1)"
    mbps=""
    case "$unit" in
      Gbits/sec) mbps="$(awk -v x="$rate" 'BEGIN{print x*1000}')" ;;
      Mbits/sec) mbps="$rate" ;;
      Kbits/sec) mbps="$(awk -v x="$rate" 'BEGIN{print x/1000}')" ;;
    esac
    echo "$pair,$src,$dst,$dst_ip,$i,tcp,,,${mbps:-},,," >> "$RAW_CSV"
    echo "[TCP] $pair $i/$TCP_ITERS" | tee -a "$RUN_LOG"
  done
}

run_udp() {
  local pair="$1" src="$2" dst="$3"
  local src_c="${ROUTER_CONTAINER[$src]}"
  local dst_c="${ROUTER_CONTAINER[$dst]}"
  local dst_ip="${ROUTER_IP[$dst]}"

  for i in $(seq 1 "$UDP_ITERS"); do
    cleanup_iperf
    start_iperf_server "$dst_c"
    out="$(timeout "$UDP_TIMEOUT" sudo docker exec "$src_c" iperf3 -c "$dst_ip" -u -b "$UDP_BW" -t "$UDP_TIME" 2>/dev/null || true)"
    line="$(echo "$out" | awk '/receiver/ && /bits\/sec/ {print}' | tail -1)"

    rate="$(echo "$line" | awk '{for(i=1;i<=NF;i++) if($i=="Mbits/sec") print $(i-1)}')"
    if [[ -z "${rate:-}" ]]; then
      raw_rate="$(echo "$line" | awk '{for(i=1;i<=NF;i++) if($i ~ /bits\/sec/) print $(i-1)}')"
      raw_unit="$(echo "$line" | awk '{for(i=1;i<=NF;i++) if($i ~ /bits\/sec/) print $i}')"
      case "$raw_unit" in
        Gbits/sec) rate="$(awk -v x="$raw_rate" 'BEGIN{print x*1000}')" ;;
        Mbits/sec) rate="$raw_rate" ;;
        Kbits/sec) rate="$(awk -v x="$raw_rate" 'BEGIN{print x/1000}')" ;;
      esac
    fi

    jitter="$(echo "$line" | awk '{for(i=1;i<=NF;i++) if($i=="ms") {print $(i-1); exit}}')"
    loss="$(echo "$line" | sed -n 's/.*(\([0-9.]\+\)%).*/\1/p' | tail -1)"

    echo "$pair,$src,$dst,$dst_ip,$i,udp,,,,${rate:-},${jitter:-},${loss:-}" >> "$RAW_CSV"
    echo "[UDP] $pair $i/$UDP_ITERS" | tee -a "$RUN_LOG"
  done
}

trap 'stop_monitoring; cleanup_iperf' EXIT

start_monitoring

for entry in "${PAIRS[@]}"; do
  read -r pair src dst <<< "$entry"
  run_ping "$pair" "$src" "$dst"
  run_tcp  "$pair" "$src" "$dst"
  run_udp  "$pair" "$src" "$dst"
done

echo "Done." | tee -a "$RUN_LOG"
echo "Results: $RAW_CSV" | tee -a "$RUN_LOG"
