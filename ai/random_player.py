"""Random baseline (also proves the Player contract works end to end)."""
import random

from game import GameState, Move
from .registry import register


@register("random")
class RandomPlayer:
    name = "Random"

    def __init__(self, seed=None):
        self._rng = random.Random(seed)   # injected seed -> reproducible experiments

    def choose_move(self, state: GameState) -> Move:
        return self._rng.choice(state.legal_moves())
