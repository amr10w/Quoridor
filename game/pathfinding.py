"""BFS shortest path. Used by the wall path rule AND by the AI evaluation.

Single responsibility: graph search over the wall-blocked board. It knows
nothing about turns, move legality or players (it takes plain data).
"""
from typing import FrozenSet, Iterator, Optional, Set, Tuple

from .constants import BOARD_SIZE, GOAL_ROWS

Square = Tuple[int, int]
WallKey = Tuple[str, int, int]            # (orientation, row, col)
Walls = FrozenSet[WallKey]
_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
_BOARD_CELLS = BOARD_SIZE * BOARD_SIZE
_MAX_COORD = BOARD_SIZE - 1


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
    r0, c0 = start
    if r0 == goal_row:
        return 0

    size = BOARD_SIZE
    max_coord = _MAX_COORD
    visited = bytearray(_BOARD_CELLS)
    visited[r0 * size + c0] = 1
    frontier = [(r0, c0)]
    dist = 0

    while frontier:
        dist += 1
        next_frontier = []
        for r, c in frontier:
            if r > 0 and not (("H", r - 1, c) in walls or ("H", r - 1, c - 1) in walls):
                nr = r - 1
                idx = nr * size + c
                if not visited[idx]:
                    if nr == goal_row:
                        return dist
                    visited[idx] = 1
                    next_frontier.append((nr, c))
            if r < max_coord and not (("H", r, c) in walls or ("H", r, c - 1) in walls):
                nr = r + 1
                idx = nr * size + c
                if not visited[idx]:
                    if nr == goal_row:
                        return dist
                    visited[idx] = 1
                    next_frontier.append((nr, c))
            if c > 0 and not (("V", r, c - 1) in walls or ("V", r - 1, c - 1) in walls):
                nc = c - 1
                idx = r * size + nc
                if not visited[idx]:
                    visited[idx] = 1
                    next_frontier.append((r, nc))
            if c < max_coord and not (("V", r, c) in walls or ("V", r - 1, c) in walls):
                nc = c + 1
                idx = r * size + nc
                if not visited[idx]:
                    visited[idx] = 1
                    next_frontier.append((r, nc))
        frontier = next_frontier

    return None


def has_path(walls: Walls, start: Square, goal_row: int) -> bool:
    """Fast boolean reachability check from `start` to `goal_row` using a flat array."""
    r0, c0 = start
    if r0 == goal_row:
        return True

    size = BOARD_SIZE
    max_coord = _MAX_COORD
    visited = bytearray(_BOARD_CELLS)
    visited[r0 * size + c0] = 1
    stack = [(r0, c0)]
    # DFS biased toward `goal_row` reaches the goal row in ~8 steps on open boards.
    going_up = goal_row < r0

    while stack:
        r, c = stack.pop()
        if going_up:
            # Push away-from-goal first, toward-goal last (LIFO pops toward-goal first).
            if r < max_coord and not (("H", r, c) in walls or ("H", r, c - 1) in walls):
                nr = r + 1
                idx = nr * size + c
                if not visited[idx]:
                    if nr == goal_row:
                        return True
                    visited[idx] = 1
                    stack.append((nr, c))
            if c > 0 and not (("V", r, c - 1) in walls or ("V", r - 1, c - 1) in walls):
                nc = c - 1
                idx = r * size + nc
                if not visited[idx]:
                    visited[idx] = 1
                    stack.append((r, nc))
            if c < max_coord and not (("V", r, c) in walls or ("V", r - 1, c) in walls):
                nc = c + 1
                idx = r * size + nc
                if not visited[idx]:
                    visited[idx] = 1
                    stack.append((r, nc))
            if r > 0 and not (("H", r - 1, c) in walls or ("H", r - 1, c - 1) in walls):
                nr = r - 1
                idx = nr * size + c
                if not visited[idx]:
                    if nr == goal_row:
                        return True
                    visited[idx] = 1
                    stack.append((nr, c))
        else:
            if r > 0 and not (("H", r - 1, c) in walls or ("H", r - 1, c - 1) in walls):
                nr = r - 1
                idx = nr * size + c
                if not visited[idx]:
                    if nr == goal_row:
                        return True
                    visited[idx] = 1
                    stack.append((nr, c))
            if c > 0 and not (("V", r, c - 1) in walls or ("V", r - 1, c - 1) in walls):
                nc = c - 1
                idx = r * size + nc
                if not visited[idx]:
                    visited[idx] = 1
                    stack.append((r, nc))
            if c < max_coord and not (("V", r, c) in walls or ("V", r - 1, c) in walls):
                nc = c + 1
                idx = r * size + nc
                if not visited[idx]:
                    visited[idx] = 1
                    stack.append((r, nc))
            if r < max_coord and not (("H", r, c) in walls or ("H", r, c - 1) in walls):
                nr = r + 1
                idx = nr * size + c
                if not visited[idx]:
                    if nr == goal_row:
                        return True
                    visited[idx] = 1
                    stack.append((nr, c))

    return False


