"""Self-play weight tuning and weight-change decision check (ticket #22).

Runs small side-alternating self-play matches between candidate Evaluator
weight presets from seeded opening positions using AlphaBetaPlayer, writes
resumable CSV results to `experiments/results/weight_tuning.csv`, and prints a
summary table. Also records/verifies the concrete weight-change decision
example where modifying a single weight changes the AI's chosen move.

Run from repository root:
    python -m experiments.tune_weights
    python -m experiments.tune_weights --openings 8 --depth 2
    python -m experiments.tune_weights --summary experiments/results/weight_tuning.csv
"""
import argparse
import csv
import os
import random
import sys
import zlib
from datetime import datetime
from multiprocessing import Pool
from typing import Dict, List, Set, Tuple

from ai.alphabeta_player import AlphaBetaPlayer
from ai.evaluator import DEFAULT_WEIGHTS, Evaluator
from ai.search_helpers import pawn_moves_for
from game import GameState

from .arena import DEFAULT_MAX_PLIES, play_game

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
DEFAULT_OUT = os.path.join(RESULTS_DIR, "weight_tuning.csv")

FIELDS = [
    "pairing", "game_idx", "opening_idx", "candidate_key", "baseline_key",
    "p0_key", "p1_key", "winner", "winner_key", "end_reason", "plies",
    "p0_max_s", "p0_avg_s", "p1_max_s", "p1_avg_s", "timestamp",
]

# Candidate weight profiles compared against the v1 default weights.
WEIGHT_PRESETS: Dict[str, Dict[str, float]] = {
    "v1_default": dict(DEFAULT_WEIGHTS),
    "v0_low_wall": {
        "path_diff": 10.0,
        "wall_diff": 1.2,
        "mobility": 0.4,
        "post_jump_distance": 0.6,
    },
    "wall_conservative": {
        "path_diff": 10.0,
        "wall_diff": 12.0,
        "mobility": 0.5,
        "post_jump_distance": 1.2,
    },
    "high_jump_mobility": {
        "path_diff": 10.0,
        "wall_diff": 8.0,
        "mobility": 1.5,
        "post_jump_distance": 2.5,
    },
    "path_dominant": {
        "path_diff": 14.0,
        "wall_diff": 6.0,
        "mobility": 0.5,
        "post_jump_distance": 1.2,
    },
}


def build_opening_state(opening_idx: int, plies: int, seed: int) -> GameState:
    """Create a deterministic, balanced opening position with `plies` random pawn moves."""
    rng = random.Random(zlib.crc32(f"opening:{opening_idx}:{seed}".encode()))
    state = GameState()
    for _ in range(plies):
        if state.is_terminal():
            break
        # Use pawn moves so both sides keep all 10 walls for the tuning match.
        moves = pawn_moves_for(state, state.turn)
        state = state.apply(rng.choice(moves))
    return state


