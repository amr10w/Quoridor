"""Unit tests for board setup, orthogonal moves, wall blocking, and jumps."""
import pytest

from game import BOARD_SIZE, GameState, IllegalMoveError, WALLS_PER_PLAYER, move_pawn
from game.moves import is_pawn_move


def pawn_moves(state: GameState):
    return {m for m in state.legal_moves() if is_pawn_move(m)}


# --- Board model & basic orthogonal moves --------------------------------

def test_board_defaults():
    s = GameState()
    assert BOARD_SIZE == 9
    assert WALLS_PER_PLAYER == 10
    assert s.pawns == ((8, 4), (0, 4))
    assert s.walls_left == (10, 10)


def test_center_pawn_has_four_orthogonal_moves():
    s = GameState(pawns=((4, 4), (0, 4)), turn=0)
    assert pawn_moves(s) == {
        move_pawn(3, 4), move_pawn(5, 4), move_pawn(4, 3), move_pawn(4, 5)
    }


def test_corner_pawn_has_two_moves():
    s = GameState(pawns=((8, 0), (0, 4)), turn=0)
    assert pawn_moves(s) == {move_pawn(7, 0), move_pawn(8, 1)}


def test_orthogonal_moves_blocked_by_horizontal_and_vertical_walls():
    # H at (3, 4) blocks moving UP from (4, 4) -> (3, 4)
    # V at (4, 4) blocks moving RIGHT from (4, 4) -> (4, 5)
    walls = frozenset({("H", 3, 4), ("V", 4, 4)})
    s = GameState(pawns=((4, 4), (0, 4)), walls=walls, turn=0)
    assert pawn_moves(s) == {move_pawn(5, 4), move_pawn(4, 3)}


# --- Straight jumps ------------------------------------------------------

def test_straight_jump_vertical_and_no_diagonal():
    s = GameState(pawns=((4, 4), (3, 4)), turn=0)
    moves = pawn_moves(s)
    assert move_pawn(2, 4) in moves          # straight jump over opponent
    assert move_pawn(3, 4) not in moves      # cannot land on opponent
    assert move_pawn(3, 3) not in moves      # no diagonal when straight is open
    assert move_pawn(3, 5) not in moves


def test_straight_jump_horizontal():
    s = GameState(pawns=((4, 4), (4, 5)), turn=0)
    moves = pawn_moves(s)
    assert move_pawn(4, 6) in moves
    assert move_pawn(3, 5) not in moves
    assert move_pawn(5, 5) not in moves


def test_cannot_jump_through_wall_between_pawns():
    # Wall sits directly between (4, 4) and (3, 4)
    walls = frozenset({("H", 3, 4)})
    s = GameState(pawns=((4, 4), (3, 4)), walls=walls, turn=0)
    moves = pawn_moves(s)
    assert move_pawn(2, 4) not in moves
    assert move_pawn(3, 3) not in moves
    assert move_pawn(3, 5) not in moves


# --- Diagonal side-jumps -------------------------------------------------

def test_diagonal_jumps_when_wall_behind_opponent():
    # Opponent at (3, 4) has H wall behind them at (2, 4) -> blocks (3,4)->(2,4)
    walls = frozenset({("H", 2, 4)})
    s = GameState(pawns=((4, 4), (3, 4)), walls=walls, turn=0)
    moves = pawn_moves(s)
    assert move_pawn(2, 4) not in moves
    assert move_pawn(3, 3) in moves
    assert move_pawn(3, 5) in moves


def test_diagonal_jumps_when_opponent_on_board_edge():
    # Opponent at top edge (0, 4); straight jump to (-1, 4) is off-board
    s = GameState(pawns=((1, 4), (0, 4)), turn=0)
    moves = pawn_moves(s)
    assert move_pawn(0, 3) in moves
    assert move_pawn(0, 5) in moves


def test_diagonal_jump_partially_blocked_by_side_wall():
    # Wall behind opponent at (2, 4) AND vertical wall on opponent's right (3, 4)
    walls = frozenset({("H", 2, 4), ("V", 3, 4)})
    s = GameState(pawns=((4, 4), (3, 4)), walls=walls, turn=0)
    moves = pawn_moves(s)
    assert move_pawn(3, 3) in moves          # left diagonal open
    assert move_pawn(3, 5) not in moves      # right diagonal blocked by V wall


def test_diagonal_jump_in_corner_only_one_side_on_board():
    # Opponent in top-left corner (0, 0), player at (1, 0)
    s = GameState(pawns=((1, 0), (0, 0)), turn=0)
    moves = pawn_moves(s)
    assert move_pawn(0, 1) in moves
    assert len(moves) == 3  # (0, 1) diagonal + (2, 0) down + (1, 1) right


def test_diagonal_jump_fully_boxed_in():
    # Opponent at (3, 4) walled behind, left, and right
    walls = frozenset({("H", 2, 4), ("V", 3, 3), ("V", 3, 4)})
    s = GameState(pawns=((4, 4), (3, 4)), walls=walls, turn=0)
    moves = pawn_moves(s)
    assert move_pawn(2, 4) not in moves
    assert move_pawn(3, 3) not in moves
    assert move_pawn(3, 5) not in moves


def test_horizontal_diagonal_jumps_when_blocked():
    # Player at (4, 4), opponent at (4, 5), vertical wall behind opponent at (4, 5)
    walls = frozenset({("V", 4, 5)})
    s = GameState(pawns=((4, 4), (4, 5)), walls=walls, turn=0)
    moves = pawn_moves(s)
    assert move_pawn(4, 6) not in moves
    assert move_pawn(3, 5) in moves
    assert move_pawn(5, 5) in moves


# --- Player 1 symmetry & winning via jump --------------------------------

def test_player1_straight_jump_and_win():
    s = GameState(pawns=((7, 4), (6, 4)), turn=1)
    t = s.apply(move_pawn(8, 4))
    assert t.pawns[1] == (8, 4)
    assert t.is_terminal() and t.winner() == 1


def test_player0_wins_via_diagonal_jump():
    s = GameState(pawns=((1, 4), (0, 4)), turn=0)
    t = s.apply(move_pawn(0, 5))
    assert t.is_terminal() and t.winner() == 0


def test_illegal_diagonal_jump_raises():
    # Straight jump is open, so attempting a diagonal jump must fail
    s = GameState(pawns=((4, 4), (3, 4)), turn=0)
    with pytest.raises(IllegalMoveError):
        s.apply(move_pawn(3, 5))
