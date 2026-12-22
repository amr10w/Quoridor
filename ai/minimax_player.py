"""Medium AI: fixed-depth Minimax (default depth 3, configurable)."""
import math
import random
from typing import Optional

from game import GameState, Move

from .evaluator import Evaluator, LOSS_SCORE, WIN_SCORE
from .registry import register
from .search_helpers import ordered_moves


@register("medium")
@register("minimax")
class MinimaxPlayer:
    """Fixed-depth Minimax player without alpha-beta pruning."""

    name = "Medium (Minimax)"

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
        """Search to `self.depth` with plain Minimax and return the highest-scoring move."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")

        self.nodes_searched = 0
        root_player = state.turn
        moves = ordered_moves(
            state,
            use_wall_pruning=self.use_wall_pruning,
            use_move_ordering=self.use_move_ordering,
            wall_radius=self.wall_radius,
        )
        if not moves:
            raise ValueError("no legal moves available")

        best_score = -math.inf
        best_moves = []

        for move in moves:
            child = state.apply(move, validate=False)
            score = self._minimax(child, self.depth - 1, False, root_player)
            if score > best_score:
                best_score = score
                best_moves = [move]
            elif score == best_score:
                best_moves.append(move)

        return self._rng.choice(best_moves)

    def _minimax(
        self,
        state: GameState,
        depth: int,
        maximizing: bool,
        root_player: int,
    ) -> float:
        self.nodes_searched += 1

        winner = state.winner()
        if winner is not None:
            # Prefer faster wins and slower losses.
            return (WIN_SCORE + depth) if winner == root_player else (LOSS_SCORE - depth)

        if depth == 0:
            return self.evaluator.evaluate(state, root_player)

        moves = ordered_moves(
            state,
            use_wall_pruning=self.use_wall_pruning,
            use_move_ordering=self.use_move_ordering,
            wall_radius=self.wall_radius,
        )
        if not moves:
            return self.evaluator.evaluate(state, root_player)

        if maximizing:
            best = -math.inf
            for move in moves:
                child = state.apply(move, validate=False)
                score = self._minimax(child, depth - 1, False, root_player)
                if score > best:
                    best = score
            return best

        best = math.inf
        for move in moves:
            child = state.apply(move, validate=False)
            score = self._minimax(child, depth - 1, True, root_player)
            if score < best:
                best = score
        return best
