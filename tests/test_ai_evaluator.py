"""Unit tests for the linear heuristic Evaluator (Evaluation v1)."""
import pytest

from ai import DEFAULT_WEIGHTS, Evaluator
from ai.evaluator import LOSS_SCORE, WIN_SCORE
from game import GameState, move_pawn, place_wall


def test_default_weights_and_symmetry_on_initial_state():
    ev = Evaluator()
    assert ev.weights == DEFAULT_WEIGHTS
    s = GameState()
    assert ev.evaluate(s, 0) == pytest.approx(DEFAULT_WEIGHTS["tempo"])
    assert ev.evaluate(s, 1) == pytest.approx(-DEFAULT_WEIGHTS["tempo"])
    assert ev.features(s, 0) == {
        "path_diff": 0.0,
        "wall_diff": 0.0,
        "mobility": 0.0,
        "post_jump_distance": 0.0,
        "tempo": 1.0,
    }


def test_tempo_feature_and_antisymmetry():
    ev = Evaluator()
    s_p0 = GameState(pawns=((5, 4), (3, 4)), walls_left=(5, 5), turn=0)
    s_p1 = GameState(pawns=((5, 4), (3, 4)), walls_left=(5, 5), turn=1)
    assert ev.features(s_p0, 0)["tempo"] == 1.0
    assert ev.features(s_p0, 1)["tempo"] == -1.0
    assert ev.evaluate(s_p0, 0) - ev.evaluate(s_p1, 0) == pytest.approx(
        2.0 * DEFAULT_WEIGHTS["tempo"]
    )
    assert ev.evaluate(s_p0, 0) == pytest.approx(-ev.evaluate(s_p0, 1))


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


def test_path_diff_feature_measures_shortest_path_with_detour():
    # Equal walls and starting row distance, except ("H", 1, 4) forces player 1 to detour.
    walls = frozenset({("H", 1, 4)})
    s = GameState(pawns=((7, 1), (1, 4)), walls=walls, walls_left=(10, 10), turn=0)
    ev = Evaluator({"path_diff": 10.0, "wall_diff": 0.0, "mobility": 0.0, "post_jump_distance": 0.0, "tempo": 0.0})
    feats = ev.features(s, 0)
    # p0 at (7,1) -> row 0 is 7; p1 at (1,4) detours around ("H", 1, 4) -> 8 steps to row 8.
    assert feats["path_diff"] == 1.0
    assert ev.evaluate(s, 0) == pytest.approx(10.0)
    assert ev.evaluate(s, 1) == pytest.approx(-10.0)


def test_wall_diff_feature_isolated():
    # Symmetric pawn positions so path_diff, mobility, and post_jump_distance are all 0.
    s = GameState(pawns=((6, 4), (2, 4)), walls_left=(7, 3), turn=0)
    ev = Evaluator()
    feats = ev.features(s, 0)
    assert feats["path_diff"] == 0.0
    assert feats["mobility"] == 0.0
    assert feats["post_jump_distance"] == 0.0
    assert feats["wall_diff"] == 4.0
    assert ev.evaluate(s, 0) == pytest.approx(
        DEFAULT_WEIGHTS["wall_diff"] * 4.0 + DEFAULT_WEIGHTS["tempo"]
    )


def test_mobility_feature_exact_counts_and_positive_case():
    # Boxed p1 (1 legal move) vs open p0 (4 legal moves) at symmetric distances to goal.
    walls = frozenset({("V", 1, 3), ("V", 1, 4), ("H", 0, 4)})
    s = GameState(pawns=((7, 4), (1, 4)), walls=walls, walls_left=(10, 10), turn=0)
    ev = Evaluator({"path_diff": 0.0, "wall_diff": 0.0, "mobility": 0.5, "post_jump_distance": 0.0, "tempo": 0.0})
    feats = ev.features(s, 0)
    assert feats["mobility"] == 3.0
    assert ev.evaluate(s, 0) == pytest.approx(1.5)


def test_post_jump_distance_captures_diagonal_jump_and_asymmetry():
    ev = Evaluator()
    # Both straight jumps blocked; diagonal side-jumps govern best next-step distance.
    diag_state = GameState(
        pawns=((4, 4), (3, 4)),
        walls=frozenset({("H", 2, 4), ("H", 4, 4)}),
        turn=0,
    )
    diag_feats = ev.features(diag_state, 0)
    # p0 diagonal-jumps to (3,3) (dist 3); p1 diagonal-jumps to (4,3) (dist 4).
    assert diag_feats["post_jump_distance"] == 1.0

    # Edge asymmetry: p1 at (0,4) straight-jumps 2 steps closer to row 8, while p0 at (1,4)
    # can only diagonal-jump 1 step closer to row 0, so post_jump_distance != path_diff.
    edge_state = GameState(pawns=((1, 4), (0, 4)), turn=0)
    edge_feats = ev.features(edge_state, 0)
    assert edge_feats["path_diff"] == 7.0
    assert edge_feats["post_jump_distance"] == 6.0


def test_terminal_score_overrides_heuristic_features():
    ev = Evaluator()
    # Player 0 reaches goal row 0 despite having 0 walls left vs opponent's 10.
    p0_win = GameState(pawns=((0, 4), (1, 4)), walls_left=(0, 10), turn=1)
    assert ev.evaluate(p0_win, 0) == WIN_SCORE
    assert ev.evaluate(p0_win, 1) == LOSS_SCORE


def test_changing_single_weight_changes_ai_chosen_move():
    from ai.players.hard import HardPlayer

    walls = frozenset({("V", 6, 3), ("V", 6, 5)})
    s = GameState(pawns=((5, 0), (6, 4)), walls=walls, walls_left=(5, 5), turn=0)

    ai_default = HardPlayer(time_limit=None, max_depth=3, evaluator=Evaluator())
    ai_conserve = HardPlayer(time_limit=None, max_depth=3, evaluator=Evaluator({"wall_diff": 12.0}))

    assert ai_default.choose_move(s) == place_wall(6, 4, "H")
    assert ai_conserve.choose_move(s) == move_pawn(4, 0)


