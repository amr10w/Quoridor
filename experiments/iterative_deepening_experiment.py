"""Iterative deepening experiment: average depth reached in 2s (issue #27).

Measures deepest fully completed iterative-deepening depth reached within the
2.0-second deadline across 30 diverse Quoridor positions (10 Opening, 10 Mid-game,
10 Late-game) for both:
  1. Hard AI (Alpha-Beta, `use_tt=False`)
  2. Hard AI + Zobrist TT (`use_tt=True`, cleared per move for isolated measurement)

Outputs:
  * CSV table:       experiments/results/iterative_deepening.csv
  * Chart (PNG):     experiments/results/iterative_deepening_depth.png
  * Markdown report: docs/ITERATIVE_DEEPENING_EXPERIMENT.md

Run from repository root:
    python -m experiments.iterative_deepening_experiment
    python -m experiments.iterative_deepening_experiment --positions 30 --time-limit 2.0 --workers 6
"""
import argparse
import csv
from multiprocessing import Pool
import os
import statistics
import sys
import time
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ai.alphabeta_player import AlphaBetaPlayer
from game import GameState

from .pruning_experiment import generate_positions

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs")
DEFAULT_CSV = os.path.join(RESULTS_DIR, "iterative_deepening.csv")
DEFAULT_CHART = os.path.join(RESULTS_DIR, "iterative_deepening_depth.png")
DEFAULT_DOC = os.path.join(DOCS_DIR, "ITERATIVE_DEEPENING_EXPERIMENT.md")

FIELDS = [
    "pos_idx", "phase", "plies", "walls_on_board", "time_limit_s",
    "ab_depth", "ab_nodes", "ab_time_s",
    "tt_depth", "tt_nodes", "tt_time_s",
]


def _measure_position(task: Dict) -> Dict:
    """Measure completed depth, nodes, and elapsed time within `time_limit` on one position."""
    pos_idx: int = task["pos_idx"]
    phase: str = task["phase"]
    plies: int = task["plies"]
    state: GameState = task["state"]
    time_limit: float = task["time_limit"]

    ab = AlphaBetaPlayer(time_limit=time_limit, use_pruning=True, use_tt=False)
    ab_tt = AlphaBetaPlayer(
        time_limit=time_limit,
        use_pruning=True,
        use_tt=True,
        clear_tt_per_move=True,
    )

    t0 = time.perf_counter()
    ab.choose_move(state)
    t_ab = time.perf_counter() - t0

    t0 = time.perf_counter()
    ab_tt.choose_move(state)
    t_tt = time.perf_counter() - t0

    return {
        "pos_idx": pos_idx,
        "phase": phase,
        "plies": plies,
        "walls_on_board": len(state.walls),
        "time_limit_s": time_limit,
        "ab_depth": ab.last_depth,
        "ab_nodes": ab.nodes_searched,
        "ab_time_s": round(t_ab, 4),
        "tt_depth": ab_tt.last_depth,
        "tt_nodes": ab_tt.nodes_searched,
        "tt_time_s": round(t_tt, 4),
    }


