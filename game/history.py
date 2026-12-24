"""Pure engine move-stack undo/redo history (issue #23 bonus feature).

Uses immutable `GameState` snapshots paired with the `Move` that produced each
transition, so undo and redo are O(1) stack operations with zero mutation risk.
"""
from typing import List, Optional, Tuple

from .moves import Move
from .state import GameState

HistoryEntry = Tuple[GameState, Move]


class GameHistory:
    """Undo/redo move stack over immutable `GameState` objects."""

    def __init__(self, initial_state: Optional[GameState] = None) -> None:
        self._state: GameState = (
            initial_state.copy() if initial_state is not None else GameState()
        )
        self._undo_stack: List[HistoryEntry] = []
        self._redo_stack: List[HistoryEntry] = []

    @property
    def state(self) -> GameState:
        """Current `GameState` at the top of the history."""
        return self._state

    @property
    def moves(self) -> Tuple[Move, ...]:
        """Tuple of moves played from the initial state to the current state."""
        return tuple(move for _, move in self._undo_stack)

    @property
    def can_undo(self) -> bool:
        """True if at least one move can be undone."""
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        """True if at least one undone move can be redone."""
        return bool(self._redo_stack)

    def apply(self, move: Move, *, validate: bool = True) -> GameState:
        """Apply `move`, push the previous state onto undo, and clear redo."""
        next_state = self._state.apply(move, validate=validate)
        self._undo_stack.append((self._state, move))
        self._redo_stack.clear()
        self._state = next_state
        return self._state

    def undo(self) -> Optional[Move]:
        """Revert the most recent move and push it onto redo; return the undone move or None."""
        if not self._undo_stack:
            return None
        prev_state, move = self._undo_stack.pop()
        self._redo_stack.append((self._state, move))
        self._state = prev_state
        return move

    def redo(self) -> Optional[Move]:
        """Reapply the most recently undone move; return the redone move or None."""
        if not self._redo_stack:
            return None
        next_state, move = self._redo_stack.pop()
        self._undo_stack.append((self._state, move))
        self._state = next_state
        return move

    def reset(self, initial_state: Optional[GameState] = None) -> GameState:
        """Clear both undo and redo stacks and reset to `initial_state` (or default start)."""
        self._state = initial_state.copy() if initial_state is not None else GameState()
        self._undo_stack.clear()
        self._redo_stack.clear()
        return self._state
