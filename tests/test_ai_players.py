"""Unit tests for search helpers, Greedy, Minimax, Alpha-Beta, and Zobrist TT."""
import random
import time

import pytest

from ai import Evaluator, available_players, create_player
from ai.algorithms.alphabeta import AlphaBetaSearch
from ai.algorithms.minimax import minimax_value
from ai.algorithms.search_helpers import (
    candidate_wall_moves,
    distance_to_goal_map,
    ordered_moves,
    path_edges,
    shortest_path_squares,
    wall_cuts_edges,
    wall_is_legal_fast,
)
from ai.algorithms.transposition import (
    EXACT,
    LOWERBOUND,
    UPPERBOUND,
    TranspositionTable,
    ZobristHasher,
)
from ai.evaluator import WIN_SCORE
from ai.players.easy import EasyPlayer
from ai.players.hard import HardPlayer
from ai.players.medium import MediumPlayer
from game import GameState, move_pawn, place_wall, shortest_path_len
from game.constants import BOARD_SIZE, GOAL_ROWS, WALL_GRID


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
def test_all_ai_players_are_registered():
    names = set(available_players())
    for key in ("random", "easy", "greedy", "medium", "minimax", "hard", "alphabeta"):
        assert key in names


def test_create_player_returns_working_instances():
    easy = create_player("easy")
    assert isinstance(easy, EasyPlayer) and easy.strategy == "greedy" and easy.name == "Easy"
    easy_random = create_player("easy", strategy="random", seed=1)
    assert isinstance(easy_random, EasyPlayer) and easy_random.strategy == "random"
    greedy = create_player("greedy", seed=1)
    assert isinstance(greedy, EasyPlayer) and greedy.strategy == "greedy"
    rnd = create_player("random", seed=1)
    assert isinstance(rnd, EasyPlayer) and rnd.strategy == "random"
    med = create_player("medium", depth=2)
    assert isinstance(med, MediumPlayer) and med.name == "Medium"
    assert isinstance(create_player("minimax", depth=3), MediumPlayer)
    hard = create_player("hard", time_limit=1.0)
    assert isinstance(hard, HardPlayer) and hard.name == "Hard"
    assert isinstance(create_player("alphabeta", use_pruning=False), HardPlayer)


def test_easy_player_rejects_invalid_strategy():
    with pytest.raises(ValueError, match="strategy"):
        EasyPlayer(strategy="invalid")
    with pytest.raises(ValueError, match="strategy"):
        create_player("easy", strategy="invalid")


def test_easy_random_rejects_terminal_state():
    term = GameState(pawns=((0, 4), (5, 4)), turn=1)
    with pytest.raises(ValueError, match="terminal"):
        create_player("random", seed=1).choose_move(term)


# ---------------------------------------------------------------------------
# Search helpers: BFS map, fast wall legality, pruning, move ordering
# ---------------------------------------------------------------------------
def test_distance_to_goal_map_matches_shortest_path_len():
    walls = frozenset({("H", 3, 3), ("H", 3, 5), ("V", 2, 2), ("V", 4, 6)})
    for player in (0, 1):
        dmap = distance_to_goal_map(walls, GOAL_ROWS[player])
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                s = GameState(pawns=((r, c), (r, c)), walls=walls, turn=player)
                expected = shortest_path_len(s, player)
                if expected is not None:
                    assert dmap[r * BOARD_SIZE + c] == expected


def test_wall_is_legal_fast_matches_engine_exhaustively():
    positions = [
        GameState(),
        GameState(
            pawns=((4, 4), (3, 4)),
            walls=frozenset({("H", 2, 3), ("V", 2, 2), ("H", 5, 4)}),
            turn=0,
        ),
        # Near-enclosure pocket for player 1 at (0, 4).
        GameState(
            pawns=((7, 4), (0, 4)),
            walls=frozenset({("H", 0, 3), ("V", 0, 2)}),
            turn=1,
        ),
    ]
    for state in positions:
        p0_edges = path_edges(shortest_path_squares(state.walls, state.pawns[0], GOAL_ROWS[0]))
        p1_edges = path_edges(shortest_path_squares(state.walls, state.pawns[1], GOAL_ROWS[1]))
        for ori in ("H", "V"):
            for r in range(WALL_GRID):
                for c in range(WALL_GRID):
                    expected = state.is_legal(place_wall(r, c, ori))
                    actual = wall_is_legal_fast(state, ori, r, c, p0_edges, p1_edges)
                    assert actual == expected, f"mismatch for {(ori, r, c)} in {state}"


