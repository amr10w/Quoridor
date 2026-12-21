"""Unit tests for legal_moves(), win detection, immutability, and fast copy/apply."""
import random
import time

import pytest

from game import BOARD_SIZE, GameState, IllegalMoveError, move_pawn, place_wall
from game.moves import is_pawn_move, is_wall_move


def test_legal_moves_contains_pawn_and_wall_moves_and_no_duplicates():
    s = GameState()
    moves = s.legal_moves()
    assert len(moves) == len(set(moves))
    assert any(is_pawn_move(m) for m in moves)
    assert any(is_wall_move(m) for m in moves)
    assert all(s.is_legal(m) for m in moves)


def test_legal_moves_empty_and_is_legal_false_when_terminal():
    s = GameState(pawns=((0, 4), (4, 4)), turn=1)
    assert s.is_terminal() and s.winner() == 0
    assert s.legal_moves() == []
    assert not s.is_legal(move_pawn(5, 4))
    assert not s.is_legal(place_wall(4, 4, "H"))
    with pytest.raises(IllegalMoveError):
        s.apply(move_pawn(5, 4))


def test_win_detection_any_column_on_goal_row():
    for col in range(BOARD_SIZE):
        s0 = GameState(pawns=((0, col), (4, 4)), turn=1)
        assert s0.is_terminal() and s0.winner() == 0

        s1 = GameState(pawns=((4, 4), (8, col)), turn=0)
        assert s1.is_terminal() and s1.winner() == 1


def test_non_terminal_state_has_no_winner():
    s = GameState(pawns=((1, 4), (7, 4)), turn=0)
    assert not s.is_terminal()
    assert s.winner() is None


def test_malformed_move_rejected_by_is_legal_and_apply():
    s = GameState()
    bad_moves = [
        ("X", 0, 0),
        (),
        None,
        "M",
        ("M", 7),
        ("M", 7, 4, "extra"),
        ("M", 7.0, 4),
        ("M", True, 4),
        ("W", 4, 4),
        ("W", 4, 4, "H", "extra"),
        ("W", 4.5, 4, "H"),
        ("W", True, 4, "H"),
        ("W", 4, 4, 123),
    ]
    for bad in bad_moves:
        assert not s.is_legal(bad), f"expected illegal: {bad!r}"
        with pytest.raises(IllegalMoveError):
            s.apply(bad)


def test_legal_moves_matches_bruteforce_wall_checks():
    """Optimized path-cut legal_moves() must match brute-force legality on every state."""
    rng = random.Random(123)
    s = GameState()
    for _ in range(40):
        if s.is_terminal():
            break
        fast_moves = set(s.legal_moves())
        expected = set(s._pawn_moves())
        if s.walls_left[s.turn] > 0:
            for ori in ("H", "V"):
                for r in range(BOARD_SIZE - 1):
                    for c in range(BOARD_SIZE - 1):
                        if s.wall_rejection_reason(ori, r, c) is None:
                            expected.add(place_wall(r, c, ori))
        assert fast_moves == expected
        s = s.apply(rng.choice(sorted(fast_moves)))


def test_copy_and_apply_immutability_and_equality():
    s = GameState()
    c = s.copy()
    assert c == s and c is not s
    assert hash(c) == hash(s)

    t = s.apply(move_pawn(7, 4))
    assert t != s
    assert s.pawns == ((8, 4), (0, 4))
    assert t.pawns == ((7, 4), (0, 4))
    assert t.turn == 1


def test_apply_unchecked_matches_apply():
    s = GameState()
    for m in (move_pawn(7, 4), place_wall(4, 4, "H")):
        assert s.apply(m, validate=False) == s.apply(m)


def test_state_is_hashable_in_set_and_dict():
    s1 = GameState()
    s2 = s1.copy()
    s3 = s1.apply(move_pawn(7, 4))
    seen = {s1, s2, s3}
    assert len(seen) == 2


def test_random_playout_consistency():
    rng = random.Random(42)
    s = GameState()
    for _ in range(80):
        if s.is_terminal():
            assert s.legal_moves() == []
            break
        moves = s.legal_moves()
        assert len(moves) > 0
        m = rng.choice(moves)
        assert s.is_legal(m)
        nxt = s.apply(m)
        assert nxt.turn == 1 - s.turn
        s = nxt


def test_fast_copy_and_apply_speed():
    s = GameState()
    m0 = move_pawn(7, 4)
    m1 = move_pawn(1, 4)
    start = time.perf_counter()
    for _ in range(1000):
        c = s.copy()
        s1 = c.apply(m0, validate=False)
        s1.apply(m1, validate=False)
    elapsed = time.perf_counter() - start
    assert elapsed < 0.5
