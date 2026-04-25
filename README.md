# SEED vs Mininet Router Benchmark Comparison

This repository contains a reproducible comparison bundle for benchmarking a six-router ring topology in two network emulation environments:

- **SEED Emulator** using Docker-based router containers.
- **Mininet** using Linux router namespaces.

The submission includes topology sources, benchmark runners, raw benchmark outputs, processed comparison summaries, generated plots, screenshots, and a written report.

## Repository Structure

```text
.
├── Z01_six_router_ring/          # SEED six-router ring topology and generated Docker output
├── Z02_ring_2host_test/          # SEED two-host ring validation topology and generated Docker output
├── mininet/                      # Mininet six-router ring topology and benchmark implementation
├── scripts/                      # Benchmark and plotting helper scripts
├── results/
│   ├── seed_router/              # SEED raw CSV, logs, and monitoring output
│   ├── mininet_router/           # Mininet raw CSV output
│   ├── comparison/               # Combined summaries and generated comparison plots
│   └── archive/                  # Earlier preserved benchmark output
├── Screenshots/                  # Supporting screenshots captured during experimentation
├── report_notes/                 # Original notes and file inventory
├── docs/
│   └── REPORT.md                 # Submission report and analysis summary
├── requirements.txt              # Python plotting dependencies
└── README.md
```

## What Was Measured

Each platform was tested across nine router pairs in the ring topology:

`r1-r2`, `r1-r3`, `r3-r2`, `r3-r6`, `r1-r6`, `r2-r5`, `r4-r5`, `r4-r6`, `r6-r1`

For each pair, the benchmark records:

- ICMP latency and packet loss using `ping`
- TCP throughput using `iperf3`
- UDP throughput, jitter, and UDP loss using `iperf3`

The included benchmark runs contain **2,700 rows per platform**: 900 ping samples, 900 TCP samples, and 900 UDP samples.

## Key Result Files

- Raw SEED results: [`results/seed_router/raw/seed_router_results_20260425_012739.csv`](results/seed_router/raw/seed_router_results_20260425_012739.csv)
- Raw Mininet results: [`results/mininet_router/raw/mininet_router_results_20260424_092616.csv`](results/mininet_router/raw/mininet_router_results_20260424_092616.csv)
- Combined raw comparison data: [`results/comparison/summary/combined_raw_all.csv`](results/comparison/summary/combined_raw_all.csv)
- Per-platform metric overview: [`results/comparison/summary/platform_metric_overview.csv`](results/comparison/summary/platform_metric_overview.csv)
- Per-pair statistical summary: [`results/comparison/summary/seed_vs_mininet_summary.csv`](results/comparison/summary/seed_vs_mininet_summary.csv)
- Generated plots: [`results/comparison/plots/`](results/comparison/plots/)
- Report: [`docs/REPORT.md`](docs/REPORT.md)

## Quick Results Overview

From `platform_metric_overview.csv`:

| Platform | Metric | Mean | Median | Min | Max |
|---|---:|---:|---:|---:|---:|
| SEED | Latency avg ms | 0.168 | 0.157 | 0.102 | 0.787 |
| Mininet | Latency avg ms | 0.092 | 0.086 | 0.055 | 2.351 |
| SEED | Packet loss pct | 77.778 | 100.000 | 0.000 | 100.000 |
| Mininet | Packet loss pct | 0.000 | 0.000 | 0.000 | 0.000 |
| SEED | UDP Mbps | 49.800 | 49.800 | 49.700 | 49.800 |
| Mininet | UDP Mbps | 50.000 | 50.000 | 50.000 | 50.000 |
| SEED | UDP loss pct | 0.001 | 0.000 | 0.000 | 0.110 |
| Mininet | UDP loss pct | 0.000 | 0.000 | 0.000 | 0.005 |
| Mininet | TCP Mbps | 12719.622 | 12700.000 | 7070.000 | 17700.000 |

The SEED CSV does not include usable TCP throughput values for this captured run, so TCP comparison plots are driven by Mininet data where SEED values are unavailable.

## Recreating the Comparison Plots

Install the plotting dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Regenerate combined CSV summaries and plots:

```bash
python3 scripts/plot_seed_vs_mininet.py
```

Outputs are written to:

- `results/comparison/summary/`
- `results/comparison/plots/`

## Running Benchmarks

These scripts expect the matching topology to already be running and require Linux networking privileges.

Run the SEED router benchmark:

```bash
RESULTS_DIR="$PWD/results/seed_router" scripts/run_seed_router_benchmark.sh
```

Run the Mininet router benchmark:

```bash
RESULTS_DIR="$PWD/results/mininet_router" scripts/run_mininet_router_benchmark.sh
```

The benchmark scripts support environment overrides such as `PING_ITERS`, `TCP_ITERS`, `UDP_ITERS`, `PING_COUNT`, `TCP_TIME`, `UDP_TIME`, and `UDP_BW`.

## Notes

- Generated SEED Docker output is intentionally retained so the submitted bundle remains complete.
- Screenshots are retained in their original folder and filenames.
- Earlier benchmark output is preserved under `results/archive/`.
- No files were deleted during repository cleanup.

