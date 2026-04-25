# SEED vs Mininet Router Benchmark Report

## Objective

The objective of this work was to compare network benchmark behavior between a Docker-based SEED Emulator topology and an equivalent Mininet topology. Both environments model a six-router ring and are tested using the same router-pair set and the same measurement categories.

## Topology

The main benchmark topology is a six-router ring:

```text
r1 -- r2 -- r3 -- r4 -- r5 -- r6 -- r1
```

The benchmark covers these router pairs:

`r1-r2`, `r1-r3`, `r3-r2`, `r3-r6`, `r1-r6`, `r2-r5`, `r4-r5`, `r4-r6`, `r6-r1`

## Methodology

For each router pair, the benchmark records three traffic categories:

| Test | Tool | Captured Metrics |
|---|---|---|
| Ping | `ping` | Average latency, packet loss |
| TCP | `iperf3` | TCP throughput |
| UDP | `iperf3` | UDP throughput, jitter, UDP loss |

The captured runs include 100 iterations for each test type and router pair. This produces 900 ping rows, 900 TCP rows, and 900 UDP rows per platform, for 2,700 rows per platform.

## Included Evidence

- SEED raw data: `results/seed_router/raw/seed_router_results_20260425_012739.csv`
- Mininet raw data: `results/mininet_router/raw/mininet_router_results_20260424_092616.csv`
- Combined raw data: `results/comparison/summary/combined_raw_all.csv`
- Statistical summary by platform, pair, and test: `results/comparison/summary/seed_vs_mininet_summary.csv`
- Overall platform metric summary: `results/comparison/summary/platform_metric_overview.csv`
- Comparison plots: `results/comparison/plots/`
- Execution screenshots: `Screenshots/`

## Results Summary

The overall platform summary shows:

| Platform | Metric | Mean | Median | Standard Deviation | Min | Max |
|---|---:|---:|---:|---:|---:|---:|
| SEED | latency_avg_ms | 0.16807 | 0.15700 | 0.07387 | 0.10200 | 0.78700 |
| SEED | packet_loss_pct | 77.77778 | 100.00000 | 41.59709 | 0.00000 | 100.00000 |
| SEED | udp_mbps | 49.79950 | 49.80000 | 0.00707 | 49.70000 | 49.80000 |
| SEED | jitter_ms | 0.04329 | 0.04300 | 0.01289 | 0.02100 | 0.17800 |
| SEED | udp_loss_pct | 0.00055 | 0.00000 | 0.00778 | 0.00000 | 0.11000 |
| Mininet | latency_avg_ms | 0.09215 | 0.08600 | 0.07838 | 0.05500 | 2.35100 |
| Mininet | packet_loss_pct | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| Mininet | tcp_mbps | 12719.62222 | 12700.00000 | 1902.25546 | 7070.00000 | 17700.00000 |
| Mininet | udp_mbps | 50.00000 | 50.00000 | 0.00000 | 50.00000 | 50.00000 |
| Mininet | jitter_ms | 0.02295 | 0.01400 | 0.03112 | 0.00200 | 0.22200 |
| Mininet | udp_loss_pct | 0.00012 | 0.00000 | 0.00106 | 0.00000 | 0.00500 |

## Interpretation

Mininet produced lower average ICMP latency in this captured run, with a mean of approximately 0.092 ms compared with approximately 0.168 ms for SEED. Mininet also reported no ICMP packet loss in the recorded run.

SEED UDP throughput was very close to the configured 50 Mbps target, averaging approximately 49.8 Mbps. Mininet UDP throughput remained fixed at 50 Mbps in the recorded data. UDP loss was negligible in both platforms, with SEED showing a maximum of 0.11% and Mininet showing a maximum of 0.005%.

The SEED raw CSV contains blank TCP throughput values for this run, so TCP throughput cannot be treated as a complete SEED-versus-Mininet comparison from the included data. Mininet TCP throughput averaged approximately 12.7 Gbps across the captured router-pair tests.

## Limitations

- The captured SEED run does not contain usable TCP throughput values.
- The SEED ping loss values show high loss in the aggregate summary and should be checked against the original topology state and routing behavior before drawing final claims about platform quality.
- Results are from one benchmark capture per platform. More repeated runs would improve confidence.
- Host load, Docker configuration, Mininet kernel behavior, and privilege/runtime setup can all affect measured values.

## Reproducibility

The comparison artifacts can be regenerated with:

```bash
python3 scripts/plot_seed_vs_mininet.py
```

The script reads raw CSVs from `results/seed_router/raw/` and `results/mininet_router/raw/`, writes combined summaries to `results/comparison/summary/`, and writes plots to `results/comparison/plots/`.

