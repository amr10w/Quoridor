"""Hard AI player: iterative-deepening Negamax Alpha-Beta with optional Zobrist TT."""
from typing import Optional

from game import GameState, Move

from ..algorithms.alphabeta import AlphaBetaSearch
from ..algorithms.transposition import TranspositionTable, ZobristHasher
from ..evaluator import Evaluator
from ..registry import register


@register("hard")
@register("alphabeta")
class HardPlayer:
    """Negamax Alpha-Beta player with iterative deepening and strict time limit.

    Supports:
      - `use_pruning`: toggle alpha-beta cutoffs on/off for ablation experiments.
      - `use_tt`: toggle the bonus Zobrist transposition table on/off.
      - `max_depth`: optional depth cap for fixed-depth comparison experiments.
      - `time_limit`: wall-clock deadline in seconds (default 2.0; None disables).
      - `nodes_searched`: total nodes visited during the last `choose_move`.
      - `last_depth`: deepest fully completed iteration in the last `choose_move`.
    """

    name = "Hard"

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
        self._tt_max_size = tt_max_size
        self.clear_tt_per_move = clear_tt_per_move

        self.hasher = ZobristHasher()
        self.tt: Optional[TranspositionTable] = (
            TranspositionTable(max_size=tt_max_size) if use_tt else None
        )

        self.nodes_searched: int = 0
        self.last_depth: int = 0

    def choose_move(self, state: GameState) -> Move:
        """Run iterative-deepening Negamax Alpha-Beta within `time_limit`."""
        if state.is_terminal():
            raise ValueError("cannot choose a move in a terminal state")

        self.nodes_searched = 0
        self.last_depth = 0

        if self.use_tt:
            if self.tt is None:
                self.tt = TranspositionTable(max_size=self._tt_max_size)
            if self.clear_tt_per_move:
                self.tt.clear()
            else:
                self.tt.reset_stats()

        search = AlphaBetaSearch(
            self.evaluator,
            time_limit=self.time_limit,
            max_depth=self.max_depth,
            use_pruning=self.use_pruning,
            use_tt=self.use_tt,
            use_move_ordering=self.use_move_ordering,
            use_wall_pruning=self.use_wall_pruning,
            wall_radius=self.wall_radius,
            hasher=self.hasher,
            tt=self.tt,
        )
        result = search.search(state)
        self.nodes_searched = result.nodes_searched
        self.last_depth = result.depth
        return result.best_move
