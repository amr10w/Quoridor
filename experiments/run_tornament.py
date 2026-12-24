"""Tournament runner for the Quoridor experiments (ticket #25).

Run from the repository root:

    python -m experiments.run_tournament                       # everything, 50 games each
    python -m experiments.run_tournament --shard 2/3           # machine 3 of 3 (0-based)
    python -m experiments.run_tournament --workers 2           # 2 games in parallel
    python -m experiments.run_tournament --summary FILE.csv    # print win rates only
    python -m experiments.run_tournament --merge a.csv b.csv   # join shard files

Resumable: every finished game is one CSV row, flushed immediately. Restarting
the same command skips games whose (pairing, game_idx) is already in the file.

Sides alternate: for game index i, the first key of the pairing plays as
player 0 when i is even and as player 1 when i is odd.
"""
import argparse
import csv
import os
import sys
import zlib
from datetime import datetime
from multiprocessing import Pool
from typing import Dict, List, Set, Tuple

import ai  # noqa: F401  (importing the package runs the @register decorators)
from ai.registry import create_player

from .arena import DEFAULT_MAX_PLIES, play_game

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")

FIELDS = [
    "pairing", "game_idx", "a_key", "b_key", "p0_key", "p1_key",
    "winner", "winner_key", "end_reason", "plies",
    "p0_max_s", "p0_avg_s", "p1_max_s", "p1_avg_s", "timestamp",
]


# ---------------------------------------------------------------- pairings
def build_pairings(easy_key: str) -> List[Tuple[str, str]]:
    """Pairings required by the brief, de-duplicated by registry key.

    With easy_key == "greedy", "easy vs hard" is the same match-up as
    "hard vs greedy", so it is played once and serves both table rows.
    """
    wanted = [
        (easy_key, "medium"),   # Easy vs Medium
        (easy_key, "hard"),     # Easy vs Hard
        ("medium", "hard"),     # Medium vs Hard
        ("random", "hard"),     # strength target: >= 90%
        ("greedy", "hard"),     # strength target: >= 70%
    ]
    seen, out = set(), []
    for pair in wanted:
        if pair not in seen:
            seen.add(pair)
            out.append(pair)
    return out


def pairing_name(pair: Tuple[str, str]) -> str:
    return f"{pair[0]}_vs_{pair[1]}"


# ------------------------------------------------------------------ worker
def _make_player(key: str, seed: int):
    """Create a player; pass the seed only if its constructor accepts one."""
    try:
        return create_player(key, seed=seed)
    except TypeError:
        return create_player(key)