def shortest_path_blocking_walls(
    walls: Walls, start: Square, goal_row: int
) -> Optional[Set[WallKey]]:
    """Return the set of wall keys `(ori, r, c)` that cut one shortest path to `goal_row`.

    Any candidate wall NOT in this set leaves this path intact, so `start` is
    guaranteed to still reach `goal_row` without running another search.
    Returns None if `start` currently has no path to `goal_row`.
    """
    r0, c0 = start
    if r0 == goal_row:
        return set()

    size = BOARD_SIZE
    max_coord = _MAX_COORD
    start_idx = r0 * size + c0
    parent = [-1] * _BOARD_CELLS
    parent[start_idx] = start_idx
    frontier = [(r0, c0, start_idx)]
    goal_idx = -1

    while frontier and goal_idx == -1:
        next_frontier = []
        for r, c, idx in frontier:
            if r > 0 and not (("H", r - 1, c) in walls or ("H", r - 1, c - 1) in walls):
                nr = r - 1
                nidx = nr * size + c
                if parent[nidx] == -1:
                    parent[nidx] = idx
                    if nr == goal_row:
                        goal_idx = nidx
                        break
                    next_frontier.append((nr, c, nidx))
            if r < max_coord and not (("H", r, c) in walls or ("H", r, c - 1) in walls):
                nr = r + 1
                nidx = nr * size + c
                if parent[nidx] == -1:
                    parent[nidx] = idx
                    if nr == goal_row:
                        goal_idx = nidx
                        break
                    next_frontier.append((nr, c, nidx))
            if c > 0 and not (("V", r, c - 1) in walls or ("V", r - 1, c - 1) in walls):
                nc = c - 1
                nidx = r * size + nc
                if parent[nidx] == -1:
                    parent[nidx] = idx
                    next_frontier.append((r, nc, nidx))
            if c < max_coord and not (("V", r, c) in walls or ("V", r - 1, c) in walls):
                nc = c + 1
                nidx = r * size + nc
                if parent[nidx] == -1:
                    parent[nidx] = idx
                    next_frontier.append((r, nc, nidx))
        frontier = next_frontier

    if goal_idx == -1:
        return None

    blocking: Set[WallKey] = set()
    cur = goal_idx
    while cur != start_idx:
        prev = parent[cur]
        r1, c1 = divmod(prev, size)
        r2, c2 = divmod(cur, size)
        if r1 != r2:
            top_r = r1 if r1 < r2 else r2
            blocking.add(("H", top_r, c1))
            blocking.add(("H", top_r, c1 - 1))
        else:
            left_c = c1 if c1 < c2 else c2
            blocking.add(("V", r1, left_c))
            blocking.add(("V", r1 - 1, left_c))
        cur = prev
    return blocking


def shortest_path_len(state, player: int) -> Optional[int]:
    """Contract function: shortest path length for `player` in `state`.

    Ignores the opponent pawn (standard for evaluation and for the path rule).
    Returns None if no path exists.
    """
    return bfs_distance(state.walls, state.pawns[player], GOAL_ROWS[player])
