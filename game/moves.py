"""Move representation: immutable tuples, as agreed in the API contract.

    ("M", row, col)            move pawn to (row, col)
    ("W", row, col, "H"|"V")   place a wall anchored at intersection (row, col)

Wall anchor convention (intersection between 4 squares, top-left of the anchor):
    "H" at (r, c): blocks the edge between rows r and r+1, over columns c and c+1.
    "V" at (r, c): blocks the edge between cols c and c+1, over rows r and r+1.
Valid anchors are 0..7 in both coordinates.
"""
from typing import Literal, Tuple, Union

Orientation = Literal["H", "V"]
PawnMove = Tuple[str, int, int]
WallMove = Tuple[str, int, int, str]
Move = Union[PawnMove, WallMove]


def move_pawn(row: int, col: int) -> PawnMove:
    """Create a pawn-move tuple targeting board square `(row, col)`."""
    return ("M", row, col)


def place_wall(row: int, col: int, orientation: Orientation) -> WallMove:
    """Create a wall-placement tuple anchored at `(row, col)` with orientation `'H'` or `'V'`."""
    return ("W", row, col, orientation)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_pawn_move(move: object) -> bool:
    """Return True if `move` is a well-formed `('M', row, col)` pawn move tuple."""
    return (
        isinstance(move, tuple)
        and len(move) == 3
        and move[0] == "M"
        and _is_int(move[1])
        and _is_int(move[2])
    )


def is_wall_move(move: object) -> bool:
    """Return True if `move` is a well-formed `('W', row, col, orientation)` wall move tuple."""
    return (
        isinstance(move, tuple)
        and len(move) == 4
        and move[0] == "W"
        and _is_int(move[1])
        and _is_int(move[2])
        and isinstance(move[3], str)
    )