def _play_one(task: Dict) -> Dict:
    """Play a single game. Runs in a worker process, so it takes/returns plain data."""
    a_key, b_key = task["pair"]
    idx = task["game_idx"]
    a_is_p0 = idx % 2 == 0
    p0_key, p1_key = (a_key, b_key) if a_is_p0 else (b_key, a_key)

    # Deterministic per-game seeds -> any single game can be replayed exactly.
    base = zlib.crc32(f"{pairing_name(task['pair'])}:{idx}:{task['seed']}".encode())
    p0 = _make_player(p0_key, base)
    p1 = _make_player(p1_key, base + 1)

    res = play_game(p0, p1, max_plies=task["max_plies"])

    if res.winner is None:
        winner, winner_key = "draw", ""
    else:
        winner_key = p0_key if res.winner == 0 else p1_key
        winner = "a" if winner_key == a_key else "b"

    return {
        "pairing": pairing_name(task["pair"]), "game_idx": idx,
        "a_key": a_key, "b_key": b_key, "p0_key": p0_key, "p1_key": p1_key,
        "winner": winner, "winner_key": winner_key,
        "end_reason": res.reason, "plies": res.plies,
        "p0_max_s": f"{res.max_move_s[0]:.4f}", "p0_avg_s": f"{res.avg_move_s[0]:.4f}",
        "p1_max_s": f"{res.max_move_s[1]:.4f}", "p1_avg_s": f"{res.avg_move_s[1]:.4f}",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


# --------------------------------------------------------------------- CSV
def load_done(path: str) -> Set[Tuple[str, int]]:
    if not os.path.exists(path):
        return set()
    with open(path, newline="") as f:
        return {(r["pairing"], int(r["game_idx"])) for r in csv.DictReader(f)}


def _open_writer(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    f = open(path, "a", newline="")
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    if is_new:
        writer.writeheader()
        f.flush()
    return f, writer


def merge_files(paths: List[str], out_path: str) -> int:
    """Join several result CSVs, keeping one row per (pairing, game_idx)."""
    rows: Dict[Tuple[str, int], Dict] = {}
    for p in paths:
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                rows[(r["pairing"], int(r["game_idx"]))] = r
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for key in sorted(rows):
            w.writerow(rows[key])
    return len(rows)


def print_summary(path: str) -> None:
    """Win rates per pairing. A draw counts as half a win for each side."""
    stats: Dict[str, Dict] = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            s = stats.setdefault(r["pairing"], {
                "a": r["a_key"], "b": r["b_key"], "n": 0, "aw": 0, "bw": 0, "d": 0})
            s["n"] += 1
            if r["winner"] == "a":
                s["aw"] += 1
            elif r["winner"] == "b":
                s["bw"] += 1
            else:
                s["d"] += 1
    print(f"\n{'pairing':<22}{'games':>6}  {'A wins':>7}{'B wins':>8}{'draws':>7}   A rate   B rate")
    for name in sorted(stats):
        s = stats[name]
        a_rate = 100 * (s["aw"] + 0.5 * s["d"]) / s["n"]
        b_rate = 100 * (s["bw"] + 0.5 * s["d"]) / s["n"]
        print(f"{name:<22}{s['n']:>6}  {s['aw']:>7}{s['bw']:>8}{s['d']:>7}  {a_rate:6.1f}%  {b_rate:6.1f}%")


# -------------------------------------------------------------------- main
def _parse_shard(text: str) -> Tuple[int, int]:
    k, n = (int(x) for x in text.split("/"))
    if not (n >= 1 and 0 <= k < n):
        raise argparse.ArgumentTypeError("shard must look like K/N with 0 <= K < N")
    return k, n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Quoridor AI tournament runner")
    ap.add_argument("--games", type=int, default=50, help="games per pairing (default 50)")
    ap.add_argument("--max-plies", type=int, default=DEFAULT_MAX_PLIES,
                    help="longer games are recorded as draws (default 200)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2),
                    help="parallel games (default: half the cores, so Hard keeps its 2 s budget)")
    ap.add_argument("--shard", type=_parse_shard, default=(0, 1), metavar="K/N",
                    help="play only games with index %% N == K (for multiple machines)")
    ap.add_argument("--easy-key", default="greedy", choices=["greedy", "random"],
                    help="which registry key counts as the Easy level (default greedy)")
    ap.add_argument("--pairings", nargs="*", default=None,
                    help="restrict to these names, e.g. medium_vs_hard")
    ap.add_argument("--seed", type=int, default=0, help="base seed (default 0)")
    ap.add_argument("--out", default=None, help="output CSV path")
    ap.add_argument("--summary", metavar="CSV", help="print win rates from a CSV and exit")
    ap.add_argument("--merge", nargs="+", metavar="CSV", help="merge CSVs and exit")
    args = ap.parse_args(argv)

    if args.summary:
        print_summary(args.summary)
        return 0
    if args.merge:
        out = args.out or os.path.join(RESULTS_DIR, "tournament_merged.csv")
        n = merge_files(args.merge, out)
        print(f"merged {n} games -> {out}")
        print_summary(out)
        return 0

    k, n = args.shard
    out = args.out or os.path.join(
        RESULTS_DIR, "tournament.csv" if n == 1 else f"tournament_shard{k}of{n}.csv")

    pairings = build_pairings(args.easy_key)
    if args.pairings:
        pairings = [p for p in pairings if pairing_name(p) in args.pairings]
        if not pairings:
            print("no pairing matches --pairings", file=sys.stderr)
            return 1

    done = load_done(out)
    tasks = [
        {"pair": pair, "game_idx": idx, "max_plies": args.max_plies, "seed": args.seed}
        for idx in range(args.games)            # interleaved: all pairings progress together
        for pair in pairings
        if idx % n == k and (pairing_name(pair), idx) not in done
    ]
    print(f"output: {out}\nshard {k}/{n}, workers {args.workers}, "
          f"{len(done)} games already done, {len(tasks)} to play")
    if not tasks:
        print_summary(out) if done else None
        return 0

    f, writer = _open_writer(out)
    pool = None
    try:
        if args.workers <= 1:
            results = map(_play_one, tasks)
        else:
            pool = Pool(args.workers)
            results = pool.imap_unordered(_play_one, tasks)
        for i, row in enumerate(results, 1):
            writer.writerow(row)
            f.flush()
            print(f"[{i}/{len(tasks)}] {row['pairing']} game {row['game_idx']}: "
                  f"{row['winner']} ({row['end_reason']}, {row['plies']} plies)")
        if pool is not None:
            pool.close()
            pool.join()
            pool = None
    except KeyboardInterrupt:
        print("\ninterrupted - rerun the same command to resume")
        return 130
    finally:
        if pool is not None:
            pool.terminate()
            pool.join()
        f.close()

    print_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())