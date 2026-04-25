#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

RESULTS_DIR="${RESULTS_DIR:-$REPO_ROOT/results/mininet_router}"
PING_ITERS="${PING_ITERS:-100}"
TCP_ITERS="${TCP_ITERS:-100}"
UDP_ITERS="${UDP_ITERS:-100}"

PING_COUNT="${PING_COUNT:-4}"
TCP_TIME="${TCP_TIME:-10}"
UDP_TIME="${UDP_TIME:-10}"
UDP_BW="${UDP_BW:-50M}"

PID_FILE="${PID_FILE:-$REPO_ROOT/mininet/router_pids.env}"

if [[ ! -f "$PID_FILE" ]]; then
  echo "Missing PID file: $PID_FILE"
  echo "Start the Mininet topology first."
  exit 1
fi

source "$PID_FILE"

mkdir -p "$RESULTS_DIR/raw" "$RESULTS_DIR/logs"
TS="$(date +%Y%m%d_%H%M%S)"
RAW_CSV="$RESULTS_DIR/raw/mininet_router_results_${TS}.csv"

echo "pair,src_router,dst_router,dst_ip,iteration,test_type,latency_avg_ms,packet_loss_pct,tcp_mbps,udp_mbps,jitter_ms,udp_loss_pct" > "$RAW_CSV"

declare -A ROUTER_PID=(
  [r1]="$R1_PID"
  [r2]="$R2_PID"
  [r3]="$R3_PID"
  [r4]="$R4_PID"
  [r5]="$R5_PID"
  [r6]="$R6_PID"
)

declare -A ROUTER_IP=(
  [r1]="10.0.12.254"
  [r2]="10.0.12.253"
  [r3]="10.0.23.253"
  [r4]="10.0.34.253"
  [r5]="10.0.45.253"
  [r6]="10.0.56.253"
)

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

mn_router_cmd() {
  local router="$1"
  local cmd="$2"
  local pid="${ROUTER_PID[$router]:-}"
  if [[ -z "$pid" ]]; then
    echo "Missing PID for $router" >&2
    return 1
  fi
  sudo mnexec -a "$pid" bash -lc "$cmd"
}

start_iperf_server() {
  local dst="$1"
  mn_router_cmd "$dst" "pkill -f 'iperf3 -s' >/dev/null 2>&1 || true"
  mn_router_cmd "$dst" "iperf3 -s -1 > /tmp/iperf_server.log 2>&1 &"
  sleep 1
}

run_ping() {
  local pair="$1" src="$2" dst="$3"
  local dst_ip="${ROUTER_IP[$dst]}"
  for i in $(seq 1 "$PING_ITERS"); do
    out="$(mn_router_cmd "$src" "ping -c $PING_COUNT $dst_ip" || true)"
    avg="$(echo "$out" | awk -F'/' '/rtt|round-trip/ {print $5}')"
    loss="$(echo "$out" | sed -n 's/.* \([0-9.]\+\)% packet loss.*/\1/p' | tail -1)"
    echo "$pair,$src,$dst,$dst_ip,$i,ping,${avg:-},${loss:-},,,," >> "$RAW_CSV"
    echo "[PING] $pair $i/$PING_ITERS"
  done
}

run_tcp() {
  local pair="$1" src="$2" dst="$3"
  local dst_ip="${ROUTER_IP[$dst]}"
  for i in $(seq 1 "$TCP_ITERS"); do
    start_iperf_server "$dst"
    out="$(mn_router_cmd "$src" "iperf3 -c $dst_ip -t $TCP_TIME" || true)"
    rate="$(echo "$out" | awk '/receiver/ && /bits\/sec/ {print $(NF-1)}' | tail -1)"
    unit="$(echo "$out" | awk '/receiver/ && /bits\/sec/ {print $NF}' | tail -1)"
    mbps=""
    case "$unit" in
      Gbits/sec) mbps="$(awk -v x="$rate" 'BEGIN{print x*1000}')" ;;
      Mbits/sec) mbps="$rate" ;;
      Kbits/sec) mbps="$(awk -v x="$rate" 'BEGIN{print x/1000}')" ;;
    esac
    echo "$pair,$src,$dst,$dst_ip,$i,tcp,,,${mbps:-},,," >> "$RAW_CSV"
    echo "[TCP] $pair $i/$TCP_ITERS"
  done
}

run_udp() {
  local pair="$1" src="$2" dst="$3"
  local dst_ip="${ROUTER_IP[$dst]}"
  for i in $(seq 1 "$UDP_ITERS"); do
    start_iperf_server "$dst"
    out="$(mn_router_cmd "$src" "iperf3 -c $dst_ip -u -b $UDP_BW -t $UDP_TIME" || true)"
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
    echo "[UDP] $pair $i/$UDP_ITERS"
  done
}

for entry in "${PAIRS[@]}"; do
  read -r pair src dst <<< "$entry"
  run_ping "$pair" "$src" "$dst"
  run_tcp "$pair" "$src" "$dst"
  run_udp "$pair" "$src" "$dst"
done

echo "Done."
echo "Results: $RAW_CSV"