def test_candidate_wall_moves_are_legal_and_pruned():
    s = GameState()
    pruned = candidate_wall_moves(s, radius=1)
    assert 0 < len(pruned) < 128
    assert all(s.is_legal(m) for m in pruned)


def test_ordered_moves_puts_shortest_path_pawn_moves_first_and_promotes_tt_move():
    s = GameState()
    moves = ordered_moves(s)
    # Initial pawn moves: (7,4) is distance 7; (8,3) and (8,5) are distance 8.
    assert moves[0] == move_pawn(7, 4)
    assert set(moves[:3]) == {move_pawn(7, 4), move_pawn(8, 3), move_pawn(8, 5)}

    # Opponent-path-cutting walls come before non-cutting walls.
    opp_edges = path_edges(shortest_path_squares(s.walls, s.pawns[1], GOAL_ROWS[1]))
    wall_moves = [m for m in moves if m[0] == "W"]
    assert wall_moves
    first_wall = wall_moves[0]
    assert wall_cuts_edges(first_wall[3], first_wall[1], first_wall[2], opp_edges)

    # TT move is promoted to index 0.
    chosen_tt = wall_moves[-1]
    reordered = ordered_moves(s, tt_move=chosen_tt)
    assert reordered[0] == chosen_tt


# ---------------------------------------------------------------------------
# Greedy (Easy)
# ---------------------------------------------------------------------------
def test_greedy_advances_along_shortest_path_and_takes_jump():
    g = EasyPlayer(strategy="greedy", seed=42)
    s = GameState()
    assert g.choose_move(s) == move_pawn(7, 4)

    # Straight jump gets player 0 two steps closer.
    jump_state = GameState(pawns=((4, 4), (3, 4)), turn=0)
    assert g.choose_move(jump_state) == move_pawn(2, 4)

    # Immediate win.
    win_state = GameState(pawns=((1, 4), (5, 0)), turn=0)
    assert g.choose_move(win_state) == move_pawn(0, 4)


def test_greedy_is_reproducible_and_rejects_terminal():
    s = GameState()
    assert (
        EasyPlayer(strategy="greedy", seed=7).choose_move(s)
        == EasyPlayer(strategy="greedy", seed=7).choose_move(s)
    )

    term = GameState(pawns=((0, 4), (5, 4)), turn=1)
    with pytest.raises(ValueError, match="terminal"):
        EasyPlayer(strategy="greedy").choose_move(term)


# ---------------------------------------------------------------------------
# Minimax (Medium)
# ---------------------------------------------------------------------------
def test_minimax_validation_and_nodes_increase_with_depth():
    with pytest.raises(ValueError, match="depth"):
        MediumPlayer(depth=0)

    s = GameState(pawns=((4, 4), (2, 4)), walls_left=(0, 0), turn=0)
    m1 = MediumPlayer(depth=1, seed=0)
    m2 = MediumPlayer(depth=2, seed=0)
    move1 = m1.choose_move(s)
    move2 = m2.choose_move(s)
    assert s.is_legal(move1) and s.is_legal(move2)
    assert m2.nodes_searched > m1.nodes_searched


def test_minimax_finds_immediate_win():
    s = GameState(pawns=((1, 4), (5, 4)), walls_left=(0, 0), turn=0)
    m = MediumPlayer(depth=3, seed=0)
    assert m.choose_move(s) == move_pawn(0, 4)


# ---------------------------------------------------------------------------
# Alpha-Beta (Hard)
# ---------------------------------------------------------------------------
def test_alphabeta_validation():
    with pytest.raises(ValueError, match="time_limit"):
        HardPlayer(time_limit=0)
    with pytest.raises(ValueError, match="max_depth"):
        HardPlayer(max_depth=0)


