"""Heuristic state evaluator (Evaluation v1 from the team plan).

Formula (from the perspective of `player`):
    score = w1 * (opp_path - my_path)
          + w2 * (my_walls - opp_walls)
          + w3 * mobility
          + w4 * post_jump_distance
          + w5 * tempo

Terminal positions return `WIN_SCORE` or `LOSS_SCORE`.
All features are antisymmetric so `evaluate(state, 0) == -evaluate(state, 1)`,
which allows direct use inside Negamax and a side-agnostic transposition table.
"""
from typing import Dict, Optional

from game import GameState
from game.constants import BOARD_SIZE, GOAL_ROWS

from .algorithms.search_helpers import distance_to_goal_map, pawn_moves_for

WIN_SCORE = 10_000.0
LOSS_SCORE = -10_000.0

DEFAULT_WEIGHTS: Dict[str, float] = {
    "path_diff": 10.0,           # w1: (opp_path - my_path)
    "wall_diff": 8.0,            # w2: (my_walls - opp_walls) - tuned to avoid early wall burn
    "mobility": 0.5,             # w3: (my_legal_pawn_moves - opp_legal_pawn_moves)
    "post_jump_distance": 1.2,   # w4: (opp_post_jump_dist - my_post_jump_dist)
    "tempo": 5.0,                # w5: +1 if player to move else -1 (1.0-step swing on turn flip)
}


class Evaluator:
    """Configurable linear Quoridor evaluator using BFS distances."""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights: Dict[str, float] = dict(DEFAULT_WEIGHTS)
        if weights:
            unknown = set(weights) - set(DEFAULT_WEIGHTS)
            if unknown:
                raise ValueError(
                    f"unknown weight key(s): {sorted(unknown)}. "
                    f"Expected subset of {sorted(DEFAULT_WEIGHTS)}"
                )
            self.weights.update({k: float(v) for k, v in weights.items()})

    def features(self, state: GameState, player: int) -> Dict[str, float]:
        """Compute individual evaluation feature values from `player`'s perspective."""
        opp = 1 - player
        walls = state.walls

        my_dist_map = distance_to_goal_map(walls, GOAL_ROWS[player])
        opp_dist_map = distance_to_goal_map(walls, GOAL_ROWS[opp])

        my_r, my_c = state.pawns[player]
        opp_r, opp_c = state.pawns[opp]
        my_path = my_dist_map[my_r * BOARD_SIZE + my_c]
        opp_path = opp_dist_map[opp_r * BOARD_SIZE + opp_c]

        my_pawn_moves = pawn_moves_for(state, player)
        opp_pawn_moves = pawn_moves_for(state, opp)

        # Best shortest-path distance achievable by each player's immediate pawn move
        # (including straight or diagonal jumps when pawns are adjacent).
        my_post_jump = min(
            (my_dist_map[m[1] * BOARD_SIZE + m[2]] for m in my_pawn_moves),
            default=my_path,
        )
        opp_post_jump = min(
            (opp_dist_map[m[1] * BOARD_SIZE + m[2]] for m in opp_pawn_moves),
            default=opp_path,
        )

        return {
            "path_diff": float(opp_path - my_path),
            "wall_diff": float(state.walls_left[player] - state.walls_left[opp]),
            "mobility": float(len(my_pawn_moves) - len(opp_pawn_moves)),
            "post_jump_distance": float(opp_post_jump - my_post_jump),
            "tempo": 1.0 if state.turn == player else -1.0,
        }

    def evaluate(self, state: GameState, player: int) -> float:
        """Score `state` from `player`'s perspective (higher is better for `player`)."""
        winner = state.winner()
        if winner is not None:
            return WIN_SCORE if winner == player else LOSS_SCORE

        feats = self.features(state, player)
        w = self.weights
        return (
            w["path_diff"] * feats["path_diff"]
            + w["wall_diff"] * feats["wall_diff"]
            + w["mobility"] * feats["mobility"]
            + w["post_jump_distance"] * feats["post_jump_distance"]
            + w["tempo"] * feats["tempo"]
        )
