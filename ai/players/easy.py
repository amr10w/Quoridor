"""Easy AI players: configurable greedy shortest-path and uniform random strategies."""
import random
from typing import Optional

from game import GameState, Move
from game.constants import BOARD_SIZE, GOAL_ROWS

from ..algorithms.search_helpers import distance_to_goal_map, pawn_moves_for
from ..registry import register

_VALID_STRATEGIES = ("greedy", "random")


@register("easy")
class EasyPlayer:
    """Easy difficulty player supporting ``"greedy"`` and ``"random"`` strategies.

    * ``"greedy"`` picks a legal pawn move minimizing BFS distance to goal,
      falling back to any legal move if no pawn moves exist.
    * ``"random"`` picks uniformly at random from all legal moves.

    Both strategies break ties / sample using a seedable RNG for reproducible
    experiments.
    """

    name = "Easy"

    def __init__(self, strategy: str = "greedy", seed: Optional[int] = None):
        if strategy not in _VALID_STRATEGIES:
            raise ValueError(
                f"unknown strategy '{strategy}'. Expected one of {list(_VALID_STRATEGIES)}"
            )
        self.strategy = strategy
        self._rng = random.Random(seed)

    def choose_move(self, state: GameState) -> Move:
        """Return a legal move according to ``self.strategy`` for ``state.turn``."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")

        if self.strategy == "random":
            return self._rng.choice(state.legal_moves())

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


@register("greedy")
def _make_greedy(seed: Optional[int] = None) -> EasyPlayer:
    """Factory registering ``"greedy"`` as an ``EasyPlayer`` preset to greedy."""
    return EasyPlayer(strategy="greedy", seed=seed)


@register("random")
def _make_random(seed: Optional[int] = None) -> EasyPlayer:
    """Factory registering ``"random"`` as an ``EasyPlayer`` preset to random."""
    return EasyPlayer(strategy="random", seed=seed)
