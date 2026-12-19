"""Tests for mouse-to-engine interaction."""
from game import GameState
from ui.app import apply_pawn_click
from ui.board import square_center
from ui.theme import DEFAULT_THEME


def test_clicking_legal_square_applies_engine_move_and_changes_turn():
    state = GameState()
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_lg)
    position = square_center(7, 4, origin)

    updated = apply_pawn_click(state, position, origin)

    assert updated.pawns[0] == (7, 4)
    assert updated.turn == 1
    assert state.pawns[0] == (8, 4)
    assert state.turn == 0


def test_clicking_illegal_square_or_outside_board_preserves_state():
    state = GameState()
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_lg)

    assert apply_pawn_click(state, square_center(0, 0, origin), origin) is state
    assert apply_pawn_click(state, (0, 0), origin) is state
