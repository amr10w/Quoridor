"""Pure game rules. Must never import pygame or anything from ui/ or ai/."""
from .constants import BOARD_SIZE, WALLS_PER_PLAYER
from .moves import Move, Orientation, move_pawn, place_wall, is_pawn_move, is_wall_move
from .state import GameState, IllegalMoveError
from .history import GameHistory
from .pathfinding import shortest_path_len
from .serialization import (
    load_state,
    save_state,
    state_from_dict,
    state_from_json,
    state_to_dict,
    state_to_json,
)

__all__ = [
    "BOARD_SIZE",
    "WALLS_PER_PLAYER",
    "Move",
    "Orientation",
    "move_pawn",
    "place_wall",
    "is_pawn_move",
    "is_wall_move",
    "GameState",
    "GameHistory",
    "IllegalMoveError",
    "shortest_path_len",
    "save_state",
    "load_state",
    "state_to_dict",
    "state_from_dict",
    "state_to_json",
    "state_from_json",
]