def test_alphabeta_matches_minimax_and_prunes_nodes():
    s = GameState(pawns=((4, 4), (3, 4)), walls_left=(1, 1), turn=0)
    ev = Evaluator()
    root_moves = ordered_moves(s)

    plain_search = AlphaBetaSearch(ev, time_limit=None, max_depth=3, use_pruning=False)
    pruned_search = AlphaBetaSearch(ev, time_limit=None, max_depth=3, use_pruning=True)

    move_plain, score_plain = plain_search.search_root(s, list(root_moves), 3, 0)
    nodes_plain = plain_search.nodes_searched
    move_pruned, score_pruned = pruned_search.search_root(s, list(root_moves), 3, 0)
    nodes_pruned = pruned_search.nodes_searched

    assert s.is_legal(move_plain) and s.is_legal(move_pruned)
    assert nodes_pruned < nodes_plain
    assert score_pruned == pytest.approx(score_plain)

    # Also matches MediumPlayer / minimax_value at depth 2 with no walls (pure pawn tree).
    pawn_pos = GameState(pawns=((5, 4), (3, 4)), walls_left=(0, 0), turn=0)
    mm = MediumPlayer(depth=2, evaluator=ev)
    mm_move = mm.choose_move(pawn_pos)
    ab = HardPlayer(time_limit=None, max_depth=2, evaluator=ev, use_pruning=True)
    ab_move = ab.choose_move(pawn_pos)
    assert pawn_pos.is_legal(mm_move) and pawn_pos.is_legal(ab_move)
    ab_search = AlphaBetaSearch(ev, time_limit=None, max_depth=2, use_pruning=True)
    _, ab_score = ab_search.search_root(pawn_pos, ordered_moves(pawn_pos), 2, 0)
    assert ab_score == pytest.approx(
        max(
            minimax_value(pawn_pos.apply(mv), 1, False, 0, ev)
            for mv in ordered_moves(pawn_pos)
        )
    )


def test_alphabeta_respects_deadline_and_keeps_completed_depth():
    s = GameState()
    ai = HardPlayer(time_limit=0.25)
    t0 = time.perf_counter()
    move = ai.choose_move(s)
    elapsed = time.perf_counter() - t0

    assert s.is_legal(move)
    assert ai.last_depth >= 1
    assert ai.nodes_searched > 0
    assert elapsed < 0.6  # generous margin for CI/Windows scheduling


def test_alphabeta_tiny_deadline_still_returns_legal_move():
    s = GameState()
    ai = HardPlayer(time_limit=0.005)
    move = ai.choose_move(s)
    assert s.is_legal(move)


def test_alphabeta_wins_immediately_and_blocks_opponent_win():
    # Immediate win in 1.
    win_now = GameState(pawns=((1, 4), (6, 4)), walls_left=(2, 2), turn=0)
    ai = HardPlayer(time_limit=0.5)
    assert ai.choose_move(win_now) == move_pawn(0, 4)

    # Opponent (p1 at (7,4)) is 1 step from winning row 8; p0 has walls to block.
    must_block = GameState(pawns=((5, 4), (7, 4)), walls_left=(2, 0), turn=0)
    ai_def = HardPlayer(time_limit=None, max_depth=2, use_pruning=True)
    chosen = ai_def.choose_move(must_block)
    assert must_block.is_legal(chosen)
    # After chosen, p1 should NOT be able to reach row 8 immediately.
    after = must_block.apply(chosen)
    assert not any(after.apply(m).winner() == 1 for m in after.legal_moves() if m[0] == "M")


def test_alphabeta_legal_on_many_random_positions():
    rng = random.Random(123)
    ai = HardPlayer(time_limit=0.05)
    checked = 0
    for _ in range(10):
        s = GameState()
        for _ in range(25):
            if s.is_terminal():
                break
            m = ai.choose_move(s)
            assert s.is_legal(m)
            checked += 1
            # Advance with a random legal move to sample diverse positions.
            s = s.apply(rng.choice(s.legal_moves()))
    assert checked >= 50


