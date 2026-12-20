"""Unit tests for the linear heuristic Evaluator (Evaluation v1)."""
import pytest

from ai import DEFAULT_WEIGHTS, Evaluator
from ai.evaluator import LOSS_SCORE, WIN_SCORE
from game import GameState, move_pawn, place_wall


def test_default_weights_and_symmetry_on_initial_state():
    ev = Evaluator()
    assert ev.weights == DEFAULT_WEIGHTS
    s = GameState()
    assert ev.evaluate(s, 0) == pytest.approx(0.0)
    assert ev.evaluate(s, 1) == pytest.approx(0.0)
    assert ev.features(s, 0) == {
        "path_diff": 0.0,
        "wall_diff": 0.0,
        "mobility": 0.0,
        "post_jump_distance": 0.0,
    }


def test_invalid_weight_key_raises():
    with pytest.raises(ValueError, match="unknown weight"):
        Evaluator({"not_a_feature": 1.0})


def test_custom_weights_override_only_specified_keys():
    ev = Evaluator({"path_diff": 25.0})
    assert ev.weights["path_diff"] == 25.0
    assert ev.weights["wall_diff"] == DEFAULT_WEIGHTS["wall_diff"]


def test_terminal_scores():
    ev = Evaluator()
    p0_win = GameState(pawns=((1, 4), (0, 0)), turn=0).apply(move_pawn(0, 4))
    assert ev.evaluate(p0_win, 0) == WIN_SCORE
    assert ev.evaluate(p0_win, 1) == LOSS_SCORE

    p1_win = GameState(pawns=((8, 0), (7, 4)), turn=1).apply(move_pawn(8, 4))
    assert ev.evaluate(p1_win, 1) == WIN_SCORE
    assert ev.evaluate(p1_win, 0) == LOSS_SCORE


def test_evaluator_is_antisymmetric():
    ev = Evaluator()
    states = [
        GameState().apply(move_pawn(7, 4)),
        GameState(pawns=((4, 4), (3, 4)), walls_left=(8, 9), turn=0),
        GameState(
            pawns=((5, 2), (2, 6)),
            walls=frozenset({("H", 2, 5), ("H", 2, 7), ("V", 4, 2)}),
            walls_left=(7, 10),
            turn=1,
        ),
    ]
    for s in states:
        assert ev.evaluate(s, 0) == pytest.approx(-ev.evaluate(s, 1))


def test_path_and_wall_features_have_expected_signs():
    ev = Evaluator()
    # Player 0 is closer and has more walls left -> positive for player 0.
    s = GameState(pawns=((2, 4), (1, 4)), walls_left=(9, 4), turn=0)
    feats = ev.features(s, 0)
    assert feats["path_diff"] > 0
    assert feats["wall_diff"] == 5.0
    assert ev.evaluate(s, 0) > 0


def test_post_jump_distance_captures_straight_jump_advantage():
    ev = Evaluator()
    # p0 at (4,4) (path 4) can jump over p1 at (3,4) to (2,4) (post-jump 2).
    # p1 at (3,4) (path 5) can jump over p0 at (4,4) to (5,4) (post-jump 3).
    s = GameState(pawns=((4, 4), (3, 4)), turn=0)
    feats = ev.features(s, 0)
    assert feats["path_diff"] == 1.0
    assert feats["post_jump_distance"] == 1.0


def test_mobility_feature_rewards_more_pawn_options():
    ev = Evaluator()
    # p0 is boxed on left/right/bottom by walls; p1 is in the open center.
    walls = frozenset({("V", 4, 3), ("V", 4, 4), ("H", 4, 4)})
    s = GameState(pawns=((4, 4), (1, 4)), walls=walls, turn=0)
    feats = ev.features(s, 0)
    assert feats["mobility"] < 0


def test_changing_weights_changes_preferred_move():
    # Concrete position where a blocking wall lengthens p1's path by 2 (from 2 to 4)
    # without affecting p0's path, vs advancing p0 by 1 step.
    walls = frozenset({("V", 6, 3), ("V", 6, 5)})
    s = GameState(pawns=((5, 0), (6, 4)), walls=walls, walls_left=(5, 5), turn=0)
    advance = move_pawn(4, 0)         # path_diff +1, wall_diff  0
    block = place_wall(6, 4, "H")     # path_diff +2, wall_diff -1

    path_heavy = Evaluator({"path_diff": 10.0, "wall_diff": 1.0, "mobility": 0.0, "post_jump_distance": 0.0})
    wall_heavy = Evaluator({"path_diff": 2.0, "wall_diff": 5.0, "mobility": 0.0, "post_jump_distance": 0.0})

    # Path-heavy prefers blocking wall (+19 vs +10); wall-heavy prefers advancing (+2 vs -1).
    assert path_heavy.evaluate(s.apply(block), 0) > path_heavy.evaluate(s.apply(advance), 0)
    assert wall_heavy.evaluate(s.apply(advance), 0) > wall_heavy.evaluate(s.apply(block), 0)
