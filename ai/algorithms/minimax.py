"""Plain fixed-depth Minimax search (no alpha-beta pruning, no time limit).

This module contains only the search algorithm and must not import from
`ai.players` or `ai.registry`.
"""
import math
from typing import List, NamedTuple, Optional

from game import GameState, Move

from ..evaluator import Evaluator, LOSS_SCORE, WIN_SCORE
from .search_helpers import ordered_moves


class MinimaxResult(NamedTuple):
    """Result of a fixed-depth Minimax root search."""

    score: float
    best_moves: List[Move]
    nodes_searched: int


def minimax_value(
    state: GameState,
    depth: int,
    maximizing: bool,
    root_player: int,
    evaluator: Evaluator,
    *,
    use_wall_pruning: bool = True,
    use_move_ordering: bool = True,
    wall_radius: int = 1,
    _counter: Optional[List[int]] = None,
) -> float:
    """Evaluate `state` with plain Minimax from `root_player`'s perspective."""
    if _counter is not None:
        _counter[0] += 1

    winner = state.winner()
    if winner is not None:
        # Prefer faster wins and slower losses.
        return (WIN_SCORE + depth) if winner == root_player else (LOSS_SCORE - depth)

    if depth == 0:
        return evaluator.evaluate(state, root_player)

    moves = ordered_moves(
        state,
        use_wall_pruning=use_wall_pruning,
        use_move_ordering=use_move_ordering,
        wall_radius=wall_radius,
    )
    if not moves:
        return evaluator.evaluate(state, root_player)

    if maximizing:
        best = -math.inf
        for move in moves:
            child = state.apply(move, validate=False)
            score = minimax_value(
                child,
                depth - 1,
                False,
                root_player,
                evaluator,
                use_wall_pruning=use_wall_pruning,
                use_move_ordering=use_move_ordering,
                wall_radius=wall_radius,
                _counter=_counter,
            )
            if score > best:
                best = score
        return best

    best = math.inf
    for move in moves:
        child = state.apply(move, validate=False)
        score = minimax_value(
            child,
            depth - 1,
            True,
            root_player,
            evaluator,
            use_wall_pruning=use_wall_pruning,
            use_move_ordering=use_move_ordering,
            wall_radius=wall_radius,
            _counter=_counter,
        )
        if score < best:
            best = score
    return best


def minimax_search(
    state: GameState,
    depth: int,
    evaluator: Evaluator,
    *,
    use_wall_pruning: bool = True,
    use_move_ordering: bool = True,
    wall_radius: int = 1,
) -> MinimaxResult:
    """Search to fixed `depth` and return all equally best root moves.

    Returning all tied best moves lets the caller (`MediumPlayer`) break ties
    using its own RNG without coupling the algorithm to player state.
    """
    if state.is_terminal():
        raise ValueError("cannot choose a move in a terminal state")
    if depth < 1:
        raise ValueError("depth must be at least 1")

    root_player = state.turn
    moves = ordered_moves(
        state,
        use_wall_pruning=use_wall_pruning,
        use_move_ordering=use_move_ordering,
        wall_radius=wall_radius,
    )
    if not moves:
        raise ValueError("no legal moves available")

    counter = [0]
    best_score = -math.inf
    best_moves: List[Move] = []

    for move in moves:
        child = state.apply(move, validate=False)
        score = minimax_value(
            child,
            depth - 1,
            False,
            root_player,
            evaluator,
            use_wall_pruning=use_wall_pruning,
            use_move_ordering=use_move_ordering,
            wall_radius=wall_radius,
            _counter=counter,
        )
        if score > best_score:
            best_score = score
            best_moves = [move]
        elif score == best_score:
            best_moves.append(move)

    return MinimaxResult(best_score, best_moves, counter[0])
