"""JSON serialization and file save/load for `GameState` (issue #14).

Schema (version 1):
    {
        "version": 1,
        "board_size": 9,
        "pawns": [[r0, c0], [r1, c1]],
        "walls_left": [w0, w1],
        "walls": [["H"|"V", r, c], ...],   # sorted for deterministic output
        "turn": 0 | 1
    }
"""
import json
import os
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple, Union

from .constants import BOARD_SIZE, WALLS_PER_PLAYER, WALL_GRID
from .state import GameState

SCHEMA_VERSION = 1


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def state_to_dict(state: GameState) -> Dict[str, Any]:
    """Convert a `GameState` into a JSON-serializable dictionary."""
    return {
        "version": SCHEMA_VERSION,
        "board_size": BOARD_SIZE,
        "pawns": [list(state.pawns[0]), list(state.pawns[1])],
        "walls_left": [state.walls_left[0], state.walls_left[1]],
        "walls": [[ori, r, c] for ori, r, c in sorted(state.walls)],
        "turn": state.turn,
    }


def state_from_dict(data: Mapping[str, Any]) -> GameState:
    """Validate and reconstruct a `GameState` from a dictionary."""
    if not isinstance(data, Mapping):
        raise ValueError("saved state must be a JSON object")

    version = data.get("version", SCHEMA_VERSION)
    if not _is_int(version) or version != SCHEMA_VERSION:
        raise ValueError(f"unsupported save schema version: {version!r}")

    board_size = data.get("board_size", BOARD_SIZE)
    if not _is_int(board_size) or board_size != BOARD_SIZE:
        raise ValueError(f"unsupported board_size: {board_size!r} (expected {BOARD_SIZE})")

    for required in ("pawns", "walls_left", "walls", "turn"):
        if required not in data:
            raise ValueError(f"missing required field: '{required}'")

    raw_pawns = data["pawns"]
    if not isinstance(raw_pawns, (list, tuple)) or len(raw_pawns) != 2:
        raise ValueError("pawns must contain exactly 2 [row, col] coordinates")
    pawns_list = []
    for idx, coord in enumerate(raw_pawns):
        if (
            not isinstance(coord, (list, tuple))
            or len(coord) != 2
            or not _is_int(coord[0])
            or not _is_int(coord[1])
            or not (0 <= coord[0] < BOARD_SIZE and 0 <= coord[1] < BOARD_SIZE)
        ):
            raise ValueError(f"invalid pawn[{idx}] coordinate: {coord!r}")
        pawns_list.append((coord[0], coord[1]))
    if pawns_list[0] == pawns_list[1]:
        raise ValueError("pawns cannot occupy the same square")
    pawns: Tuple[Tuple[int, int], Tuple[int, int]] = (pawns_list[0], pawns_list[1])

    raw_walls_left = data["walls_left"]
    if (
        not isinstance(raw_walls_left, (list, tuple))
        or len(raw_walls_left) != 2
        or not _is_int(raw_walls_left[0])
        or not _is_int(raw_walls_left[1])
        or not (0 <= raw_walls_left[0] <= WALLS_PER_PLAYER and 0 <= raw_walls_left[1] <= WALLS_PER_PLAYER)
    ):
        raise ValueError(f"invalid walls_left: {raw_walls_left!r}")
    walls_left = (raw_walls_left[0], raw_walls_left[1])

    raw_turn = data["turn"]
    if not _is_int(raw_turn) or raw_turn not in (0, 1):
        raise ValueError(f"invalid turn: {raw_turn!r} (expected 0 or 1)")

    raw_walls = data["walls"]
    if not isinstance(raw_walls, (list, tuple)):
        raise ValueError("walls must be a list of [orientation, row, col] entries")

    parsed_walls = set()
    for entry in raw_walls:
        if (
            not isinstance(entry, (list, tuple))
            or len(entry) != 3
            or entry[0] not in ("H", "V")
            or not _is_int(entry[1])
            or not _is_int(entry[2])
            or not (0 <= entry[1] < WALL_GRID and 0 <= entry[2] < WALL_GRID)
        ):
            raise ValueError(f"invalid wall entry: {entry!r}")
        ori, r, c = entry[0], entry[1], entry[2]
        key = (ori, r, c)
        if key in parsed_walls:
            raise ValueError(f"duplicate wall: {key!r}")
        other = "V" if ori == "H" else "H"
        if (other, r, c) in parsed_walls:
            raise ValueError(f"crossing walls at ({r}, {c})")
        if ori == "H" and (("H", r, c - 1) in parsed_walls or ("H", r, c + 1) in parsed_walls):
            raise ValueError(f"overlapping horizontal wall: {key!r}")
        if ori == "V" and (("V", r - 1, c) in parsed_walls or ("V", r + 1, c) in parsed_walls):
            raise ValueError(f"overlapping vertical wall: {key!r}")
        parsed_walls.add(key)

    return GameState(
        pawns=pawns,
        walls_left=walls_left,
        walls=frozenset(parsed_walls),
        turn=raw_turn,
    )


def state_to_json(state: GameState, *, indent: Optional[int] = 2) -> str:
    """Serialize `state` to a JSON string."""
    return json.dumps(state_to_dict(state), indent=indent)


def state_from_json(raw: str) -> GameState:
    """Deserialize a `GameState` from a JSON string."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc
    return state_from_dict(data)


def save_state(state: GameState, path: Union[str, os.PathLike]) -> Path:
    """Write `state` to `path` as UTF-8 JSON, creating parent directories if needed."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(state_to_json(state) + "\n", encoding="utf-8")
    return target


def load_state(path: Union[str, os.PathLike]) -> GameState:
    """Read and deserialize a `GameState` from a UTF-8 JSON file at `path`."""
    raw = Path(path).read_text(encoding="utf-8")
    return state_from_json(raw)
