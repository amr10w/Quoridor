"""Easy AI: Greedy shortest-path player."""
import random
from typing import Optional

from game import GameState, Move
from game.constants import BOARD_SIZE, GOAL_ROWS

from .registry import register
from .search_helpers import distance_to_goal_map, pawn_moves_for


@register("easy")
@register("greedy")
class GreedyPlayer:
    """Always picks a legal pawn move that minimizes BFS distance to goal.

    Falls back to any legal move if no pawn moves exist. Breaks ties with a
    seedable RNG so experiments are reproducible.
    """

    name = "Greedy"

    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)

    def choose_move(self, state: GameState) -> Move:
        """Return a legal pawn move minimizing BFS distance to the goal row."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")

        me = state.turn
        pawn_moves = pawn_moves_for(state, me)
        if not pawn_moves:
            return self._rng.choice(state.legal_moves())

        dist_map = distance_to_goal_map(state.walls, GOAL_ROWS[me])
        best_dist = min(dist_map[m[1] * BOARD_SIZE + m[2]] for m in pawn_moves)
        best_moves = [
            m for m in pawn_moves if dist_map[m[1] * BOARD_SIZE + m[2]] == best_dist
        ]
        return self._rng.choice(best_moves)
