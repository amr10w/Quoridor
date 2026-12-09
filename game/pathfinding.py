"""BFS shortest path. Used by the wall path rule AND by the AI evaluation.

Single responsibility: graph search over the wall-blocked board. It knows
nothing about turns, move legality or players (it takes plain data).
"""
from collections import deque
from typing import FrozenSet, Iterator, Optional, Tuple

from .constants import BOARD_SIZE, GOAL_ROWS

Square = Tuple[int, int]
Walls = FrozenSet[Tuple[str, int, int]]   # (orientation, row, col)
_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def edge_blocked(walls: Walls, row: int, col: int, dr: int, dc: int) -> bool:
    """True if a wall sits on the edge between (row, col) and (row+dr, col+dc)."""
    if dr == 1:
        return ("H", row, col) in walls or ("H", row, col - 1) in walls
    if dr == -1:
        return ("H", row - 1, col) in walls or ("H", row - 1, col - 1) in walls
    if dc == 1:
        return ("V", row, col) in walls or ("V", row - 1, col) in walls
    return ("V", row, col - 1) in walls or ("V", row - 1, col - 1) in walls


def neighbours(walls: Walls, square: Square) -> Iterator[Square]:
    """Orthogonal neighbours reachable from `square` (ignores pawns)."""
    row, col = square
    for dr, dc in _DIRECTIONS:
        nr, nc = row + dr, col + dc
        if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and not edge_blocked(walls, row, col, dr, dc):
            yield nr, nc


def bfs_distance(walls: Walls, start: Square, goal_row: int) -> Optional[int]:
    """Fewest steps from `start` to any square of `goal_row`, or None if unreachable."""
    if start[0] == goal_row:
        return 0
    seen = {start}
    queue = deque([(start, 0)])
    while queue:
        square, dist = queue.popleft()
        for nxt in neighbours(walls, square):
            if nxt in seen:
                continue
            if nxt[0] == goal_row:
                return dist + 1
            seen.add(nxt)
            queue.append((nxt, dist + 1))
    return None


def shortest_path_len(state, player: int) -> Optional[int]:
    """Contract function: shortest path length for `player` in `state`.

    Ignores the opponent pawn (standard for evaluation and for the path rule).
    Returns None if no path exists.
    """
    return bfs_distance(state.walls, state.pawns[player], GOAL_ROWS[player])
