"""AI contract (Dependency Inversion + Interface Segregation).

The UI and the experiment arena depend ONLY on this tiny `Player` interface,
never on a concrete AI class. Adding a new AI never requires editing them.
"""
from typing import Protocol

from game import GameState, Move


class Player(Protocol):
    """Minimal protocol implemented by all Quoridor AI players."""

    name: str

    def choose_move(self, state: GameState) -> Move:
        """Return a legal move for `state.turn`. Must never return an illegal move."""
        ...
