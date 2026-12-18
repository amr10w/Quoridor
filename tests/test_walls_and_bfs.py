"""Unit tests for wall placement rules, immutability, and BFS path rule."""
import pytest

from game import GameState, IllegalMoveError, move_pawn, place_wall, shortest_path_len
from game.moves import is_wall_move


# --- 2-square span & bounds ----------------------------------------------

def test_horizontal_wall_blocks_two_squares_only():
    s = GameState(pawns=((4, 4), (0, 4)), walls=frozenset({("H", 4, 4)}), turn=0)
    # Blocks (4,4)->(5,4) and (4,5)->(5,5)
    assert not s.is_legal(move_pawn(5, 4))
    s2 = GameState(pawns=((4, 5), (0, 4)), walls=frozenset({("H", 4, 4)}), turn=0)
    assert not s2.is_legal(move_pawn(5, 5))
    # Does NOT block adjacent columns (4,3)->(5,3) or (4,6)->(5,6)
    s3 = GameState(pawns=((4, 3), (0, 4)), walls=frozenset({("H", 4, 4)}), turn=0)
    assert s3.is_legal(move_pawn(5, 3))
    s4 = GameState(pawns=((4, 6), (0, 4)), walls=frozenset({("H", 4, 4)}), turn=0)
    assert s4.is_legal(move_pawn(5, 6))


def test_vertical_wall_blocks_two_squares_only():
    walls = frozenset({("V", 4, 4)})
    # Blocks (4,4)->(4,5) and (5,4)->(5,5)
    assert not GameState(pawns=((4, 4), (0, 4)), walls=walls, turn=0).is_legal(move_pawn(4, 5))
    assert not GameState(pawns=((5, 4), (0, 4)), walls=walls, turn=0).is_legal(move_pawn(5, 5))
    # Does NOT block (3,4)->(3,5) or (6,4)->(6,5)
    assert GameState(pawns=((3, 4), (0, 4)), walls=walls, turn=0).is_legal(move_pawn(3, 5))
    assert GameState(pawns=((6, 4), (0, 4)), walls=walls, turn=0).is_legal(move_pawn(6, 5))


def test_wall_bounds_and_invalid_orientation_rejected():
    s = GameState()
    for bad in (
        place_wall(-1, 0, "H"),
        place_wall(0, -1, "V"),
        place_wall(8, 0, "H"),
        place_wall(0, 8, "V"),
        ("W", 3, 3, "X"),
        ("W", 3, 3, "h"),
    ):
        assert not s.is_legal(bad)
        with pytest.raises(IllegalMoveError):
            s.apply(bad)


# --- Overlap, crossing, and legal touching -------------------------------

def test_horizontal_overlap_and_crossing_rejected():
    s = GameState(walls=frozenset({("H", 4, 4)}), turn=0)
    assert s.wall_rejection_reason("H", 4, 4) == "wall already placed"
    assert s.wall_rejection_reason("V", 4, 4) == "wall crosses an existing wall"
    assert s.wall_rejection_reason("H", 4, 3) == "wall overlaps an existing wall"
    assert s.wall_rejection_reason("H", 4, 5) == "wall overlaps an existing wall"


def test_vertical_overlap_and_crossing_rejected():
    s = GameState(walls=frozenset({("V", 4, 4)}), turn=0)
    assert s.wall_rejection_reason("V", 4, 4) == "wall already placed"
    assert s.wall_rejection_reason("H", 4, 4) == "wall crosses an existing wall"
    assert s.wall_rejection_reason("V", 3, 4) == "wall overlaps an existing wall"
    assert s.wall_rejection_reason("V", 5, 4) == "wall overlaps an existing wall"


def test_end_to_end_and_t_junction_walls_are_legal():
    s = GameState(walls=frozenset({("H", 4, 4)}), turn=0)
    # End-to-end touching (no overlap)
    assert s.is_legal(place_wall(4, 2, "H"))
    assert s.is_legal(place_wall(4, 6, "H"))
    # Perpendicular T-junctions (not crossing at center)
    assert s.is_legal(place_wall(3, 4, "V"))
    assert s.is_legal(place_wall(5, 4, "V"))
    assert s.is_legal(place_wall(4, 3, "V"))
    assert s.is_legal(place_wall(4, 5, "V"))


# --- Immutability & wall count -------------------------------------------

def test_walls_are_immutable_and_decrement_count():
    s0 = GameState()
    s1 = s0.apply(place_wall(4, 4, "H"))
    assert s0.walls == frozenset()
    assert s0.walls_left == (10, 10)
    assert s1.walls == frozenset({("H", 4, 4)})
    assert s1.walls_left == (9, 10)
    assert isinstance(s1.walls, frozenset)


def test_zero_walls_left_blocks_all_wall_moves():
    s = GameState(walls_left=(0, 10), turn=0)
    assert not any(is_wall_move(m) for m in s.legal_moves())
    assert s.wall_rejection_reason("H", 4, 4) == "no walls left"
    with pytest.raises(IllegalMoveError):
        s.apply(place_wall(4, 4, "H"))


# --- BFS path rule & shortest_path_len -----------------------------------

def test_path_rule_rejects_full_horizontal_barrier():
    # Four H walls cover cols 0..7 across row 4; only col 8 is open.
    # A vertical wall at (4, 7) or H wall at (4, 7) would not overlap?
    # Use H at (4,0), (4,2), (4,4), (4,6) -> cols 0..7 blocked, col 8 open.
    # Closing col 8 with H at (5, 7) + V at (4, 7) seals the entire board.
    walls = frozenset({("H", 4, 0), ("H", 4, 2), ("H", 4, 4), ("H", 4, 6), ("V", 4, 7)})
    s = GameState(walls=walls, turn=0)
    # Adding H at (5, 7) closes the last exit through col 8
    assert not s.is_legal(place_wall(5, 7, "H"))
    assert s.wall_rejection_reason("H", 5, 7) == "wall blocks a player's path"


def test_path_rule_rejects_self_enclosure():
    # Player 0 at bottom-left corner (8, 0) with H at (7, 0) blocking row 7 above (8,0)-(8,1).
    # Placing V at (7, 1) seals the right side of (8, 1) without crossing H(7, 0),
    # trapping player 0 inside the (8, 0)-(8, 1) pocket.
    s = GameState(pawns=((8, 0), (0, 4)), walls=frozenset({("H", 7, 0)}), turn=0)
    assert not s.is_legal(place_wall(7, 1, "V"))
    assert s.wall_rejection_reason("V", 7, 1) == "wall blocks a player's path"


def test_path_rule_allows_long_detour():
    # Block cols 0..7 on row 4; col 8 stays open -> legal, just longer path!
    walls = frozenset({("H", 4, 0), ("H", 4, 2), ("H", 4, 4)})
    s = GameState(walls=walls, turn=0)
    assert s.is_legal(place_wall(4, 6, "H"))
    s2 = s.apply(place_wall(4, 6, "H"))
    # Player 0 at (8,4) must go right 4 cols to col 8, up 8 rows -> 12 steps
    assert shortest_path_len(s2, 0) == 12
    assert shortest_path_len(s2, 1) == 12


def test_bfs_ignores_opponent_pawn_in_narrow_corridor():
    # Player 1 is at (0, 0) with only a 1-wide corridor down col 0, and player 0
    # stands right at (1, 0). Path rule must still see a valid path for player 1.
    walls = frozenset({("V", 0, 0)})
    s = GameState(pawns=((1, 0), (0, 0)), walls=walls, turn=0)
    assert shortest_path_len(s, 1) == 8
    assert s.is_legal(place_wall(2, 0, "V"))