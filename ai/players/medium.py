"""Medium AI player: fixed-depth plain Minimax with random tie-breaking."""
import random
from typing import Optional

from game import GameState, Move

from ..algorithms.minimax import minimax_search
from ..evaluator import Evaluator
from ..registry import register


@register("medium")
@register("minimax")
class MediumPlayer:
    """Fixed-depth Minimax player without alpha-beta pruning."""

    name = "Medium"

    def __init__(
        self,
        depth: int = 3,
        evaluator: Optional[Evaluator] = None,
        use_wall_pruning: bool = True,
        use_move_ordering: bool = True,
        wall_radius: int = 1,
        seed: Optional[int] = None,
    ):
        if depth < 1:
            raise ValueError("depth must be at least 1")
        self.depth = depth
        self.evaluator = evaluator if evaluator is not None else Evaluator()
        self.use_wall_pruning = use_wall_pruning
        self.use_move_ordering = use_move_ordering
        self.wall_radius = wall_radius
        self._rng = random.Random(seed)
        self.nodes_searched: int = 0

    def choose_move(self, state: GameState) -> Move:
        """Search to `self.depth` with plain Minimax and break ties randomly."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")

        self.nodes_searched = 0
        result = minimax_search(
            state,
            self.depth,
            self.evaluator,
            use_wall_pruning=self.use_wall_pruning,
            use_move_ordering=self.use_move_ordering,
            wall_radius=self.wall_radius,
        )
        self.nodes_searched = result.nodes_searched
        return self._rng.choice(result.best_moves)
