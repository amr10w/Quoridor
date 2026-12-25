"""Zobrist hashing and transposition table (Bonus feature).

Supports both full `hash_state(state)` hashing and O(1) incremental updates
along search branches. Uses Negamax-compatible bound flags so entries remain
valid for whichever player is to move.
"""
import random
from typing import Dict, NamedTuple, Optional, Tuple

from game import GameState, Move, is_pawn_move
from game.constants import BOARD_SIZE, WALLS_PER_PLAYER, WALL_GRID

# Transposition table bound flags
EXACT = 0
LOWERBOUND = 1
UPPERBOUND = 2


class TTEntry(NamedTuple):
    """Single transposition-table record storing search depth, bound flag, score, and best move."""

    depth: int
    flag: int
    score: float
    best_move: Optional[Move]


class ZobristHasher:
    """Deterministic 64-bit Zobrist hasher for Quoridor `GameState` objects."""

    def __init__(self, seed: int = 20260472):
        rng = random.Random(seed)
        next_key = lambda: rng.getrandbits(64)

        self.pawn_keys: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
            tuple(
                tuple(next_key() for _ in range(BOARD_SIZE))
                for _ in range(BOARD_SIZE)
            )
            for _ in range(2)
        )
        self.walls_left_keys: Tuple[Tuple[int, ...], ...] = tuple(
            tuple(next_key() for _ in range(WALLS_PER_PLAYER + 1))
            for _ in range(2)
        )
        self.wall_keys: Dict[Tuple[str, int, int], int] = {
            (ori, r, c): next_key()
            for ori in ("H", "V")
            for r in range(WALL_GRID)
            for c in range(WALL_GRID)
        }
        self.turn_key: int = next_key()

    def hash_state(self, state: GameState) -> int:
        """Compute the full Zobrist hash of `state`."""
        h = 0
        (p0r, p0c), (p1r, p1c) = state.pawns
        h ^= self.pawn_keys[0][p0r][p0c]
        h ^= self.pawn_keys[1][p1r][p1c]
        h ^= self.walls_left_keys[0][state.walls_left[0]]
        h ^= self.walls_left_keys[1][state.walls_left[1]]
        wall_keys = self.wall_keys
        for wall in state.walls:
            h ^= wall_keys[wall]
        if state.turn == 1:
            h ^= self.turn_key
        return h

    def update(self, current_hash: int, state: GameState, move: Move) -> int:
        """Return the Zobrist hash after applying `move` to `state` in O(1)."""
        h = current_hash ^ self.turn_key
        player = state.turn
        if is_pawn_move(move):
            old_r, old_c = state.pawns[player]
            h ^= self.pawn_keys[player][old_r][old_c]
            h ^= self.pawn_keys[player][move[1]][move[2]]
        else:
            old_left = state.walls_left[player]
            h ^= self.walls_left_keys[player][old_left]
            h ^= self.walls_left_keys[player][old_left - 1]
            h ^= self.wall_keys[(move[3], move[1], move[2])]
        return h


class TranspositionTable:
    """Bounded depth-preferred transposition table with search statistics."""

    def __init__(self, max_size: int = 200_000):
        if max_size <= 0:
            raise ValueError("max_size must be positive")
        self.max_size = max_size
        self._table: Dict[int, TTEntry] = {}
        self.lookups: int = 0
        self.hits: int = 0
        self.misses: int = 0
        self.cutoffs: int = 0
        self.stores: int = 0

    def __len__(self) -> int:
        return len(self._table)

    def clear(self) -> None:
        """Remove all cached entries and reset lookup counters."""
        self._table.clear()
        self.reset_stats()

    def reset_stats(self) -> None:
        """Reset per-search hit/miss/cutoff counters while keeping stored entries."""
        self.lookups = 0
        self.hits = 0
        self.misses = 0
        self.cutoffs = 0
        self.stores = 0

    def probe(
        self,
        key: int,
        depth: int,
        alpha: float,
        beta: float,
    ) -> Tuple[Optional[float], Optional[Move]]:
        """Query the table for `key`.

        Returns `(score, best_move)`. `score` is non-None only when the stored
        entry is deep enough to produce an exact score or alpha/beta cutoff.
        """
        self.lookups += 1
        entry = self._table.get(key)
        if entry is None:
            self.misses += 1
            return None, None

        self.hits += 1
        if entry.depth >= depth:
            if entry.flag == EXACT:
                self.cutoffs += 1
                return entry.score, entry.best_move
            if entry.flag == LOWERBOUND and entry.score >= beta:
                self.cutoffs += 1
                return entry.score, entry.best_move
            if entry.flag == UPPERBOUND and entry.score <= alpha:
                self.cutoffs += 1
                return entry.score, entry.best_move

        return None, entry.best_move

    def store(
        self,
        key: int,
        depth: int,
        flag: int,
        score: float,
        best_move: Optional[Move],
    ) -> None:
        """Store an entry using a simple depth-preferred replacement policy."""
        existing = self._table.get(key)
        if existing is None:
            if len(self._table) >= self.max_size:
                # Evict an arbitrary old entry (FIFO order in Python 3.7+ dicts).
                oldest_key = next(iter(self._table))
                del self._table[oldest_key]
            self._table[key] = TTEntry(depth, flag, score, best_move)
            self.stores += 1
        elif depth >= existing.depth:
            self._table[key] = TTEntry(depth, flag, score, best_move)
            self.stores += 1
