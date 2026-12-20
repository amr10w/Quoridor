"""Search helpers: fast BFS distance maps, shortest paths, wall pruning, move ordering.

All helpers operate purely on the `game/` contract without modifying `game/`.
Used by GreedyPlayer, MinimaxPlayer, AlphaBetaPlayer, and Evaluator.
"""
from collections import deque
from typing import FrozenSet, List, Optional, Set, Tuple

from game import GameState, Move, place_wall
from game.constants import BOARD_SIZE, GOAL_ROWS, WALL_GRID
from game.moves import move_pawn
from game.pathfinding import Square, Walls, edge_blocked

INF_DIST = 10_000
_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
Edge = Tuple[int, int, int, int]  # canonical undirected edge ((r1, c1), (r2, c2)) flattened


def _canonical_edge(r1: int, c1: int, r2: int, c2: int) -> Edge:
    if (r1, c1) <= (r2, c2):
        return (r1, c1, r2, c2)
    return (r2, c2, r1, c1)


def distance_to_goal_map(walls: Walls, goal_row: int) -> List[int]:
    """Compute shortest-path distance from every board square to `goal_row`.

    Returns a flat list of length `BOARD_SIZE * BOARD_SIZE` indexed by `r * 9 + c`.
    Unreachable squares keep value `INF_DIST`. Uses a single multi-source BFS
    from `goal_row` because wall edges are undirected.
    """
    size = BOARD_SIZE
    dist = [INF_DIST] * (size * size)
    queue: deque[Tuple[int, int, int]] = deque()
    row_offset = goal_row * size
    for c in range(size):
        dist[row_offset + c] = 0
        queue.append((goal_row, c, 0))

    while queue:
        r, c, d = queue.popleft()
        nd = d + 1
        # Check all four orthogonal neighbours directly to minimize generator overhead.
        if r > 0 and not (("H", r - 1, c) in walls or ("H", r - 1, c - 1) in walls):
            idx = (r - 1) * size + c
            if dist[idx] > nd:
                dist[idx] = nd
                queue.append((r - 1, c, nd))
        if r < size - 1 and not (("H", r, c) in walls or ("H", r, c - 1) in walls):
            idx = (r + 1) * size + c
            if dist[idx] > nd:
                dist[idx] = nd
                queue.append((r + 1, c, nd))
        if c > 0 and not (("V", r, c - 1) in walls or ("V", r - 1, c - 1) in walls):
            idx = r * size + (c - 1)
            if dist[idx] > nd:
                dist[idx] = nd
                queue.append((r, c - 1, nd))
        if c < size - 1 and not (("V", r, c) in walls or ("V", r - 1, c) in walls):
            idx = r * size + (c + 1)
            if dist[idx] > nd:
                dist[idx] = nd
                queue.append((r, c + 1, nd))

    return dist


def shortest_path_squares(
    walls: Walls,
    start: Square,
    goal_row: int,
    dist_map: Optional[List[int]] = None,
) -> List[Square]:
    """Return one shortest path of squares from `start` to `goal_row`.

    Returns an empty list if `start` cannot reach `goal_row`.
    """
    if dist_map is None:
        dist_map = distance_to_goal_map(walls, goal_row)
    size = BOARD_SIZE
    r, c = start
    cur_dist = dist_map[r * size + c]
    if cur_dist >= INF_DIST:
        return []

    path: List[Square] = [(r, c)]
    while cur_dist > 0:
        moved = False
        for dr, dc in _DIRECTIONS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < size and 0 <= nc < size:
                if not edge_blocked(walls, r, c, dr, dc):
                    if dist_map[nr * size + nc] == cur_dist - 1:
                        r, c = nr, nc
                        cur_dist -= 1
                        path.append((r, c))
                        moved = True
                        break
        if not moved:
            return []
    return path


def path_edges(path: List[Square]) -> Set[Edge]:
    """Convert a sequence of path squares into a set of canonical undirected edges."""
    edges: Set[Edge] = set()
    for i in range(len(path) - 1):
        r1, c1 = path[i]
        r2, c2 = path[i + 1]
        edges.add(_canonical_edge(r1, c1, r2, c2))
    return edges


