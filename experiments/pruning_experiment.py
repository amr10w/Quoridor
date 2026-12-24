"""Pruning experiment: nodes/move with vs without Alpha-Beta across 20+ positions (issue #26).

Evaluates identical fixed-depth search (`depth=3` by default) on 24 diverse
Quoridor positions (Opening, Mid-game, Late-game) comparing:
  1. Without Alpha-Beta (`use_pruning=False, use_tt=False`)
  2. With Alpha-Beta (`use_pruning=True, use_tt=False`)
  3. With Alpha-Beta + Zobrist TT (`use_pruning=True, use_tt=True`)

Outputs:
  * CSV table:      experiments/results/pruning_experiment.csv
  * Chart (PNG):    experiments/results/pruning_comparison.png
  * Markdown report: docs/PRUNING_EXPERIMENT.md

Run from repository root:
    python -m experiments.pruning_experiment
    python -m experiments.pruning_experiment --depth 3 --positions 24 --workers 8
"""
import argparse
import csv
from multiprocessing import Pool
import os
import random
import statistics
import sys
import time
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ai.alphabeta_player import AlphaBetaPlayer
from ai.greedy_player import GreedyPlayer
from game import GameState

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs")
DEFAULT_CSV = os.path.join(RESULTS_DIR, "pruning_experiment.csv")
DEFAULT_CHART = os.path.join(RESULTS_DIR, "pruning_comparison.png")
DEFAULT_DOC = os.path.join(DOCS_DIR, "PRUNING_EXPERIMENT.md")

FIELDS = [
    "pos_idx", "phase", "plies", "walls_on_board", "depth",
    "no_ab_nodes", "ab_nodes", "ab_tt_nodes",
    "no_ab_s", "ab_s", "ab_tt_s",
    "ab_reduction_pct", "ab_speedup", "ab_tt_reduction_pct",
]


def _pick_realistic_move(state: GameState, rng: random.Random, greedy: GreedyPlayer):
    """Mix greedy pawn advances with occasional random legal walls to produce realistic boards."""
    moves = state.legal_moves()
    wall_moves = [m for m in moves if m[0] == "W"]
    if wall_moves and rng.random() < 0.35:
        return rng.choice(wall_moves)
    if rng.random() < 0.75:
        return greedy.choose_move(state)
    return rng.choice(moves)


def generate_positions(count: int = 24, seed: int = 2026) -> List[Tuple[int, str, int, GameState]]:
    """Build `count` deterministic, non-terminal positions across Opening, Mid-game, and Late-game."""
    rng = random.Random(seed)
    greedy = GreedyPlayer(seed=seed)

    # Split target count evenly into 3 game phases.
    per_phase = count // 3
    phase_specs = [
        ("opening", (0, 4), per_phase),
        ("midgame", (8, 16), per_phase),
        ("lategame", (18, 28), count - 2 * per_phase),
    ]

    positions: List[Tuple[int, str, int, GameState]] = []
    seen = set()
    pos_idx = 0

    for phase, (min_p, max_p), needed in phase_specs:
        collected = 0
        attempts = 0
        while collected < needed and attempts < needed * 30:
            attempts += 1
            target_plies = 0 if (phase == "opening" and collected == 0) else rng.randint(min_p, max_p)
            state = GameState()
            plies = 0
            for _ in range(target_plies):
                if state.is_terminal():
                    break
                move = _pick_realistic_move(state, rng, greedy)
                state = state.apply(move, validate=False)
                plies += 1
            if state.is_terminal() or state in seen:
                continue
            # Exclude trivial 1-ply immediate-win positions that bypass tree search.
            if any(
                state.apply(m, validate=False).winner() == state.turn
                for m in state.pawn_moves_for()
            ):
                continue
            seen.add(state)
            positions.append((pos_idx, phase, plies, state))
            pos_idx += 1
            collected += 1

    return positions


def _measure_position(task: Dict) -> Dict:
    """Measure nodes/move and wall-clock time for all 3 search modes on one position."""
    pos_idx: int = task["pos_idx"]
    phase: str = task["phase"]
    plies: int = task["plies"]
    state: GameState = task["state"]
    depth: int = task["depth"]

    no_ab = AlphaBetaPlayer(time_limit=None, max_depth=depth, use_pruning=False, use_tt=False)
    ab = AlphaBetaPlayer(time_limit=None, max_depth=depth, use_pruning=True, use_tt=False)
    ab_tt = AlphaBetaPlayer(
        time_limit=None, max_depth=depth, use_pruning=True, use_tt=True, clear_tt_per_move=True
    )

    t0 = time.perf_counter()
    no_ab.choose_move(state)
    t_no_ab = time.perf_counter() - t0

    t0 = time.perf_counter()
    ab.choose_move(state)
    t_ab = time.perf_counter() - t0

    t0 = time.perf_counter()
    ab_tt.choose_move(state)
    t_ab_tt = time.perf_counter() - t0

    n0 = no_ab.nodes_searched
    n1 = ab.nodes_searched
    n2 = ab_tt.nodes_searched

    ab_red = 100.0 * (1.0 - n1 / n0) if n0 else 0.0
    ab_tt_red = 100.0 * (1.0 - n2 / n0) if n0 else 0.0
    speedup = t_no_ab / t_ab if t_ab > 0 else 0.0

    return {
        "pos_idx": pos_idx,
        "phase": phase,
        "plies": plies,
        "walls_on_board": len(state.walls),
        "depth": depth,
        "no_ab_nodes": n0,
        "ab_nodes": n1,
        "ab_tt_nodes": n2,
        "no_ab_s": round(t_no_ab, 4),
        "ab_s": round(t_ab, 4),
        "ab_tt_s": round(t_ab_tt, 4),
        "ab_reduction_pct": round(ab_red, 2),
        "ab_speedup": round(speedup, 2),
        "ab_tt_reduction_pct": round(ab_tt_red, 2),
    }


