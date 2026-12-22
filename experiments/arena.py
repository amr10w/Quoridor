"""Arena: plays ONE game between two Player objects and reports what happened.

Depends only on the Player contract (ai.base) and GameState, never on a
concrete AI class, so any registered AI can be tested without edits here.
"""
from dataclasses import dataclass
from time import perf_counter
from typing import Optional, Tuple

from ai.base import Player
from game import GameState
from game.state import IllegalMoveError

DEFAULT_MAX_PLIES = 200  # games longer than this are recorded as draws


@dataclass(frozen=True)
class GameResult:
    """Outcome and timing metrics returned by `play_game`."""

    winner: Optional[int]               # 0, 1, or None for a draw
    reason: str                         # "goal" | "illegal_move" | "max_plies"
    plies: int                          # number of moves played (both sides)
    max_move_s: Tuple[float, float]     # slowest move per player (seconds)
    avg_move_s: Tuple[float, float]     # average move time per player (seconds)


def play_game(
    p0: Player,
    p1: Player,
    max_plies: int = DEFAULT_MAX_PLIES,
    initial_state: Optional[GameState] = None,
) -> GameResult:
    """Play one game from `initial_state` (or the starting position). p0 moves first."""
    players = (p0, p1)
    state = initial_state.copy() if initial_state is not None else GameState()
    times = ([], [])
    plies = 0

    while plies < max_plies and not state.is_terminal():
        mover = state.turn
        start = perf_counter()
        move = players[mover].choose_move(state)
        times[mover].append(perf_counter() - start)
        try:
            state = state.apply(move)          # validate=True: the arena is the referee
        except (IllegalMoveError, IndexError, TypeError):
            # A player that returns an illegal move forfeits the game.
            return _result(1 - mover, "illegal_move", plies, times)
        plies += 1

    if state.is_terminal():
        return _result(state.winner(), "goal", plies, times)
    return _result(None, "max_plies", plies, times)


def _result(winner, reason, plies, times) -> GameResult:
    def mx(ts):
        return max(ts) if ts else 0.0

    def avg(ts):
        return sum(ts) / len(ts) if ts else 0.0

    return GameResult(
        winner=winner,
        reason=reason,
        plies=plies,
        max_move_s=(mx(times[0]), mx(times[1])),
        avg_move_s=(avg(times[0]), avg(times[1])),
    )