def wall_blocked_edges(orientation: str, r: int, c: int) -> Tuple[Edge, Edge]:
    """Return the two board edges blocked by placing a wall at `(orientation, r, c)`."""
    if orientation == "H":
        return (
            (r, c, r + 1, c),
            (r, c + 1, r + 1, c + 1),
        )
    return (
        (r, c, r, c + 1),
        (r + 1, c, r + 1, c + 1),
    )


def wall_cuts_edges(orientation: str, r: int, c: int, edges: Set[Edge]) -> bool:
    """True if wall `(orientation, r, c)` blocks at least one edge in `edges`."""
    e1, e2 = wall_blocked_edges(orientation, r, c)
    return e1 in edges or e2 in edges


def wall_geometrically_legal(walls: Walls, orientation: str, r: int, c: int) -> bool:
    """Fast check for bounds/overlap/crossing without running BFS path checks."""
    if not (0 <= r < WALL_GRID and 0 <= c < WALL_GRID):
        return False
    if (orientation, r, c) in walls:
        return False
    other = "V" if orientation == "H" else "H"
    if (other, r, c) in walls:
        return False
    if orientation == "H":
        if ("H", r, c - 1) in walls or ("H", r, c + 1) in walls:
            return False
    else:
        if ("V", r - 1, c) in walls or ("V", r + 1, c) in walls:
            return False
    return True


def _has_path_bfs(walls: Walls, start: Square, goal_row: int) -> bool:
    """Fast boolean reachability check (stops immediately on reaching `goal_row`)."""
    if start[0] == goal_row:
        return True
    size = BOARD_SIZE
    visited = [False] * (size * size)
    r0, c0 = start
    visited[r0 * size + c0] = True
    queue: deque[Square] = deque([(r0, c0)])
    while queue:
        r, c = queue.popleft()
        if r > 0 and not (("H", r - 1, c) in walls or ("H", r - 1, c - 1) in walls):
            nr = r - 1
            idx = nr * size + c
            if not visited[idx]:
                if nr == goal_row:
                    return True
                visited[idx] = True
                queue.append((nr, c))
        if r < size - 1 and not (("H", r, c) in walls or ("H", r, c - 1) in walls):
            nr = r + 1
            idx = nr * size + c
            if not visited[idx]:
                if nr == goal_row:
                    return True
                visited[idx] = True
                queue.append((nr, c))
        if c > 0 and not (("V", r, c - 1) in walls or ("V", r - 1, c - 1) in walls):
            idx = r * size + (c - 1)
            if not visited[idx]:
                visited[idx] = True
                queue.append((r, c - 1))
        if c < size - 1 and not (("V", r, c) in walls or ("V", r - 1, c) in walls):
            idx = r * size + (c + 1)
            if not visited[idx]:
                visited[idx] = True
                queue.append((r, c + 1))
    return False


def wall_is_legal_fast(
    state: GameState,
    orientation: str,
    r: int,
    c: int,
    p0_edges: Optional[Set[Edge]] = None,
    p1_edges: Optional[Set[Edge]] = None,
) -> bool:
    """Exact wall legality check that skips BFS whenever existing paths stay intact.

    Theorem: if a wall does not cut any edge of player `p`'s existing shortest path,
    that path remains valid and `p` is guaranteed not to be trapped.
    """
    if state.walls_left[state.turn] <= 0:
        return False
    walls = state.walls
    if not wall_geometrically_legal(walls, orientation, r, c):
        return False

    cuts_p0 = True if p0_edges is None else wall_cuts_edges(orientation, r, c, p0_edges)
    cuts_p1 = True if p1_edges is None else wall_cuts_edges(orientation, r, c, p1_edges)
    if not cuts_p0 and not cuts_p1:
        return True

    trial = walls | {(orientation, r, c)}
    if cuts_p0 and not _has_path_bfs(trial, state.pawns[0], GOAL_ROWS[0]):
        return False
    if cuts_p1 and not _has_path_bfs(trial, state.pawns[1], GOAL_ROWS[1]):
        return False
    return True


