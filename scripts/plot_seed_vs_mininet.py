#!/usr/bin/env python3

import glob
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SEED_RAW = ROOT / "results" / "seed_router" / "raw"
MINI_RAW = ROOT / "results" / "mininet_router" / "raw"

OUT = ROOT / "results" / "comparison"
PLOTS = OUT / "plots"
SUMMARY = OUT / "summary"

PLOTS.mkdir(parents=True, exist_ok=True)
SUMMARY.mkdir(parents=True, exist_ok=True)


def load_csvs(path: Path, platform_name: str) -> pd.DataFrame:
    files = sorted(glob.glob(str(path / "*.csv")))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {path}")
    frames = []
    for f in files:
        df = pd.read_csv(f)
        df["platform"] = platform_name
        df["source_file"] = Path(f).name
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


seed_df = load_csvs(SEED_RAW, "SEED")
mini_df = load_csvs(MINI_RAW, "Mininet")
df = pd.concat([seed_df, mini_df], ignore_index=True)

numeric_cols = [
    "latency_avg_ms",
    "packet_loss_pct",
    "tcp_mbps",
    "udp_mbps",
    "jitter_ms",
    "udp_loss_pct",
]

for c in numeric_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df.to_csv(SUMMARY / "combined_raw_all.csv", index=False)

summary = (
    df.groupby(["platform", "pair", "test_type"])[numeric_cols]
      .agg(["mean", "median", "std", "min", "max"])
      .reset_index()
)
summary.to_csv(SUMMARY / "seed_vs_mininet_summary.csv", index=False)

platform_summary_rows = []
for platform in ["SEED", "Mininet"]:
    sub = df[df["platform"] == platform]
    for metric in numeric_cols:
        vals = sub[metric].dropna()
        if len(vals) == 0:
            continue
        platform_summary_rows.append({
            "platform": platform,
            "metric": metric,
            "mean": vals.mean(),
            "median": vals.median(),
            "std": vals.std(),
            "min": vals.min(),
            "max": vals.max(),
        })

platform_summary = pd.DataFrame(platform_summary_rows)
platform_summary.to_csv(SUMMARY / "platform_metric_overview.csv", index=False)

metrics = {
    "latency_avg_ms": ("Latency (ms)", "ping"),
    "packet_loss_pct": ("Packet Loss (%)", "ping"),
    "tcp_mbps": ("TCP Throughput (Mbps)", "tcp"),
    "udp_mbps": ("UDP Throughput (Mbps)", "udp"),
    "jitter_ms": ("Jitter (ms)", "udp"),
    "udp_loss_pct": ("UDP Loss (%)", "udp"),
}

# Comparison bar charts: mean by pair, SEED vs Mininet
for metric, (ylabel, test_type) in metrics.items():
    sub = df[(df["test_type"] == test_type) & (df[metric].notna())].copy()
    if sub.empty:
        continue

    pivot = (
        sub.groupby(["pair", "platform"])[metric]
           .mean()
           .unstack("platform")
           .sort_index()
    )

    plt.figure(figsize=(12, 6))
    pivot.plot(kind="bar")
    plt.ylabel(ylabel)
    plt.title(f"SEED vs Mininet: {ylabel} by Router Pair")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(PLOTS / f"compare_bar_{metric}.png")
    plt.close()

# Per-pair line charts across iterations, one file per pair+metric
for metric, (ylabel, test_type) in metrics.items():
    sub = df[(df["test_type"] == test_type) & (df[metric].notna())].copy()
    if sub.empty:
        continue

    for pair in sorted(sub["pair"].dropna().unique()):
        pair_df = sub[sub["pair"] == pair].sort_values(["platform", "iteration"])

        plt.figure(figsize=(12, 5))
        for platform in ["SEED", "Mininet"]:
            platform_df = pair_df[pair_df["platform"] == platform].sort_values("iteration")
            if not platform_df.empty:
                plt.plot(platform_df["iteration"], platform_df[metric], label=platform)

        plt.xlabel("Iteration")
        plt.ylabel(ylabel)
        plt.title(f"{ylabel} across iterations: {pair}")
        plt.legend()
        plt.tight_layout()
        plt.savefig(PLOTS / f"compare_line_{metric}_{pair}.png")
        plt.close()

# Overall platform comparison charts
for metric, (ylabel, test_type) in metrics.items():
    sub = df[(df["test_type"] == test_type) & (df[metric].notna())].copy()
    if sub.empty:
        continue

    grouped = sub.groupby("platform")[metric].mean().reindex(["SEED", "Mininet"])

    plt.figure(figsize=(7, 5))
    grouped.plot(kind="bar")
    plt.ylabel(ylabel)
    plt.title(f"Overall Mean {ylabel}: SEED vs Mininet")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(PLOTS / f"overall_bar_{metric}.png")
    plt.close()

print(f"Combined raw: {SUMMARY / 'combined_raw_all.csv'}")
print(f"Summary: {SUMMARY / 'seed_vs_mininet_summary.csv'}")
print(f"Overview: {SUMMARY / 'platform_metric_overview.csv'}")
print(f"Plots: {PLOTS}")