def _play_one(task: Dict) -> Dict:
    cand_key = task["cand_key"]
    base_key = task["base_key"]
    game_idx = task["game_idx"]
    opening_idx = game_idx // 2
    cand_is_p0 = (game_idx % 2 == 0)

    p0_key, p1_key = (cand_key, base_key) if cand_is_p0 else (base_key, cand_key)
    p0 = AlphaBetaPlayer(
        time_limit=None,
        max_depth=task["depth"],
        evaluator=Evaluator(WEIGHT_PRESETS[p0_key]),
        use_tt=True,
    )
    p1 = AlphaBetaPlayer(
        time_limit=None,
        max_depth=task["depth"],
        evaluator=Evaluator(WEIGHT_PRESETS[p1_key]),
        use_tt=True,
    )

    opening = build_opening_state(opening_idx, task["opening_plies"], task["seed"])
    res = play_game(p0, p1, max_plies=task["max_plies"], initial_state=opening)

    if res.winner is None:
        winner, winner_key = "draw", ""
    else:
        winner_key = p0_key if res.winner == 0 else p1_key
        winner = "candidate" if winner_key == cand_key else "baseline"

    return {
        "pairing": f"{cand_key}_vs_{base_key}",
        "game_idx": game_idx,
        "opening_idx": opening_idx,
        "candidate_key": cand_key,
        "baseline_key": base_key,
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


def print_summary(path: str) -> None:
    stats: Dict[str, Dict] = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            s = stats.setdefault(
                r["pairing"],
                {
                    "cand": r["candidate_key"],
                    "base": r["baseline_key"],
                    "n": 0,
                    "cw": 0,
                    "bw": 0,
                    "d": 0,
                    "plies": 0,
                },
            )
            s["n"] += 1
            s["plies"] += int(r["plies"])
            if r["winner"] == "candidate":
                s["cw"] += 1
            elif r["winner"] == "baseline":
                s["bw"] += 1
            else:
                s["d"] += 1

    print(
        f"\n{'candidate vs baseline':<34}{'games':>6}  "
        f"{'cand':>6}{'base':>6}{'draw':>6}  {'cand %':>8}  {'avg plies':>9}"
    )
    for pairing in sorted(stats):
        s = stats[pairing]
        rate = 100.0 * (s["cw"] + 0.5 * s["d"]) / s["n"]
        avg_plies = s["plies"] / s["n"]
        print(
            f"{pairing:<34}{s['n']:>6}  "
            f"{s['cw']:>6}{s['bw']:>6}{s['d']:>6}  {rate:7.1f}%  {avg_plies:9.1f}"
        )


def verify_decision_example(depth: int = 3) -> None:
    """Show a concrete position where changing a single weight flips the AI's move."""
    walls = frozenset({("V", 6, 3), ("V", 6, 5)})
    state = GameState(pawns=((5, 0), (6, 4)), walls=walls, walls_left=(5, 5), turn=0)

    ev_default = Evaluator()  # wall_diff = 8.0
    ev_conserve = Evaluator({"wall_diff": 12.0})

    ai_default = AlphaBetaPlayer(time_limit=None, max_depth=depth, evaluator=ev_default)
    ai_conserve = AlphaBetaPlayer(time_limit=None, max_depth=depth, evaluator=ev_conserve)

    m_default = ai_default.choose_move(state)
    m_conserve = ai_conserve.choose_move(state)

    print(f"\nDecision-change check (AlphaBeta depth={depth}):")
    print(f"  wall_diff=8.0  (default) -> {m_default}")
    print(f"  wall_diff=12.0 (tuned)   -> {m_conserve}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Quoridor self-play weight tuning runner")
    ap.add_argument("--openings", type=int, default=8,
                    help="opening positions per pairing; played from both sides (default 8 -> 16 games)")
    ap.add_argument("--opening-plies", type=int, default=4,
                    help="random pawn plies to generate each opening (default 4)")
    ap.add_argument("--depth", type=int, default=2,
                    help="AlphaBeta search depth for tuning games (default 2)")
    ap.add_argument("--max-plies", type=int, default=150,
                    help="draw cutoff in plies (default 150)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2),
                    help="parallel worker processes")
    ap.add_argument("--seed", type=int, default=42, help="RNG seed for openings")
    ap.add_argument("--baseline", default="v1_default", choices=sorted(WEIGHT_PRESETS),
                    help="baseline preset to test candidates against")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output CSV path")
    ap.add_argument("--summary", metavar="CSV", help="print summary for an existing CSV and exit")
    ap.add_argument("--decision-example", action="store_true",
                    help="only run and print the weight-change decision example")
    args = ap.parse_args(argv)

    if args.decision_example:
        verify_decision_example()
        return 0
    if args.summary:
        print_summary(args.summary)
        return 0

    candidates = [k for k in WEIGHT_PRESETS if k != args.baseline]
    done = load_done(args.out)
    total_games = args.openings * 2

    tasks = [
        {
            "cand_key": cand,
            "base_key": args.baseline,
            "game_idx": idx,
            "opening_plies": args.opening_plies,
            "depth": args.depth,
            "max_plies": args.max_plies,
            "seed": args.seed,
        }
        for idx in range(total_games)
        for cand in candidates
        if (f"{cand}_vs_{args.baseline}", idx) not in done
    ]

    print(
        f"weight tuning output: {args.out}\n"
        f"baseline={args.baseline}, candidates={candidates}, "
        f"openings={args.openings} ({total_games} games/pairing), depth={args.depth}, "
        f"workers={args.workers}, already_done={len(done)}, to_play={len(tasks)}"
    )

    if tasks:
        f, writer = _open_writer(args.out)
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
                print(
                    f"[{i}/{len(tasks)}] {row['pairing']} g{row['game_idx']} "
                    f"(open={row['opening_idx']}, p0={row['p0_key']}): "
                    f"{row['winner']} ({row['end_reason']}, {row['plies']} plies)"
                )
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

    print_summary(args.out)
    verify_decision_example()
    return 0


if __name__ == "__main__":
    sys.exit(main())