def pawn_moves_for(state: GameState, player: int) -> List[Move]:
    """Return all legal pawn moves for `player` (even if it is not `player`'s turn)."""
    r, c = state.pawns[player]
    opp = state.pawns[1 - player]
    walls = state.walls
    size = BOARD_SIZE
    moves: List[Move] = []

    for dr, dc in _DIRECTIONS:
        nr, nc = r + dr, c + dc
        if not (0 <= nr < size and 0 <= nc < size):
            continue
        if edge_blocked(walls, r, c, dr, dc):
            continue

        if (nr, nc) != opp:
            moves.append(move_pawn(nr, nc))
            continue

        # Straight jump over adjacent opponent.
        jr, jc = nr + dr, nc + dc
        if (0 <= jr < size and 0 <= jc < size
                and not edge_blocked(walls, nr, nc, dr, dc)):
            moves.append(move_pawn(jr, jc))
        else:
            # Diagonal side-jumps when straight jump is blocked by wall or edge.
            for pdr, pdc in ((dc, dr), (-dc, -dr)):
                sr, sc = nr + pdr, nc + pdc
                if (0 <= sr < size and 0 <= sc < size
                        and not edge_blocked(walls, nr, nc, pdr, pdc)):
                    moves.append(move_pawn(sr, sc))

    return moves


def _wall_anchors_near_squares(squares: Set[Square], radius: int = 1) -> Set[Tuple[int, int]]:
    """Return wall anchors `(r, c)` within `radius` of any square in `squares`."""
    anchors: Set[Tuple[int, int]] = set()
    for sr, sc in squares:
        # A wall anchor (r, c) touches squares (r,c), (r,c+1), (r+1,c), (r+1,c+1).
        r_min = max(0, sr - radius)
        r_max = min(WALL_GRID - 1, sr + radius - 1)
        c_min = max(0, sc - radius)
        c_max = min(WALL_GRID - 1, sc + radius - 1)
        for r in range(r_min, r_max + 1):
            for c in range(c_min, c_max + 1):
                anchors.add((r, c))
    return anchors


def _wall_anchors_near_walls(walls: Walls) -> Set[Tuple[int, int]]:
    """Return valid anchors touching existing walls to keep relevant block-extensions."""
    anchors: Set[Tuple[int, int]] = set()
    for orientation, wr, wc in walls:
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = wr + dr, wc + dc
                if 0 <= nr < WALL_GRID and 0 <= nc < WALL_GRID:
                    anchors.add((nr, nc))
    return anchors


def candidate_wall_moves(
    state: GameState,
    *,
    my_path: Optional[List[Square]] = None,
    opp_path: Optional[List[Square]] = None,
    radius: int = 1,
    include_near_existing_walls: bool = False,
) -> List[Move]:
    """Return legal wall moves pruned to those near pawns and shortest paths."""
    if state.walls_left[state.turn] <= 0 or state.is_terminal():
        return []

    me = state.turn
    opp = 1 - me
    walls = state.walls

    if my_path is None:
        my_path = shortest_path_squares(walls, state.pawns[me], GOAL_ROWS[me])
    if opp_path is None:
        opp_path = shortest_path_squares(walls, state.pawns[opp], GOAL_ROWS[opp])

    focus_squares: Set[Square] = {state.pawns[me], state.pawns[opp]}
    focus_squares.update(my_path)
    focus_squares.update(opp_path)

    anchors = _wall_anchors_near_squares(focus_squares, radius=radius)
    if include_near_existing_walls and walls:
        anchors.update(_wall_anchors_near_walls(walls))

    p0_path, p1_path = (my_path, opp_path) if me == 0 else (opp_path, my_path)
    p0_edges = path_edges(p0_path) if p0_path else None
    p1_edges = path_edges(p1_path) if p1_path else None

    result: List[Move] = []
    for r, c in anchors:
        for orientation in ("H", "V"):
            if wall_is_legal_fast(state, orientation, r, c, p0_edges, p1_edges):
                result.append(place_wall(r, c, orientation))
    return result


