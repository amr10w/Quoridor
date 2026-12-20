"""AI players. Importing this package registers the built-in players."""
from .base import Player
from .evaluator import DEFAULT_WEIGHTS, Evaluator
from .registry import available_players, create_player, register
from . import random_player     # noqa: F401  (side effect: registers "random")
from . import greedy_player     # noqa: F401  (side effect: registers "easy", "greedy")
from . import minimax_player    # noqa: F401  (side effect: registers "medium", "minimax")
from . import alphabeta_player  # noqa: F401  (side effect: registers "hard", "alphabeta")

__all__ = [
    "DEFAULT_WEIGHTS",
    "Evaluator",
    "Player",
    "available_players",
    "create_player",
    "register",
]
