"""AI players. Importing this package registers the built-in players."""
from .base import Player
from .evaluator import DEFAULT_WEIGHTS, Evaluator
from .registry import available_players, create_player, register
from . import players  # noqa: F401  (side effect: registers all built-in player keys)

__all__ = [
    "DEFAULT_WEIGHTS",
    "Evaluator",
    "Player",
    "available_players",
    "create_player",
    "register",
]
