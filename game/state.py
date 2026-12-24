"""GameState: immutable-style game position (the central contract object).

Design notes
------------
* `apply(move)` returns a NEW GameState and never mutates the old one. That makes
  undo/redo (a list of states), the AI search and save/load trivial and safe.
* GameState only holds data and applies moves (SRP). Path search lives in
  pathfinding.py; move encoding lives in moves.py.
"""
from typing import FrozenSet, List, Optional, Tuple

from .constants import BOARD_SIZE, GOAL_ROWS, START_POSITIONS, WALLS_PER_PLAYER, WALL_GRID
from .moves import Move, is_pawn_move, is_wall_move, move_pawn
from .pathfinding import Square, edge_blocked, has_path, shortest_path_blocking_walls


class IllegalMoveError(ValueError):
    """Raised when apply() receives a move that breaks the rules."""


class GameState:
    """Immutable snapshot of a two-player Quoridor position."""

    __slots__ = ("pawns", "walls_left", "walls", "turn")

    def __init__(self, pawns: Tuple[Square, Square] = START_POSITIONS,
                 walls_left: Tuple[int, int] = (WALLS_PER_PLAYER, WALLS_PER_PLAYER),
                 walls: FrozenSet[Tuple[str, int, int]] = frozenset(),
                 turn: int = 0):
        self.pawns = pawns
        self.walls_left = walls_left
        self.walls = walls
        self.turn = turn  # 0 or 1: whose move it is

    # ---- contract -------------------------------------------------------
    def copy(self) -> "GameState":
        """Return a shallow independent copy of this state."""
        return GameState(self.pawns, self.walls_left, self.walls, self.turn)

    def legal_moves(self) -> List[Move]:
        """Return all legal pawn and wall moves for the current player."""
        if self.is_terminal():
            return []
        moves = self._pawn_moves()
        if self.walls_left[self.turn] > 0:
            w = self.walls
            p0, p1 = self.pawns
            # Precompute one shortest path per player; walls off both paths skip reachability checks.
            p0_cut = shortest_path_blocking_walls(w, p0, GOAL_ROWS[0])
            p1_cut = shortest_path_blocking_walls(w, p1, GOAL_ROWS[1])
            for r in range(WALL_GRID):
                for c in range(WALL_GRID):
                    h_key = ("H", r, c)
                    v_key = ("V", r, c)
                    if h_key in w or v_key in w:
                        continue
                    # Horizontal wall at (r, c)
                    if ("H", r, c - 1) not in w and ("H", r, c + 1) not in w:
                        cuts_0 = p0_cut is None or h_key in p0_cut
                        cuts_1 = p1_cut is None or h_key in p1_cut
                        if not cuts_0 and not cuts_1:
                            moves.append(("W", r, c, "H"))
                        else:
                            trial = w | {h_key}
                            if (not cuts_0 or has_path(trial, p0, GOAL_ROWS[0])) and (
                                not cuts_1 or has_path(trial, p1, GOAL_ROWS[1])
                            ):
                                moves.append(("W", r, c, "H"))
                    # Vertical wall at (r, c)
                    if ("V", r - 1, c) not in w and ("V", r + 1, c) not in w:
                        cuts_0 = p0_cut is None or v_key in p0_cut
                        cuts_1 = p1_cut is None or v_key in p1_cut
                        if not cuts_0 and not cuts_1:
                            moves.append(("W", r, c, "V"))
                        else:
                            trial = w | {v_key}
                            if (not cuts_0 or has_path(trial, p0, GOAL_ROWS[0])) and (
                                not cuts_1 or has_path(trial, p1, GOAL_ROWS[1])
                            ):
                                moves.append(("W", r, c, "V"))
        return moves

    def pawn_moves_for(self, player: Optional[int] = None) -> List[Move]:
        """Return legal pawn moves (including straight/diagonal jumps) for `player`."""
        who = self.turn if player is None else player
        r, c = self.pawns[who]
        opp = self.pawns[1 - who]
        moves: List[Move] = []

        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE):
                continue
            if edge_blocked(self.walls, r, c, dr, dc):
                continue

            if (nr, nc) != opp:
                moves.append(move_pawn(nr, nc))
                continue

            # Opponent is adjacent with no wall between us: try straight jump.
            jr, jc = nr + dr, nc + dc
            if (0 <= jr < BOARD_SIZE and 0 <= jc < BOARD_SIZE
                    and not edge_blocked(self.walls, nr, nc, dr, dc)):
                moves.append(move_pawn(jr, jc))
            else:
                # Straight jump blocked by wall or board edge: try diagonal side-jumps.
                for pdr, pdc in ((dc, dr), (-dc, -dr)):
                    sr, sc = nr + pdr, nc + pdc
                    if (0 <= sr < BOARD_SIZE and 0 <= sc < BOARD_SIZE
                            and not edge_blocked(self.walls, nr, nc, pdr, pdc)):
                        moves.append(move_pawn(sr, sc))

        return moves

    def is_legal(self, move: Move) -> bool:
        """Return True if `move` is legal in this state for the current player."""
        if self.is_terminal():
            return False
        if is_pawn_move(move):
            return move in self._pawn_moves()
        if is_wall_move(move):
            return self.wall_rejection_reason(move[3], move[1], move[2]) is None
        return False

    def apply(self, move: Move, *, validate: bool = True) -> "GameState":
        """Return the new state after playing `move`, optionally skipping validation."""
        if validate:
            if self.is_terminal():
                raise IllegalMoveError("game is already over")
            if is_wall_move(move):
                reason = self.wall_rejection_reason(move[3], move[1], move[2])
                if reason is not None:
                    raise IllegalMoveError(f"illegal wall {move}: {reason}")
            elif not self.is_legal(move):
                raise IllegalMoveError(f"illegal move: {move}")
        p0, p1 = self.pawns
        if move[0] == "M":
            new_pawns = ((move[1], move[2]), p1) if self.turn == 0 else (p0, (move[1], move[2]))
            return GameState(new_pawns, self.walls_left, self.walls, 1 - self.turn)
        w0, w1 = self.walls_left
        new_walls = self.walls | {(move[3], move[1], move[2])}
        new_walls_left = (w0 - 1, w1) if self.turn == 0 else (w0, w1 - 1)
        return GameState(self.pawns, new_walls_left, new_walls, 1 - self.turn)

    def is_terminal(self) -> bool:
        """Return True if either player has reached their goal row."""
        return self.winner() is not None

    def winner(self) -> Optional[int]:
        """Return winning player index (0 or 1), or None if the game is ongoing."""
        for player in (0, 1):
            if self.pawns[player][0] == GOAL_ROWS[player]:
                return player
        return None

    # ---- internals ------------------------------------------------------
    def _pawn_moves(self) -> List[Move]:
        return self.pawn_moves_for(self.turn)

    def _wall_is_legal(self, orientation: str, r: int, c: int) -> bool:
        return self.wall_rejection_reason(orientation, r, c) is None

    def wall_rejection_reason(self, orientation: str, r: int, c: int) -> Optional[str]:
        """Return None if placing this wall is legal, else a short reason string."""
        if self.walls_left[self.turn] <= 0:
            return "no walls left"
        if orientation not in ("H", "V"):
            return "invalid wall orientation"
        if not (isinstance(r, int) and not isinstance(r, bool)
                and isinstance(c, int) and not isinstance(c, bool)
                and 0 <= r < WALL_GRID and 0 <= c < WALL_GRID):
            return "wall out of bounds"
        w = self.walls
        if (orientation, r, c) in w:
            return "wall already placed"
        other = "V" if orientation == "H" else "H"
        if (other, r, c) in w:
            return "wall crosses an existing wall"
        if orientation == "H" and (("H", r, c - 1) in w or ("H", r, c + 1) in w):
            return "wall overlaps an existing wall"
        if orientation == "V" and (("V", r - 1, c) in w or ("V", r + 1, c) in w):
            return "wall overlaps an existing wall"
        trial = w | {(orientation, r, c)}
        if not has_path(trial, self.pawns[0], GOAL_ROWS[0]) or not has_path(trial, self.pawns[1], GOAL_ROWS[1]):
            return "wall blocks a player's path"
        return None

    def to_dict(self) -> dict:
        """Serialize this state to a JSON-compatible dictionary."""
        from .serialization import state_to_dict
        return state_to_dict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "GameState":
        """Reconstruct a `GameState` from a dictionary created by `to_dict()`."""
        from .serialization import state_from_dict
        return state_from_dict(data)

    def to_json(self, *, indent: Optional[int] = 2) -> str:
        """Serialize this state to a JSON string."""
        from .serialization import state_to_json
        return state_to_json(self, indent=indent)

    @classmethod
    def from_json(cls, raw: str) -> "GameState":
        """Reconstruct a `GameState` from a JSON string created by `to_json()`."""
        from .serialization import state_from_json
        return state_from_json(raw)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GameState):
            return NotImplemented
        return (self.turn == other.turn
                and self.pawns == other.pawns
                and self.walls_left == other.walls_left
                and self.walls == other.walls)

    def __hash__(self) -> int:
        return hash((self.pawns, self.walls_left, self.walls, self.turn))

    def __repr__(self) -> str:
        return (f"GameState(pawns={self.pawns}, walls_left={self.walls_left}, "
                f"turn={self.turn}, walls={sorted(self.walls)})")
