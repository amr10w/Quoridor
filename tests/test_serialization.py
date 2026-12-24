"""Round-trip and validation unit tests for JSON GameState save/load (issue #14)."""
import json
import random

import pytest

from game import (
    GameState,
    load_state,
    move_pawn,
    place_wall,
    save_state,
    state_from_dict,
    state_from_json,
    state_to_dict,
    state_to_json,
)


def test_initial_state_json_round_trip():
    state = GameState()
    raw = state.to_json()
    restored = GameState.from_json(raw)
    assert restored == state
    assert hash(restored) == hash(state)
    assert restored.legal_moves() == state.legal_moves()


def test_midgame_state_file_round_trip(tmp_path):
    state = (
        GameState()
        .apply(move_pawn(7, 4))
        .apply(place_wall(4, 3, "H"))
        .apply(place_wall(2, 5, "V"))
        .apply(move_pawn(1, 4))
    )
    save_path = tmp_path / "nested" / "midgame.quoridor.json"
    written = save_state(state, save_path)
    assert written == save_path and save_path.is_file()

    restored = load_state(save_path)
    assert restored == state
    assert restored.pawns == state.pawns
    assert restored.walls_left == state.walls_left
    assert restored.walls == state.walls
    assert restored.turn == state.turn


def test_random_playout_round_trip_every_ply(tmp_path):
    rng = random.Random(2026)
    state = GameState()
    path = tmp_path / "playout.quoridor.json"

    for _ in range(30):
        save_state(state, path)
        loaded = load_state(path)
        assert loaded == state
        assert set(loaded.legal_moves()) == set(state.legal_moves())
        if state.is_terminal():
            break
        state = state.apply(rng.choice(state.legal_moves()))


def test_serialization_is_deterministic():
    s1 = GameState(walls=frozenset({("V", 5, 2), ("H", 1, 3), ("H", 4, 0)}))
    s2 = GameState(walls=frozenset({("H", 4, 0), ("V", 5, 2), ("H", 1, 3)}))
    assert state_to_json(s1) == state_to_json(s2)
    assert state_from_dict(state_to_dict(s1)) == s1


def test_terminal_state_round_trip():
    terminal = GameState(pawns=((0, 4), (4, 4)), walls_left=(7, 8), turn=1)
    restored = state_from_json(state_to_json(terminal))
    assert restored == terminal
    assert restored.is_terminal() and restored.winner() == 0


@pytest.mark.parametrize(
    "bad_payload",
    [
        "not json at all",
        "[]",
        json.dumps({"version": 99, "pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [], "turn": 0}),
        json.dumps({"board_size": 7, "pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [], "turn": 0}),
        json.dumps({"pawns": [[8, 4]], "walls_left": [10, 10], "walls": [], "turn": 0}),
        json.dumps({"pawns": [[9, 4], [0, 4]], "walls_left": [10, 10], "walls": [], "turn": 0}),
        json.dumps({"pawns": [[4, 4], [4, 4]], "walls_left": [10, 10], "walls": [], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [11, 10], "walls": [], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [-1, 10], "walls": [], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [], "turn": 2}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [], "turn": True}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [["X", 0, 0]], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [["H", 8, 0]], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [["H", 4, 4], ["H", 4, 4]], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [["H", 4, 4], ["V", 4, 4]], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [["H", 4, 4], ["H", 4, 5]], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "walls": [["V", 4, 4], ["V", 5, 4]], "turn": 0}),
        json.dumps({"pawns": [[8, 4], [0, 4]], "walls_left": [10, 10], "turn": 0}),  # missing walls
    ],
)
def test_invalid_payloads_rejected(bad_payload):
    with pytest.raises(ValueError):
        state_from_json(bad_payload)
