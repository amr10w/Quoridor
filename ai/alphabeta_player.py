"""Hard AI: Alpha-Beta with iterative deepening, 2 s deadline, and optional Zobrist TT."""
import math
import time
from typing import Optional

from game import GameState, Move

from .evaluator import Evaluator, WIN_SCORE
from .registry import register
from .search_helpers import ordered_moves
from .transposition import EXACT, LOWERBOUND, UPPERBOUND, TranspositionTable, ZobristHasher


class _SearchTimeout(Exception):
    """Raised internally when the iterative-deepening deadline is reached."""


@register("hard")
@register("alphabeta")
class AlphaBetaPlayer:
    """Negamax Alpha-Beta player with iterative deepening and strict time limit.

    Supports:
      - `use_pruning`: toggle alpha-beta cutoffs on/off for ablation experiments.
      - `use_tt`: toggle the bonus Zobrist transposition table on/off.
      - `max_depth`: optional depth cap for fixed-depth comparison experiments.
      - `time_limit`: wall-clock deadline in seconds (default 2.0; None disables).
      - `nodes_searched`: total nodes visited during the last `choose_move`.
      - `last_depth`: deepest fully completed iteration in the last `choose_move`.
    """

    name = "Hard (Alpha-Beta)"

    def __init__(
        self,
        time_limit: Optional[float] = 2.0,
        max_depth: Optional[int] = None,
        evaluator: Optional[Evaluator] = None,
        use_pruning: bool = True,
        use_tt: bool = False,
        use_move_ordering: bool = True,
        use_wall_pruning: bool = True,
        wall_radius: int = 1,
        tt_max_size: int = 200_000,
        clear_tt_per_move: bool = False,
    ):
        if time_limit is not None and time_limit <= 0:
            raise ValueError("time_limit must be positive or None")
        if max_depth is not None and max_depth < 1:
            raise ValueError("max_depth must be at least 1 or None")

        self.time_limit = time_limit
        self.max_depth = max_depth
        self.evaluator = evaluator if evaluator is not None else Evaluator()
        self.use_pruning = use_pruning
        self.use_tt = use_tt
        self.use_move_ordering = use_move_ordering
        self.use_wall_pruning = use_wall_pruning
        self.wall_radius = wall_radius
        self.clear_tt_per_move = clear_tt_per_move

        self.hasher = ZobristHasher()
        self.tt: Optional[TranspositionTable] = (
            TranspositionTable(max_size=tt_max_size) if use_tt else None
        )

        self.nodes_searched: int = 0
        self.last_depth: int = 0
        self._deadline: Optional[float] = None

    def _check_time(self) -> None:
        if self._deadline is not None and time.perf_counter() >= self._deadline:
            raise _SearchTimeout

    def choose_move(self, state: GameState) -> Move:
        """Run iterative-deepening Negamax Alpha-Beta within `time_limit` and return the best move."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")

        start_time = time.perf_counter()
        if self.time_limit is None:
            self._deadline = None
        else:
            # Small safety margin so Python call overhead never exceeds time_limit.
            safety = min(0.02, self.time_limit * 0.1)
            self._deadline = start_time + max(0.0, self.time_limit - safety)

        self.nodes_searched = 0
        self.last_depth = 0

        if self.use_tt:
            if self.tt is None:
                self.tt = TranspositionTable()
            if self.clear_tt_per_move:
                self.tt.clear()
            else:
                self.tt.reset_stats()

        root_moves = ordered_moves(
            state,
            use_wall_pruning=self.use_wall_pruning,
            use_move_ordering=self.use_move_ordering,
            wall_radius=self.wall_radius,
        )
        if not root_moves:
            raise ValueError("no legal moves available")

        # Always have a legal fallback even if time_limit is nearly zero.
        best_move: Move = root_moves[0]
        if len(root_moves) == 1:
            self.last_depth = 1
            return best_move

        # Immediate winning pawn move: return right away.
        for move in root_moves:
            if state.apply(move, validate=False).winner() == state.turn:
                self.last_depth = 1
                return move

        root_hash = self.hasher.hash_state(state) if self.use_tt else 0
        depth = 1
        max_depth = self.max_depth

        while max_depth is None or depth <= max_depth:
            try:
                self._check_time()
                # Promote the previous completed iteration's best move to the front.
                if best_move in root_moves and root_moves[0] != best_move:
                    root_moves.remove(best_move)
                    root_moves.insert(0, best_move)

                iter_move, iter_score = self._search_root(state, root_moves, depth, root_hash)
                best_move = iter_move
                self.last_depth = depth

                # Stop early once a forced win is found at the completed depth.
                if iter_score >= WIN_SCORE - 100:
                    break
            except _SearchTimeout:
                break

            depth += 1

        return best_move

    def _search_root(
        self,
        state: GameState,
        moves: list[Move],
        depth: int,
        root_hash: int,
    ) -> tuple[Move, float]:
        alpha = -math.inf
        beta = math.inf
        best_move = moves[0]
        best_score = -math.inf

        for move in moves:
            self._check_time()
            child = state.apply(move, validate=False)
            child_hash = (
                self.hasher.update(root_hash, state, move) if self.use_tt else 0
            )
            score = -self._negamax(child, depth - 1, -beta, -alpha, child_hash)
            if score > best_score:
                best_score = score
                best_move = move
            if self.use_pruning and score > alpha:
                alpha = score

        if self.use_tt and self.tt is not None:
            self.tt.store(root_hash, depth, EXACT, best_score, best_move)

        return best_move, best_score

    def _negamax(
        self,
        state: GameState,
        depth: int,
        alpha: float,
        beta: float,
        zobrist_hash: int,
    ) -> float:
        self.nodes_searched += 1
        if (self.nodes_searched & 31) == 0:
            self._check_time()

        winner = state.winner()
        if winner is not None:
            # Score from side-to-move's perspective; prefer faster wins/slower losses.
            return (WIN_SCORE + depth) if winner == state.turn else -(WIN_SCORE + depth)

        if depth == 0:
            return self.evaluator.evaluate(state, state.turn)

        orig_alpha = alpha
        tt_move: Optional[Move] = None
        if self.use_tt and self.tt is not None and self.use_pruning:
            cached_score, tt_move = self.tt.probe(zobrist_hash, depth, alpha, beta)
            if cached_score is not None:
                return cached_score

        moves = ordered_moves(
            state,
            use_wall_pruning=self.use_wall_pruning,
            use_move_ordering=self.use_move_ordering,
            wall_radius=self.wall_radius,
            tt_move=tt_move,
        )
        if not moves:
            return self.evaluator.evaluate(state, state.turn)

        best_score = -math.inf
        best_move: Optional[Move] = moves[0]

        for move in moves:
            child = state.apply(move, validate=False)
            child_hash = (
                self.hasher.update(zobrist_hash, state, move) if self.use_tt else 0
            )
            score = -self._negamax(child, depth - 1, -beta, -alpha, child_hash)
            if score > best_score:
                best_score = score
                best_move = move
            if self.use_pruning:
                if score > alpha:
                    alpha = score
                if alpha >= beta:
                    break

        if self.use_tt and self.tt is not None and self.use_pruning:
            if best_score <= orig_alpha:
                flag = UPPERBOUND
            elif best_score >= beta:
                flag = LOWERBOUND
            else:
                flag = EXACT
            self.tt.store(zobrist_hash, depth, flag, best_score, best_move)

        return best_score
