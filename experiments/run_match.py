"""Headless match runner between any two registered Quoridor AI players (issue #13).

Run from the repository root:

    python -m experiments.run_match random greedy --games 50 --seed 42 --workers 4
    python -m experiments.run_match greedy medium --games 20 --out experiments/results/g_vs_m.csv
    python -m experiments.run_match --summary experiments/results/random_vs_greedy.csv

Features:
  * Alternating sides: even game indices put `player_a` as P0; odd indices put `player_b` as P0.
  * Seeded RNG: deterministic per-game seeds derived from `(pairing, game_idx, base_seed)`.
  * Resumable CSV: flushes one row per finished game and skips completed `game_idx` on restart.
  * Parallel execution: runs games concurrently across `--workers` worker processes.
"""
import argparse
import csv
from datetime import datetime
from multiprocessing import Pool
import os
import sys
from typing import Dict, List, Optional, Set, Tuple
import zlib

import ai  # noqa: F401  (importing the package runs the @register decorators)
from ai.registry import available_players, create_player

from .arena import DEFAULT_MAX_PLIES, play_game

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")

FIELDS = [
    "pairing", "game_idx", "a_key", "b_key", "p0_key", "p1_key",
    "winner", "winner_key", "end_reason", "plies",
    "p0_max_s", "p0_avg_s", "p1_max_s", "p1_avg_s", "timestamp",
]


def pairing_name(a_key: str, b_key: str) -> str:
    """Return canonical pairing label `<a_key>_vs_<b_key>`."""
    return f"{a_key}_vs_{b_key}"


def _make_player(key: str, seed: int):
    """Instantiate a registered player, passing `seed` when its constructor accepts it."""
    try:
        return create_player(key, seed=seed)
    except TypeError:
        return create_player(key)