def ordered_moves(
    state: GameState,
    *,
    use_wall_pruning: bool = True,
    use_move_ordering: bool = True,
    wall_radius: int = 1,
    tt_move: Optional[Move] = None,
) -> List[Move]:
    """Generate legal candidate moves with strong move ordering.

    Ordering priority:
      1. `tt_move` (transposition table / previous best move), if legal
      2. Winning pawn moves (reaching the goal row)
      3. Pawn moves ordered by shortest-path distance to goal (ascending)
      4. Wall moves near the opponent's path first (direct path cuts first,
         ordered by proximity to the opponent pawn), then other near walls.
    """
    if state.is_terminal():
        return []

    me = state.turn
    opp = 1 - me
    walls = state.walls
    my_goal = GOAL_ROWS[me]
    opp_goal = GOAL_ROWS[opp]

    pawn_moves = pawn_moves_for(state, me)

    if not use_move_ordering and not use_wall_pruning:
        moves = state.legal_moves()
        if tt_move is not None and tt_move in moves:
            moves.remove(tt_move)
            moves.insert(0, tt_move)
        return moves

    my_dist_map = distance_to_goal_map(walls, my_goal)
    opp_dist_map = distance_to_goal_map(walls, opp_goal)

    if use_move_ordering:
        pawn_moves.sort(key=lambda m: my_dist_map[m[1] * BOARD_SIZE + m[2]])

    wall_moves: List[Move] = []
    if state.walls_left[me] > 0:
        my_path = shortest_path_squares(walls, state.pawns[me], my_goal, my_dist_map)
        opp_path = shortest_path_squares(walls, state.pawns[opp], opp_goal, opp_dist_map)

        if use_wall_pruning:
            wall_moves = candidate_wall_moves(
                state,
                my_path=my_path,
                opp_path=opp_path,
                radius=wall_radius,
            )
        else:
            p0_path, p1_path = (my_path, opp_path) if me == 0 else (opp_path, my_path)
            p0_edges = path_edges(p0_path) if p0_path else None
            p1_edges = path_edges(p1_path) if p1_path else None
            for orientation in ("H", "V"):
                for r in range(WALL_GRID):
                    for c in range(WALL_GRID):
                        if wall_is_legal_fast(state, orientation, r, c, p0_edges, p1_edges):
                            wall_moves.append(place_wall(r, c, orientation))

        if use_move_ordering and wall_moves:
            opp_edges = path_edges(opp_path)
            my_edges = path_edges(my_path)
            opp_r, opp_c = state.pawns[opp]
            me_r, me_c = state.pawns[me]

            def wall_sort_key(w: Move) -> Tuple[int, int, int]:
                _, wr, wc, ori = w
                cuts_opp = wall_cuts_edges(ori, wr, wc, opp_edges)
                cuts_me = wall_cuts_edges(ori, wr, wc, my_edges)
                # Prefer walls cutting opponent path without hurting our own path.
                if cuts_opp and not cuts_me:
                    tier = 0
                elif cuts_opp:
                    tier = 1
                elif not cuts_me:
                    tier = 2
                else:
                    tier = 3
                dist_opp = abs(wr + 0.5 - opp_r) + abs(wc + 0.5 - opp_c)
                dist_me = abs(wr + 0.5 - me_r) + abs(wc + 0.5 - me_c)
                return (tier, int(dist_opp * 2), int(dist_me * 2))

            wall_moves.sort(key=wall_sort_key)

    moves = pawn_moves + wall_moves

    # Ensure tt_move is placed first only if it is actually present & legal.
    if tt_move is not None:
        try:
            idx = moves.index(tt_move)
            if idx > 0:
                moves.pop(idx)
                moves.insert(0, tt_move)
        except ValueError:
            if state.is_legal(tt_move):
                moves.insert(0, tt_move)

    return moves
