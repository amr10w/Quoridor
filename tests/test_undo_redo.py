"""Unit tests for move-stack undo/redo in engine (`GameHistory`) and UI (`Match`)."""
import pytest

from game import GameHistory, GameState, IllegalMoveError, move_pawn, place_wall
from ui.app import Match, apply_match_move, redo_match_move, resign_match, undo_match_move


def test_game_history_undo_redo_sequence():
    history = GameHistory()
    s0 = history.state
    assert not history.can_undo and not history.can_redo
    assert history.undo() is None and history.redo() is None

    m1 = move_pawn(7, 4)
    m2 = place_wall(3, 3, "H")
    m3 = move_pawn(6, 4)

    s1 = history.apply(m1)
    s2 = history.apply(m2)
    s3 = history.apply(m3)

    assert history.moves == (m1, m2, m3)
    assert history.can_undo and not history.can_redo

    assert history.undo() == m3 and history.state == s2
    assert history.undo() == m2 and history.state == s1
    assert history.can_redo

    assert history.redo() == m2 and history.state == s2
    assert history.redo() == m3 and history.state == s3
    assert history.redo() is None

    # Undo all the way back to the starting state.
    assert history.undo() == m3
    assert history.undo() == m2
    assert history.undo() == m1
    assert history.state == s0
    assert history.moves == ()


def test_game_history_new_move_clears_redo_stack():
    history = GameHistory()
    history.apply(move_pawn(7, 4))
    history.apply(move_pawn(1, 4))
    assert history.undo() == move_pawn(1, 4)
    assert history.can_redo

    # Branching to a different move discards the old redo branch.
    alt = place_wall(4, 4, "V")
    history.apply(alt)
    assert not history.can_redo
    assert history.redo() is None
    assert history.moves == (move_pawn(7, 4), alt)


def test_game_history_illegal_move_leaves_stacks_unchanged():
    history = GameHistory()
    s0 = history.state
    with pytest.raises(IllegalMoveError):
        history.apply(move_pawn(0, 0))
    assert history.state == s0
    assert not history.can_undo and not history.can_redo


def test_game_history_reset_clears_stacks():
    history = GameHistory()
    history.apply(move_pawn(7, 4))
    history.undo()
    assert history.can_redo

    custom = GameState(pawns=((5, 4), (3, 4)), turn=1)
    history.reset(custom)
    assert history.state == custom
    assert not history.can_undo and not history.can_redo


def test_ui_match_undo_redo_restores_state_walls_and_history():
    match = Match()
    assert apply_match_move(match, move_pawn(7, 4)) == (True, None)
    s1 = match.state.copy()
    assert apply_match_move(match, place_wall(3, 3, "H")) == (True, None)
    s2 = match.state.copy()

    assert undo_match_move(match)
    assert match.state == s1
    assert match.last_wall is None
    assert match.wall_owners == {}
    assert match.move_history == ["P1: moved to e2"]

    assert redo_match_move(match)
    assert match.state == s2
    assert match.last_wall == ("H", 3, 3)
    assert match.wall_owners == {("H", 3, 3): 1}
    assert match.move_history == ["P1: moved to e2", "P2: placed wall d6h"]
    assert not redo_match_move(match)

    # New move after undo clears redo stack.
    assert undo_match_move(match)
    assert apply_match_move(match, move_pawn(1, 4)) == (True, None)
    assert not redo_match_move(match)


def test_ui_match_resign_blocks_redo():
    match = Match()
    assert apply_match_move(match, move_pawn(7, 4)) == (True, None)
    assert undo_match_move(match)
    assert resign_match(match)
    assert not redo_match_move(match)
