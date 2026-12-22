"""Run Player move selection outside the Pygame event thread."""
from concurrent.futures import Future, ThreadPoolExecutor

from ai.base import Player
from game import GameState, Move


class AIWorker:
    """Submit searches on a worker and isolate them from the live game state.

    The GUI should poll the returned Future and only call ``result()`` once it is
    done, keeping the Pygame event loop non-blocking.
    """

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="quoridor-ai",
        )
        self._closed = False

    def submit(self, player: Player, state: GameState) -> Future[Move]:
        """Schedule `player.choose_move` on a copy of `state` in the background thread."""
        if self._closed:
            raise RuntimeError("AI worker is closed")
        return self._executor.submit(player.choose_move, state.copy())

    def close(self) -> None:
        """Shut down the worker executor and cancel any queued moves."""
        if self._closed:
            return
        self._closed = True
        self._executor.shutdown(wait=False, cancel_futures=True)