def write_csv(rows: List[Dict], path: str) -> None:
    """Write per-position experiment results to `path`."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def plot_results(rows: List[Dict], out_path: str) -> None:
    """Generate a two-panel matplotlib comparison chart and save to `out_path`."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    depth = rows[0]["depth"]
    indices = [r["pos_idx"] + 1 for r in rows]
    no_ab = [r["no_ab_nodes"] for r in rows]
    ab = [r["ab_nodes"] for r in rows]
    ab_tt = [r["ab_tt_nodes"] for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw={"width_ratios": [1.7, 1.0]})
    fig.patch.set_facecolor("white")

    # Left panel: per-position nodes searched (log scale)
    width = 0.28
    ax1.bar([x - width for x in indices], no_ab, width=width, label="Without Alpha-Beta", color="#e05a47")
    ax1.bar(indices, ab, width=width, label="With Alpha-Beta", color="#2a9d8f")
    ax1.bar([x + width for x in indices], ab_tt, width=width, label="Alpha-Beta + Zobrist TT", color="#264653")
    ax1.set_yscale("log")
    ax1.set_title(f"Nodes Searched per Move across {len(rows)} Positions (Fixed Depth {depth})")
    ax1.set_xlabel("Position Index (1–8 Opening, 9–16 Mid-game, 17–24 Late-game)")
    ax1.set_ylabel("Nodes Searched (log scale)")
    ax1.set_xticks(indices)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend()

    # Right panel: average nodes per phase
    phases = ["opening", "midgame", "lategame"]
    phase_labels = ["Opening", "Mid-game", "Late-game"]
    p_no_ab = [statistics.mean(r["no_ab_nodes"] for r in rows if r["phase"] == p) for p in phases]
    p_ab = [statistics.mean(r["ab_nodes"] for r in rows if r["phase"] == p) for p in phases]
    p_ab_tt = [statistics.mean(r["ab_tt_nodes"] for r in rows if r["phase"] == p) for p in phases]

    px = list(range(len(phases)))
    bw = 0.25
    b1 = ax2.bar([x - bw for x in px], p_no_ab, width=bw, label="No Alpha-Beta", color="#e05a47")
    b2 = ax2.bar(px, p_ab, width=bw, label="Alpha-Beta", color="#2a9d8f")
    b3 = ax2.bar([x + bw for x in px], p_ab_tt, width=bw, label="Alpha-Beta + TT", color="#264653")
    ax2.set_yscale("log")
    ax2.set_title(f"Average Nodes/Move by Game Phase (Depth {depth})")
    ax2.set_xticks(px)
    ax2.set_xticklabels(phase_labels)
    ax2.set_ylabel("Mean Nodes Searched (log scale)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend()

    for idx, (v0, v1) in enumerate(zip(p_no_ab, p_ab)):
        red = 100.0 * (1.0 - v1 / v0) if v0 else 0.0
        ax2.text(idx, v1 * 1.15, f"-{red:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#1d6f63")

    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def write_markdown_report(rows: List[Dict], csv_rel: str, chart_rel: str, out_path: str) -> None:
    """Write a formatted Markdown summary and per-position table to `out_path`."""
    depth = rows[0]["depth"]
    mean_no_ab = statistics.mean(r["no_ab_nodes"] for r in rows)
    mean_ab = statistics.mean(r["ab_nodes"] for r in rows)
    mean_ab_tt = statistics.mean(r["ab_tt_nodes"] for r in rows)
    med_no_ab = statistics.median(r["no_ab_nodes"] for r in rows)
    med_ab = statistics.median(r["ab_nodes"] for r in rows)
    mean_t_no_ab = statistics.mean(r["no_ab_s"] for r in rows)
    mean_t_ab = statistics.mean(r["ab_s"] for r in rows)
    mean_t_ab_tt = statistics.mean(r["ab_tt_s"] for r in rows)
    overall_ab_red = 100.0 * (1.0 - mean_ab / mean_no_ab)
    overall_tt_red = 100.0 * (1.0 - mean_ab_tt / mean_no_ab)
    overall_speedup = mean_t_no_ab / mean_t_ab if mean_t_ab > 0 else 0.0
    overall_tt_speedup = mean_t_no_ab / mean_t_ab_tt if mean_t_ab_tt > 0 else 0.0

    lines = [
        f"# Alpha-Beta Pruning Experiment (Issue #26)",
        "",
        f"Comparison of **nodes searched per move** and **wall-clock time** at fixed **depth {depth}** across **{len(rows)} deterministic Quoridor positions** (8 Opening, 8 Mid-game, 8 Late-game), with identical move ordering and wall pruning (`time_limit=None`).",
        "",
        f"![Alpha-Beta Pruning Comparison](../{chart_rel})",
        "",
        "## Overall Summary",
        "",
        "| Search Mode | Mean Nodes/Move | Median Nodes/Move | Node Reduction vs. No AB | Mean Time/Move (s) | Speedup |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
        f"| Without Alpha-Beta | {mean_no_ab:,.1f} | {med_no_ab:,.1f} | — | {mean_t_no_ab:.3f}s | 1.00× |",
        f"| **With Alpha-Beta** | **{mean_ab:,.1f}** | **{med_ab:,.1f}** | **-{overall_ab_red:.1f}%** | **{mean_t_ab:.3f}s** | **{overall_speedup:.2f}×** |",
        f"| **Alpha-Beta + Zobrist TT** | **{mean_ab_tt:,.1f}** | **{statistics.median(r['ab_tt_nodes'] for r in rows):,.1f}** | **-{overall_tt_red:.1f}%** | **{mean_t_ab_tt:.3f}s** | **{overall_tt_speedup:.2f}×** |",
        "",
        "## Per-Position Results",
        "",
        f"Full CSV: [`{csv_rel}`](../{csv_rel})",
        "",
        "| # | Phase | Plies | Walls | No AB Nodes | AB Nodes | AB+TT Nodes | AB Reduction | AB Speedup |",
        "| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        lines.append(
            f"| {r['pos_idx'] + 1} | {r['phase']} | {r['plies']} | {r['walls_on_board']} "
            f"| {r['no_ab_nodes']:,} | {r['ab_nodes']:,} | {r['ab_tt_nodes']:,} "
            f"| -{r['ab_reduction_pct']:.1f}% | {r['ab_speedup']:.2f}× |"
        )

    lines.append("")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for the fixed-depth Alpha-Beta pruning experiment."""
    ap = argparse.ArgumentParser(description="Quoridor Alpha-Beta pruning experiment (issue #26)")
    ap.add_argument("--depth", type=int, default=3, help="fixed search depth (default 3)")
    ap.add_argument("--positions", type=int, default=24, help="number of positions >= 20 (default 24)")
    ap.add_argument("--seed", type=int, default=2026, help="RNG seed for position generation (default 2026)")
    ap.add_argument(
        "--workers",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        help="parallel worker processes (default: half of CPU cores)",
    )
    ap.add_argument("--csv", default=DEFAULT_CSV, help="output CSV path")
    ap.add_argument("--chart", default=DEFAULT_CHART, help="output PNG chart path")
    ap.add_argument("--doc", default=DEFAULT_DOC, help="output Markdown report path")
    args = ap.parse_args(argv)

    positions = generate_positions(count=args.positions, seed=args.seed)
    tasks = [
        {"pos_idx": idx, "phase": phase, "plies": plies, "state": st, "depth": args.depth}
        for idx, phase, plies, st in positions
    ]
    print(f"Running pruning experiment: {len(tasks)} positions at fixed depth {args.depth} ({args.workers} workers)...")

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
        csv_rel="experiments/results/pruning_experiment.csv",
        chart_rel="experiments/results/pruning_comparison.png",
        out_path=args.doc,
    )

    mean_no_ab = statistics.mean(r["no_ab_nodes"] for r in rows)
    mean_ab = statistics.mean(r["ab_nodes"] for r in rows)
    mean_tt = statistics.mean(r["ab_tt_nodes"] for r in rows)
    red = 100.0 * (1.0 - mean_ab / mean_no_ab)
    red_tt = 100.0 * (1.0 - mean_tt / mean_no_ab)
    print(f"\nMean nodes/move (depth {args.depth}, {len(rows)} positions):")
    print(f"  Without Alpha-Beta : {mean_no_ab:,.1f}")
    print(f"  With Alpha-Beta    : {mean_ab:,.1f}  (-{red:.1f}%)")
    print(f"  Alpha-Beta + TT    : {mean_tt:,.1f}  (-{red_tt:.1f}%)")
    print(f"\nSaved:\n  CSV  : {args.csv}\n  Chart: {args.chart}\n  Doc  : {args.doc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
