"""Tests for asynchronous AI move execution."""
from threading import Event

import pytest

from game import GameState, move_pawn
from ui.ai_worker import AIWorker


class BlockingPlayer:
    name = "Blocking test player"

    def __init__(self, started, release):
        self.started = started
        self.release = release
        self.received_state = None

    def choose_move(self, state):
        self.received_state = state
        state.pawns = ((0, 0), (0, 0))
        self.started.set()
        self.release.wait()
        return move_pawn(7, 4)


def test_slow_player_runs_in_background_and_receives_a_state_copy():
    started = Event()
    release = Event()
    worker = AIWorker()
    state = GameState()
    player = BlockingPlayer(started, release)
    future = worker.submit(player, state)

    try:
        assert started.wait(timeout=1)
        assert not future.done()
        assert player.received_state is not state
        assert player.received_state.pawns == ((0, 0), (0, 0))
        assert state.pawns == ((8, 4), (0, 4))
        release.set()
        assert future.result(timeout=1) == move_pawn(7, 4)
    finally:
        release.set()
        worker.close()


def test_worker_propagates_player_errors_and_rejects_submission_after_close():
    class FailingPlayer:
        name = "Failing test player"

        def choose_move(self, state):
            raise ValueError("search failed")

    worker = AIWorker()
    future = worker.submit(FailingPlayer(), GameState())
    with pytest.raises(ValueError, match="search failed"):
        future.result(timeout=1)

    worker.close()
    with pytest.raises(RuntimeError, match="AI worker is closed"):
        worker.submit(FailingPlayer(), GameState())
