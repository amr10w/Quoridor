"""Random baseline (also proves the Player contract works end to end)."""
import random

from game import GameState, Move
from .registry import register


@register("random")
class RandomPlayer:
    """Baseline agent that selects uniformly at random from all legal moves."""

    name = "Random"

    def __init__(self, seed=None):
        self._rng = random.Random(seed)   # injected seed -> reproducible experiments

    def choose_move(self, state: GameState) -> Move:
        """Return a uniformly random legal move for `state.turn`."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")
        return self._rng.choice(state.legal_moves())