def write_csv(rows: List[Dict], path: str) -> None:
    """Write per-position iterative-deepening metrics to `path`."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def plot_results(rows: List[Dict], out_path: str) -> None:
    """Create a 2-panel chart showing depth reached per position and average depth by phase."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    time_limit = rows[0]["time_limit_s"]
    indices = [r["pos_idx"] + 1 for r in rows]
    ab_depths = [r["ab_depth"] for r in rows]
    tt_depths = [r["tt_depth"] for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.7, 1.0]})
    fig.patch.set_facecolor("white")

    # Left panel: completed depth per position
    w = 0.36
    ax1.bar([x - w / 2 for x in indices], ab_depths, width=w, label="Hard (Alpha-Beta)", color="#2a9d8f")
    ax1.bar([x + w / 2 for x in indices], tt_depths, width=w, label="Hard (Alpha-Beta + TT)", color="#264653")
    mean_ab = statistics.mean(ab_depths)
    mean_tt = statistics.mean(tt_depths)
    ax1.axhline(mean_ab, color="#2a9d8f", linestyle="--", linewidth=1.3, label=f"AB Mean ({mean_ab:.2f})")
    ax1.axhline(mean_tt, color="#e76f51", linestyle=":", linewidth=1.5, label=f"AB+TT Mean ({mean_tt:.2f})")
    ax1.set_title(f"Completed Iterative-Deepening Depth in {time_limit:.1f}s ({len(rows)} Positions)")
    ax1.set_xlabel("Position Index (Opening / Mid-game / Late-game)")
    ax1.set_ylabel("Deepest Completed Depth")
    ax1.set_xticks(indices)
    ax1.set_ylim(0, max(max(ab_depths), max(tt_depths)) + 1.2)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend()

    # Right panel: mean depth by game phase
    phases = ["opening", "midgame", "lategame"]
    labels = ["Opening", "Mid-game", "Late-game"]
    p_ab = [statistics.mean(r["ab_depth"] for r in rows if r["phase"] == p) for p in phases]
    p_tt = [statistics.mean(r["tt_depth"] for r in rows if r["phase"] == p) for p in phases]

    px = list(range(len(phases)))
    bw = 0.32
    ax2.bar([x - bw / 2 for x in px], p_ab, width=bw, label="Alpha-Beta", color="#2a9d8f")
    ax2.bar([x + bw / 2 for x in px], p_tt, width=bw, label="Alpha-Beta + TT", color="#264653")
    ax2.set_title(f"Average Depth Reached by Phase ({time_limit:.1f}s Budget)")
    ax2.set_xticks(px)
    ax2.set_xticklabels(labels)
    ax2.set_ylabel("Mean Completed Depth")
    ax2.set_ylim(0, max(max(p_ab), max(p_tt)) + 1.2)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend()

    for idx, (v1, v2) in enumerate(zip(p_ab, p_tt)):
        ax2.text(idx - bw / 2, v1 + 0.08, f"{v1:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax2.text(idx + bw / 2, v2 + 0.08, f"{v2:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def write_markdown_report(rows: List[Dict], csv_rel: str, chart_rel: str, out_path: str) -> None:
    """Write a formatted Markdown summary table and per-position log to `out_path`."""
    tl = rows[0]["time_limit_s"]
    ab_depths = [r["ab_depth"] for r in rows]
    tt_depths = [r["tt_depth"] for r in rows]
    ab_times = [r["ab_time_s"] for r in rows]
    tt_times = [r["tt_time_s"] for r in rows]

    lines = [
        "# Iterative Deepening Depth Experiment (Issue #27)",
        "",
        f"Measured deepest fully completed search depth within a **{tl:.1f}-second deadline** across **{len(rows)} non-trivial Quoridor positions** (Opening, Mid-game, Late-game).",
        "",
        f"![Iterative Deepening Depth Chart](../{chart_rel})",
        "",
        "## Overall Summary",
        "",
        "| Configuration | Mean Depth | Median Depth | Min / Max Depth | Mean Nodes/Move | Max Move Time |",
        "| :--- | ---: | ---: | :---: | ---: | ---: |",
        f"| **Hard (Alpha-Beta)** | **{statistics.mean(ab_depths):.2f}** | {statistics.median(ab_depths):.1f} | {min(ab_depths)} / {max(ab_depths)} | {statistics.mean(r['ab_nodes'] for r in rows):,.0f} | {max(ab_times):.3f}s |",
        f"| **Hard (Alpha-Beta + Zobrist TT)** | **{statistics.mean(tt_depths):.2f}** | {statistics.median(tt_depths):.1f} | {min(tt_depths)} / {max(tt_depths)} | {statistics.mean(r['tt_nodes'] for r in rows):,.0f} | {max(tt_times):.3f}s |",
        "",
        "## Average Depth by Game Phase",
        "",
        "| Phase | Positions | AB Mean Depth | AB+TT Mean Depth | AB Mean Nodes | AB+TT Mean Nodes |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]

    for phase, label in (("opening", "Opening"), ("midgame", "Mid-game"), ("lategame", "Late-game")):
        subset = [r for r in rows if r["phase"] == phase]
        if subset:
            lines.append(
                f"| {label} | {len(subset)} "
                f"| {statistics.mean(r['ab_depth'] for r in subset):.2f} "
                f"| {statistics.mean(r['tt_depth'] for r in subset):.2f} "
                f"| {statistics.mean(r['ab_nodes'] for r in subset):,.0f} "
                f"| {statistics.mean(r['tt_nodes'] for r in subset):,.0f} |"
            )

    lines.extend([
        "",
        "## Per-Position Results",
        "",
        f"Full CSV: [`{csv_rel}`](../{csv_rel})",
        "",
        "| # | Phase | Plies | Walls | AB Depth | AB Nodes | AB Time (s) | AB+TT Depth | AB+TT Nodes | AB+TT Time (s) |",
        "| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in rows:
        lines.append(
            f"| {r['pos_idx'] + 1} | {r['phase']} | {r['plies']} | {r['walls_on_board']} "
            f"| {r['ab_depth']} | {r['ab_nodes']:,} | {r['ab_time_s']:.3f} "
            f"| {r['tt_depth']} | {r['tt_nodes']:,} | {r['tt_time_s']:.3f} |"
        )

    lines.append("")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for the 2-second iterative deepening depth experiment."""
    ap = argparse.ArgumentParser(description="Quoridor iterative deepening depth experiment (issue #27)")
    ap.add_argument("--positions", type=int, default=30, help="number of positions to measure (default 30)")
    ap.add_argument("--time-limit", type=float, default=2.0, help="per-move deadline in seconds (default 2.0)")
    ap.add_argument("--seed", type=int, default=2026, help="RNG seed for position generation (default 2026)")
    ap.add_argument(
        "--workers",
        type=int,
        default=max(1, min(6, (os.cpu_count() or 2) // 2)),
        help="parallel worker processes (default: min(6, cores // 2))",
    )
    ap.add_argument("--csv", default=DEFAULT_CSV, help="output CSV path")
    ap.add_argument("--chart", default=DEFAULT_CHART, help="output PNG chart path")
    ap.add_argument("--doc", default=DEFAULT_DOC, help="output Markdown report path")
    args = ap.parse_args(argv)

    positions = generate_positions(count=args.positions, seed=args.seed)
    tasks = [
        {
            "pos_idx": idx,
            "phase": phase,
            "plies": plies,
            "state": st,
            "time_limit": args.time_limit,
        }
        for idx, phase, plies, st in positions
    ]
    print(
        f"Running iterative deepening experiment: {len(tasks)} positions, "
        f"time_limit={args.time_limit:.2f}s ({args.workers} workers)..."
    )

    if args.workers <= 1:
        rows = [_measure_position(t) for t in tasks]
    else:
        pool = Pool(args.workers)
        try:
            rows = list(pool.imap_unordered(_measure_position, tasks))
            pool.close()
            pool.join()
            pool = None
        finally:
            if pool is not None:
                pool.terminate()
                pool.join()

    rows.sort(key=lambda r: r["pos_idx"])
    write_csv(rows, args.csv)
    plot_results(rows, args.chart)
    write_markdown_report(
        rows,
        csv_rel="experiments/results/iterative_deepening.csv",
        chart_rel="experiments/results/iterative_deepening_depth.png",
        out_path=args.doc,
    )

    print(f"\nAverage depth reached in {args.time_limit:.1f}s ({len(rows)} positions):")
    print(f"  Hard (Alpha-Beta)      : {statistics.mean(r['ab_depth'] for r in rows):.2f} (max time {max(r['ab_time_s'] for r in rows):.3f}s)")
    print(f"  Hard (Alpha-Beta + TT) : {statistics.mean(r['tt_depth'] for r in rows):.2f} (max time {max(r['tt_time_s'] for r in rows):.3f}s)")
    print(f"\nSaved:\n  CSV  : {args.csv}\n  Chart: {args.chart}\n  Doc  : {args.doc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