def _play_one(task: Dict) -> Dict:
    """Play a single headless game in a worker process and return one CSV row dict."""
    a_key: str = task["a_key"]
    b_key: str = task["b_key"]
    idx: int = task["game_idx"]
    pair_label = pairing_name(a_key, b_key)

    # Alternate first-mover advantage across games.
    a_is_p0 = (idx % 2 == 0)
    p0_key, p1_key = (a_key, b_key) if a_is_p0 else (b_key, a_key)

    base = zlib.crc32(f"{pair_label}:{idx}:{task['seed']}".encode())
    p0 = _make_player(p0_key, base)
    p1 = _make_player(p1_key, base + 1)

    res = play_game(p0, p1, max_plies=task["max_plies"])

    if res.winner is None:
        winner, winner_key = "draw", ""
    else:
        winner_key = p0_key if res.winner == 0 else p1_key
        winner = "a" if winner_key == a_key else "b"

    return {
        "pairing": pair_label,
        "game_idx": idx,
        "a_key": a_key,
        "b_key": b_key,
        "p0_key": p0_key,
        "p1_key": p1_key,
        "winner": winner,
        "winner_key": winner_key,
        "end_reason": res.reason,
        "plies": res.plies,
        "p0_max_s": f"{res.max_move_s[0]:.4f}",
        "p0_avg_s": f"{res.avg_move_s[0]:.4f}",
        "p1_max_s": f"{res.max_move_s[1]:.4f}",
        "p1_avg_s": f"{res.avg_move_s[1]:.4f}",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


def load_done(path: str, pair_label: str) -> Set[int]:
    """Return the set of `game_idx` already recorded for `pair_label` in `path`."""
    if not os.path.exists(path):
        return set()
    done: Set[int] = set()
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row.get("pairing") == pair_label:
                done.add(int(row["game_idx"]))
    return done


def _open_writer(path: str):
    """Open `path` in append mode and write the CSV header if the file is new/empty."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    f = open(path, "a", newline="")
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    if is_new:
        writer.writeheader()
        f.flush()
    return f, writer


def summarize_csv(path: str) -> Dict[str, Dict]:
    """Aggregate win/draw counts and win rates per pairing from a results CSV."""
    stats: Dict[str, Dict] = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            s = stats.setdefault(
                r["pairing"],
                {"a": r["a_key"], "b": r["b_key"], "n": 0, "aw": 0, "bw": 0, "d": 0},
            )
            s["n"] += 1
            if r["winner"] == "a":
                s["aw"] += 1
            elif r["winner"] == "b":
                s["bw"] += 1
            else:
                s["d"] += 1
    for s in stats.values():
        s["a_rate"] = 100.0 * (s["aw"] + 0.5 * s["d"]) / s["n"] if s["n"] else 0.0
        s["b_rate"] = 100.0 * (s["bw"] + 0.5 * s["d"]) / s["n"] if s["n"] else 0.0
    return stats


def print_summary(path: str) -> None:
    """Print a formatted win-rate table for all pairings stored in `path`."""
    stats = summarize_csv(path)
    print(f"\n{'pairing':<22}{'games':>6}  {'A wins':>7}{'B wins':>8}{'draws':>7}   A rate   B rate")
    for name in sorted(stats):
        s = stats[name]
        print(
            f"{name:<22}{s['n']:>6}  {s['aw']:>7}{s['bw']:>8}{s['d']:>7}"
            f"  {s['a_rate']:6.1f}%  {s['b_rate']:6.1f}%"
        )


def run_match(
    a_key: str,
    b_key: str,
    *,
    games: int = 50,
    seed: int = 0,
    workers: int = 1,
    max_plies: int = DEFAULT_MAX_PLIES,
    out_path: Optional[str] = None,
    quiet: bool = False,
) -> Dict:
    """Run a resumable, side-alternating headless match between `a_key` and `b_key`."""
    valid = set(available_players())
    for key in (a_key, b_key):
        if key not in valid:
            raise ValueError(f"unknown player '{key}'. Available: {sorted(valid)}")
    if games < 1:
        raise ValueError("games must be at least 1")
    if workers < 1:
        raise ValueError("workers must be at least 1")

    pair_label = pairing_name(a_key, b_key)
    out = out_path or os.path.join(RESULTS_DIR, f"{pair_label}.csv")
    done = load_done(out, pair_label)

    tasks = [
        {
            "a_key": a_key,
            "b_key": b_key,
            "game_idx": idx,
            "seed": seed,
            "max_plies": max_plies,
        }
        for idx in range(games)
        if idx not in done
    ]

    if not quiet:
        print(
            f"match: {pair_label} -> {out}\n"
            f"workers={workers}, seed={seed}, {len(done)} already done, {len(tasks)} to play"
        )

    if tasks:
        f, writer = _open_writer(out)
        pool = None
        try:
            if workers == 1:
                results = map(_play_one, tasks)
            else:
                pool = Pool(workers)
                results = pool.imap_unordered(_play_one, tasks)
            for i, row in enumerate(results, 1):
                writer.writerow(row)
                f.flush()
                if not quiet:
                    print(
                        f"[{i}/{len(tasks)}] {row['pairing']} game {row['game_idx']} "
                        f"({row['p0_key']} vs {row['p1_key']}): "
                        f"{row['winner']} ({row['end_reason']}, {row['plies']} plies)"
                    )
            if pool is not None:
                pool.close()
                pool.join()
                pool = None
        finally:
            if pool is not None:
                pool.terminate()
                pool.join()
            f.close()

    summary = summarize_csv(out).get(
        pair_label,
        {"a": a_key, "b": b_key, "n": 0, "aw": 0, "bw": 0, "d": 0, "a_rate": 0.0, "b_rate": 0.0},
    )
    return {
        "out_path": out,
        "played_now": len(tasks),
        "skipped": len(done),
        **summary,
    }


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for running headless matches between two registered AIs."""
    ap = argparse.ArgumentParser(description="Headless Quoridor match runner")
    ap.add_argument("player_a", nargs="?", help=f"first player key ({', '.join(available_players())})")
    ap.add_argument("player_b", nargs="?", help=f"second player key ({', '.join(available_players())})")
    ap.add_argument("--games", type=int, default=50, help="number of games to play (default 50)")
    ap.add_argument("--seed", type=int, default=0, help="base RNG seed (default 0)")
    ap.add_argument(
        "--workers",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        help="parallel worker processes (default: half of CPU cores)",
    )
    ap.add_argument(
        "--max-plies",
        type=int,
        default=DEFAULT_MAX_PLIES,
        help="games exceeding this ply count end as draws (default 200)",
    )
    ap.add_argument("--out", default=None, help="output CSV path (default experiments/results/<pair>.csv)")
    ap.add_argument("--summary", metavar="CSV", help="print win-rate summary from a CSV and exit")
    args = ap.parse_args(argv)

    if args.summary:
        print_summary(args.summary)
        return 0

    if not args.player_a or not args.player_b:
        ap.error("player_a and player_b are required unless --summary is given")

    try:
        result = run_match(
            args.player_a,
            args.player_b,
            games=args.games,
            seed=args.seed,
            workers=args.workers,
            max_plies=args.max_plies,
            out_path=args.out,
        )
    except KeyboardInterrupt:
        print("\ninterrupted - rerun the same command to resume")
        return 130
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print_summary(result["out_path"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
