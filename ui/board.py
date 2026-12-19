"""Board geometry and rendering for the Quoridor Pygame interface."""
from typing import Optional, Set, Tuple

import pygame

from game import BOARD_SIZE, GameState
from .theme import DEFAULT_THEME, Theme

Pixel = Tuple[float, float]
Origin = Tuple[int, int]
Square = Tuple[int, int]


def board_pixel_size(theme: Theme = DEFAULT_THEME) -> int:
    return BOARD_SIZE * theme.cell_size + (BOARD_SIZE - 1) * theme.wall_thickness


def square_center(
    row: int,
    col: int,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> Origin:
    if not (0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE):
        raise ValueError("square is outside the board")

    stride = theme.cell_size + theme.wall_thickness
    return (
        origin[0] + col * stride + theme.cell_size // 2,
        origin[1] + row * stride + theme.cell_size // 2,
    )


def pixel_to_square(
    position: Pixel,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> Optional[Square]:
    x = position[0] - origin[0]
    y = position[1] - origin[1]
    size = board_pixel_size(theme)
    if not (0 <= x < size and 0 <= y < size):
        return None

    stride = theme.cell_size + theme.wall_thickness
    col, col_offset = divmod(x, stride)
    row, row_offset = divmod(y, stride)
    if col_offset >= theme.cell_size or row_offset >= theme.cell_size:
        return None
    return int(row), int(col)


def pawn_destinations(state: GameState) -> Set[Square]:
    return {
        (move[1], move[2])
        for move in state.legal_moves()
        if move[0] == "M"
    }


def draw_squares(
    surface: pygame.Surface,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    stride = theme.cell_size + theme.wall_thickness
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            color = theme.board_square if (row + col) % 2 == 0 else theme.board_square_alt
            pygame.draw.rect(
                surface,
                color,
                (
                    origin[0] + col * stride,
                    origin[1] + row * stride,
                    theme.cell_size,
                    theme.cell_size,
                ),
            )


def draw_highlights(
    surface: pygame.Surface,
    destinations: Set[Square],
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    stride = theme.cell_size + theme.wall_thickness
    for row, col in destinations:
        pygame.draw.rect(
            surface,
            theme.highlight_move,
            (
                origin[0] + col * stride,
                origin[1] + row * stride,
                theme.cell_size,
                theme.cell_size,
            ),
        )


def draw_walls(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    stride = theme.cell_size + theme.wall_thickness
    wall_length = 2 * theme.cell_size + theme.wall_thickness
    for orientation, row, col in state.walls:
        if orientation == "H":
            rect = (
                origin[0] + col * stride,
                origin[1] + row * stride + theme.cell_size,
                wall_length,
                theme.wall_thickness,
            )
        else:
            rect = (
                origin[0] + col * stride + theme.cell_size,
                origin[1] + row * stride,
                theme.wall_thickness,
                wall_length,
            )
        pygame.draw.rect(surface, theme.wall, rect)


def draw_pawns(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    for player, (row, col) in enumerate(state.pawns):
        center = square_center(row, col, origin, theme)
        color = theme.pawn_player0 if player == 0 else theme.pawn_player1
        pygame.draw.circle(surface, color, center, theme.pawn_radius)


def draw_board(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    draw_squares(surface, origin, theme)
    draw_highlights(surface, pawn_destinations(state), origin, theme)
    draw_walls(surface, state, origin, theme)
    draw_pawns(surface, state, origin, theme)
