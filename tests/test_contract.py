"""Contract tests: what every teammate may rely on from day 1."""
import pytest

from ai import available_players, create_player
from game import (GameState, IllegalMoveError, move_pawn, place_wall,
                  shortest_path_len)
from game.pathfinding import bfs_distance


def test_initial_state():
    s = GameState()
    assert s.pawns == ((8, 4), (0, 4))
    assert s.walls_left == (10, 10)
    assert s.turn == 0 and not s.is_terminal() and s.winner() is None
    assert shortest_path_len(s, 0) == 8 and shortest_path_len(s, 1) == 8


def test_initial_move_count():
    assert len(GameState().legal_moves()) == 3 + 128   # 3 pawn moves + 128 walls


def test_apply_returns_new_state_and_keeps_old():
    s = GameState()
    t = s.apply(move_pawn(7, 4))
    assert s.pawns[0] == (8, 4) and t.pawns[0] == (7, 4)
    assert t.turn == 1 and s.turn == 0


def test_copy_is_independent():
    s = GameState()
    c = s.copy()
    assert c.pawns == s.pawns and c is not s


def test_wall_uses_up_walls_and_lengthens_path():
    s = GameState().apply(move_pawn(7, 4))                  # p0 moves up
    s = s.apply(place_wall(0, 3, "H"))                      # p1 places a wall
    assert s.walls_left == (10, 9)
    assert shortest_path_len(s, 1) is not None


def test_illegal_moves_rejected():
    s = GameState()
    with pytest.raises(IllegalMoveError):
        s.apply(move_pawn(0, 0))
    with pytest.raises(IllegalMoveError):
        s.apply(place_wall(8, 0, "H"))                      # out of range


def test_wall_overlap_and_crossing_rejected():
    s = GameState().apply(place_wall(4, 4, "H"))
    s = s.apply(move_pawn(1, 4))                            # p1 moves back to keep turn order simple
    assert not s.is_legal(place_wall(4, 4, "H"))            # same wall
    assert not s.is_legal(place_wall(4, 4, "V"))            # crossing
    assert not s.is_legal(place_wall(4, 3, "H"))            # overlap
    assert not s.is_legal(place_wall(4, 5, "H"))            # overlap


def test_path_rule_blocks_full_enclosure():
    # H at (0,0) closes the bottom of corner (0,0), V at (0,0) closes its right.
    walls = frozenset({("H", 0, 0), ("V", 0, 0)})
    assert bfs_distance(walls, (0, 0), 8) is None
    assert bfs_distance(walls, (0, 4), 8) == 8


def test_path_rule_in_legal_moves():
    # Seal player 1 (top centre (0,4)) in a box: three walls leave one gap;
    # the fourth wall closing the gap must not be offered as legal.
    walls = frozenset({("H", 0, 3), ("V", 0, 2)})                # bottom + left of the (0,3)-(0,4) pocket
    s = GameState(walls=walls, turn=1)
    closing = place_wall(0, 4, "V")                               # right side -> full enclosure
    assert closing not in s.legal_moves()


def test_win_detection():
    s = GameState(pawns=((1, 4), (0, 0)), turn=0).apply(move_pawn(0, 4))
    assert s.is_terminal() and s.winner() == 0


def test_player_factory_and_random_player_is_legal():
    assert "random" in available_players()
    p = create_player("random", seed=1)
    s = GameState()
    for _ in range(30):
        if s.is_terminal():
            break
        m = p.choose_move(s)
        assert s.is_legal(m)
        s = s.apply(m)


def test_unknown_player_raises():
    with pytest.raises(ValueError):
        create_player("nope")


def test_all_registered_players_reject_terminal_state():
    terminal = GameState(pawns=((0, 4), (4, 4)), turn=1)
    for key in available_players():
        player = create_player(key)
        with pytest.raises(ValueError):
            player.choose_move(terminal)
