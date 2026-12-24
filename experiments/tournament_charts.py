"""Generate win-rate tables, matplotlib charts, and target checks from tournament CSVs (issue #28).

Reads `experiments/results/tournament.csv` (or any CSV produced by
`experiments/run_tornament.py` / `experiments/run_match.py`), computes real
win-rate and timing statistics, checks strength targets (Hard vs Random >= 90%,
Hard vs Greedy >= 70%), and outputs:
  * Chart (PNG):     experiments/results/tournament_win_rates.png
  * Markdown report: docs/TOURNAMENT_RESULTS.md

Run from repository root (re-run anytime after adding more tournament games):
    python -m experiments.tournament_charts
    python -m experiments.tournament_charts --csv experiments/results/tournament.csv
"""
import argparse
import csv
import os
import statistics
import sys
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs")
DEFAULT_CSV = os.path.join(RESULTS_DIR, "tournament.csv")
DEFAULT_CHART = os.path.join(RESULTS_DIR, "tournament_win_rates.png")
DEFAULT_DOC = os.path.join(DOCS_DIR, "TOURNAMENT_RESULTS.md")

# Strength targets from the project brief (pairing_name -> (target_side, target_pct)).
STRENGTH_TARGETS = {
    "random_vs_hard": ("b", 90.0),
    "greedy_vs_hard": ("b", 70.0),
}

DISPLAY_LABELS = {
    "random_vs_hard": "Hard vs Random",
    "greedy_vs_hard": "Hard vs Greedy (Easy)",
    "medium_vs_hard": "Hard vs Medium",
    "greedy_vs_medium": "Medium vs Greedy (Easy)",
}


def load_tournament_stats(csv_path: str) -> Dict[str, Dict]:
    """Aggregate real win rates, plies, and timing stats per pairing from `csv_path`."""
    stats: Dict[str, Dict] = {}
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            pairing = r["pairing"]
            s = stats.setdefault(
                pairing,
                {
                    "pairing": pairing,
                    "a_key": r["a_key"],
                    "b_key": r["b_key"],
                    "n": 0,
                    "a_wins": 0,
                    "b_wins": 0,
                    "draws": 0,
                    "illegal_moves": 0,
                    "plies": [],
                    "a_max_s": 0.0,
                    "b_max_s": 0.0,
                    "a_avg_list": [],
                    "b_avg_list": [],
                },
            )
            s["n"] += 1
            if r["winner"] == "a":
                s["a_wins"] += 1
            elif r["winner"] == "b":
                s["b_wins"] += 1
            else:
                s["draws"] += 1
            if r["end_reason"] == "illegal_move":
                s["illegal_moves"] += 1
            s["plies"].append(int(r["plies"]))

            p0_max, p1_max = float(r["p0_max_s"]), float(r["p1_max_s"])
            p0_avg, p1_avg = float(r["p0_avg_s"]), float(r["p1_avg_s"])
            if r["p0_key"] == r["a_key"]:
                s["a_max_s"] = max(s["a_max_s"], p0_max)
                s["b_max_s"] = max(s["b_max_s"], p1_max)
                s["a_avg_list"].append(p0_avg)
                s["b_avg_list"].append(p1_avg)
            else:
                s["b_max_s"] = max(s["b_max_s"], p0_max)
                s["a_max_s"] = max(s["a_max_s"], p1_max)
                s["b_avg_list"].append(p0_avg)
                s["a_avg_list"].append(p1_avg)

    for s in stats.values():
        n = s["n"]
        s["a_rate"] = 100.0 * (s["a_wins"] + 0.5 * s["draws"]) / n if n else 0.0
        s["b_rate"] = 100.0 * (s["b_wins"] + 0.5 * s["draws"]) / n if n else 0.0
        s["avg_plies"] = statistics.mean(s["plies"]) if s["plies"] else 0.0
        s["a_avg_s"] = statistics.mean(s["a_avg_list"]) if s["a_avg_list"] else 0.0
        s["b_avg_s"] = statistics.mean(s["b_avg_list"]) if s["b_avg_list"] else 0.0

    return stats


def evaluate_targets(stats: Dict[str, Dict]) -> List[Dict]:
    """Check strength targets against real observed rates, flagging any missed target."""
    checks: List[Dict] = []
    for pairing, (side, target_pct) in STRENGTH_TARGETS.items():
        if pairing not in stats:
            continue
        s = stats[pairing]
        observed = s["b_rate"] if side == "b" else s["a_rate"]
        checks.append({
            "pairing": pairing,
            "label": DISPLAY_LABELS.get(pairing, pairing),
            "games": s["n"],
            "observed_pct": observed,
            "target_pct": target_pct,
            "met": observed >= target_pct,
        })
    return checks


