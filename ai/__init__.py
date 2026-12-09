"""AI players. Importing this package registers the built-in players."""
from .base import Player
from .registry import available_players, create_player, register
from . import random_player  # noqa: F401  (side effect: registers "random")

__all__ = ["Player", "available_players", "create_player", "register"]