# ---------------------------------------------------------------------------
# Bonus: Zobrist hashing and Transposition Table
# ---------------------------------------------------------------------------
def test_zobrist_incremental_matches_full_hash():
    hasher = ZobristHasher()
    rng = random.Random(99)
    s = GameState()
    h = hasher.hash_state(s)
    assert h == hasher.hash_state(s)

    for _ in range(40):
        if s.is_terminal():
            break
        moves = s.legal_moves()
        for sample_move in rng.sample(moves, min(15, len(moves))):
            updated = hasher.update(h, s, sample_move)
            full = hasher.hash_state(s.apply(sample_move))
            assert updated == full
        chosen = rng.choice(moves)
        h = hasher.update(h, s, chosen)
        s = s.apply(chosen)
        assert h == hasher.hash_state(s)


def test_zobrist_transposition_invariance():
    hasher = ZobristHasher()
    # Two different move orders leading to the exact same board state.
    s1 = (
        GameState()
        .apply(move_pawn(7, 4))
        .apply(move_pawn(1, 4))
        .apply(place_wall(3, 3, "H"))
        .apply(move_pawn(2, 4))
    )
    s2 = (
        GameState()
        .apply(place_wall(3, 3, "H"))
        .apply(move_pawn(1, 4))
        .apply(move_pawn(7, 4))
        .apply(move_pawn(2, 4))
    )
    assert s1 == s2
    assert hasher.hash_state(s1) == hasher.hash_state(s2)


def test_transposition_table_flags_and_eviction():
    tt = TranspositionTable(max_size=2)
    tt.store(1, 3, EXACT, 12.5, move_pawn(7, 4))
    score, mv = tt.probe(1, 2, -100.0, 100.0)
    assert score == 12.5 and mv == move_pawn(7, 4)

    # Lowerbound causes cutoff only when stored score >= beta.
    tt.store(2, 3, LOWERBOUND, 20.0, move_pawn(6, 4))
    assert tt.probe(2, 3, 0.0, 15.0)[0] == 20.0
    assert tt.probe(2, 3, 0.0, 25.0)[0] is None

    # Adding a third key evicts to stay within max_size=2.
    tt.store(3, 2, UPPERBOUND, -5.0, move_pawn(5, 4))
    assert len(tt) == 2
    assert tt.probe(3, 2, -1.0, 10.0)[0] == -5.0


def test_alphabeta_with_tt_matches_plain_and_reduces_or_matches_nodes():
    # Open pawn race position has lots of transpositions across move orders.
    s = GameState(pawns=((5, 4), (3, 4)), walls_left=(1, 1), turn=0)
    ev = Evaluator()

    plain = HardPlayer(time_limit=None, max_depth=3, evaluator=ev, use_pruning=True, use_tt=False)
    with_tt = HardPlayer(
        time_limit=None,
        max_depth=3,
        evaluator=ev,
        use_pruning=True,
        use_tt=True,
        clear_tt_per_move=True,
    )

    move_plain = plain.choose_move(s)
    move_tt = with_tt.choose_move(s)
    assert s.is_legal(move_plain) and s.is_legal(move_tt)
    assert with_tt.tt is not None
    assert with_tt.tt.lookups > 0
    assert with_tt.tt.stores > 0
    assert with_tt.tt.hits > 0
    assert with_tt.nodes_searched <= plain.nodes_searched

    # Verify the scores agree.
    root_moves = ordered_moves(s)
    plain_search = AlphaBetaSearch(ev, time_limit=None, max_depth=3, use_pruning=True, use_tt=False)
    _, score_plain = plain_search.search_root(s, list(root_moves), 3, 0)
    with_tt.tt.clear()
    tt_search = AlphaBetaSearch(
        ev,
        time_limit=None,
        max_depth=3,
        use_pruning=True,
        use_tt=True,
        hasher=with_tt.hasher,
        tt=with_tt.tt,
    )
    _, score_tt = tt_search.search_root(s, list(root_moves), 3, with_tt.hasher.hash_state(s))
    assert score_tt == pytest.approx(score_plain)
    assert abs(score_tt) < WIN_SCORE + 100