def plot_tournament(stats: Dict[str, Dict], out_path: str) -> None:
    """Create a 2-panel matplotlib figure of win rates and game length / timing."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    ordered = [
        p for p in ("random_vs_hard", "greedy_vs_hard", "medium_vs_hard", "greedy_vs_medium")
        if p in stats
    ] + [p for p in sorted(stats) if p not in ("random_vs_hard", "greedy_vs_hard", "medium_vs_hard", "greedy_vs_medium")]

    labels = [f"{DISPLAY_LABELS.get(p, p)}\n(n={stats[p]['n']})" for p in ordered]
    b_rates = [stats[p]["b_rate"] for p in ordered]
    a_rates = [stats[p]["a_rate"] for p in ordered]
    avg_plies = [stats[p]["avg_plies"] for p in ordered]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.4, 1.0]})
    fig.patch.set_facecolor("white")

    # Left panel: stronger-side (B) win rate with target reference lines
    x = list(range(len(ordered)))
    colors = ["#264653", "#2a9d8f", "#457b9d", "#e9c46a"][: len(ordered)]
    bars = ax1.bar(x, b_rates, width=0.55, color=colors, edgecolor="#1d3557", linewidth=0.8)
    ax1.axhline(90.0, color="#e63946", linestyle="--", linewidth=1.2, label="Hard vs Random target (90%)")
    ax1.axhline(70.0, color="#f4a261", linestyle=":", linewidth=1.5, label="Hard vs Greedy target (70%)")
    ax1.set_ylim(0, 112)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylabel("Win Rate (%)")
    ax1.set_title("Tournament Win Rates (Stronger Side %)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="lower right", fontsize=8.5)

    for bar, p in zip(bars, ordered):
        s = stats[p]
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2.0,
            f"{s['b_rate']:.1f}%\n({s['b_wins']}/{s['n']})",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    # Right panel: average game length (plies) per pairing
    bars2 = ax2.bar(x, avg_plies, width=0.52, color="#457b9d", edgecolor="#1d3557", linewidth=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylabel("Average Plies per Game")
    ax2.set_title("Average Game Length by Pairing")
    ax2.set_ylim(0, max(avg_plies, default=20) * 1.25)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    for bar, val in zip(bars2, avg_plies):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            val + max(avg_plies, default=10) * 0.03,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def write_markdown_report(
    stats: Dict[str, Dict],
    csv_rel: str,
    chart_rel: str,
    out_path: str,
) -> None:
    """Write real tournament win-rate tables and target checks to `out_path`."""
    total_games = sum(s["n"] for s in stats.values())
    total_illegal = sum(s["illegal_moves"] for s in stats.values())
    targets = evaluate_targets(stats)
    missed = [t for t in targets if not t["met"]]

    lines = [
        "# Tournament Results & Win-Rate Analysis (Issue #28)",
        "",
        f"Generated from real match data in [`{csv_rel}`](../{csv_rel}) (**{total_games} completed games**, **{total_illegal} illegal moves**). Re-run `python -m experiments.tournament_charts` anytime after additional tournament games are appended.",
        "",
        f"![Tournament Win Rates](../{chart_rel})",
        "",
        "## Win-Rate Table",
        "",
        "| Pairing (A vs B) | Games | A Wins | B Wins | Draws | A Win % | B Win % | Avg Plies | B Max Move (s) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for pairing in sorted(stats):
        s = stats[pairing]
        lines.append(
            f"| `{pairing}` ({s['a_key']} vs {s['b_key']}) | {s['n']} "
            f"| {s['a_wins']} | {s['b_wins']} | {s['draws']} "
            f"| {s['a_rate']:.1f}% | **{s['b_rate']:.1f}%** "
            f"| {s['avg_plies']:.1f} | {s['b_max_s']:.3f}s |"
        )

    lines.extend([
        "",
        "## Strength Targets Check",
        "",
        "| Target | Games | Observed | Goal | Status |",
        "| :--- | ---: | ---: | ---: | :---: |",
    ])
    for t in targets:
        status = "MET" if t["met"] else "MISSED — tuning round needed"
        lines.append(
            f"| {t['label']} | {t['games']} | **{t['observed_pct']:.1f}%** | >= {t['target_pct']:.0f}% | {status} |"
        )

    lines.append("")
    if missed:
        lines.append("> **Action required:** One or more targets were missed; run `python -m experiments.tune_weights` for a tuning round and report both pre- and post-tuning numbers.")
    else:
        lines.append("> All strength targets are currently **MET** on the recorded games (no extra tuning round required unless full 50-game totals drop below target).")
    lines.append("")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for generating tournament charts and win-rate tables."""
    ap = argparse.ArgumentParser(description="Generate Quoridor tournament charts and tables (issue #28)")
    ap.add_argument("--csv", default=DEFAULT_CSV, help="input tournament CSV path")
    ap.add_argument("--chart", default=DEFAULT_CHART, help="output PNG chart path")
    ap.add_argument("--doc", default=DEFAULT_DOC, help="output Markdown report path")
    args = ap.parse_args(argv)

    if not os.path.exists(args.csv):
        print(f"error: CSV not found: {args.csv}", file=sys.stderr)
        return 1

    stats = load_tournament_stats(args.csv)
    if not stats:
        print(f"error: CSV has no game rows: {args.csv}", file=sys.stderr)
        return 1

    plot_tournament(stats, args.chart)
    write_markdown_report(
        stats,
        csv_rel="experiments/results/tournament.csv",
        chart_rel="experiments/results/tournament_win_rates.png",
        out_path=args.doc,
    )

    print(f"Generated tournament chart & report from {args.csv} ({sum(s['n'] for s in stats.values())} games):")
    for pairing in sorted(stats):
        s = stats[pairing]
        print(f"  {pairing:20s}: n={s['n']:3d} | A={s['a_rate']:5.1f}% | B={s['b_rate']:5.1f}% | avg_plies={s['avg_plies']:.1f}")
    print(f"\nSaved:\n  Chart: {args.chart}\n  Doc  : {args.doc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
