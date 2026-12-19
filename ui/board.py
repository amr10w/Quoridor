"""Board geometry and rendering for the Quoridor Pygame interface."""
from math import floor
from typing import Literal, Optional, Set, Tuple

import pygame

from game import BOARD_SIZE, GameState
from game.constants import WALL_GRID
from game.moves import Orientation, WallMove
from .theme import DEFAULT_THEME, Theme

Pixel = Tuple[float, float]
Origin = Tuple[int, int]
Square = Tuple[int, int]
ClickTarget = Tuple[Literal["pawn", "wall"], int, int]
WallPreview = Tuple[WallMove, bool, Optional[str]]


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


def nearest_wall_anchor(
    position: Pixel,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> Optional[Square]:
    """Return the nearest anchor; midpoint ties snap toward increasing row/column."""
    x = position[0] - origin[0]
    y = position[1] - origin[1]
    size = board_pixel_size(theme)
    if not (0 <= x < size and 0 <= y < size):
        return None

    stride = theme.cell_size + theme.wall_thickness
    first_anchor = theme.cell_size + theme.wall_thickness // 2
    col = floor((x - first_anchor + stride / 2) / stride)
    row = floor((y - first_anchor + stride / 2) / stride)
    return (
        max(0, min(WALL_GRID - 1, row)),
        max(0, min(WALL_GRID - 1, col)),
    )


def classify_click(
    position: Pixel,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> Optional[ClickTarget]:
    """Square bodies target pawns; grooves target walls; board-exterior clicks are ignored."""
    square = pixel_to_square(position, origin, theme)
    if square is not None:
        return "pawn", square[0], square[1]

    anchor = nearest_wall_anchor(position, origin, theme)
    if anchor is not None:
        return "wall", anchor[0], anchor[1]
    return None


def toggle_orientation(orientation: Orientation) -> Orientation:
    if orientation == "H":
        return "V"
    if orientation == "V":
        return "H"
    raise ValueError(f"invalid wall orientation: {orientation}")


def wall_pixel_rect(
    row: int,
    col: int,
    orientation: Orientation,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> Tuple[int, int, int, int]:
    if not (0 <= row < WALL_GRID and 0 <= col < WALL_GRID):
        raise ValueError("wall anchor is outside the board")

    stride = theme.cell_size + theme.wall_thickness
    wall_length = 2 * theme.cell_size + theme.wall_thickness
    if orientation == "H":
        return (
            origin[0] + col * stride,
            origin[1] + row * stride + theme.cell_size,
            wall_length,
            theme.wall_thickness,
        )
    if orientation == "V":
        return (
            origin[0] + col * stride + theme.cell_size,
            origin[1] + row * stride,
            theme.wall_thickness,
            wall_length,
        )
    raise ValueError(f"invalid wall orientation: {orientation}")


def wall_preview_info(
    state: GameState,
    row: int,
    col: int,
    orientation: Orientation,
) -> Optional[WallPreview]:
    if state.is_terminal() or state.walls_left[state.turn] <= 0:
        return None

    move = ("W", row, col, orientation)
    legal = state.is_legal(move)
    reason = None if legal else state.wall_rejection_reason(orientation, row, col)
    if not legal and reason is None:
        raise RuntimeError("engine rejected a wall without providing a rejection reason")
    return move, legal, reason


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
    for orientation, row, col in state.walls:
        rect = wall_pixel_rect(row, col, orientation, origin, theme)
        pygame.draw.rect(surface, theme.wall, rect)


def draw_wall_preview(
    surface: pygame.Surface,
    preview: Optional[WallPreview],
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    if preview is None:
        return
    move, legal, _ = preview
    rect = wall_pixel_rect(move[1], move[2], move[3], origin, theme)
    color = theme.wall_preview_ok if legal else theme.wall_preview_bad
    overlay = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    overlay.fill((*color, theme.wall_preview_alpha))
    surface.blit(overlay, rect[:2])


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


def status_panel_height(theme: Theme = DEFAULT_THEME) -> int:
    return theme.font_hud * 3 + theme.space_md * 2


def draw_status(
    surface: pygame.Surface,
    state: GameState,
    error_message: Optional[str],
    origin: Origin,
    theme: Theme = DEFAULT_THEME,
) -> None:
    font = pygame.font.Font(None, theme.font_hud)
    winner = state.winner()
    turn_text = (
        f"Player {winner + 1} wins"
        if winner is not None
        else f"Player {state.turn + 1}'s turn"
    )
    lines = (
        (turn_text, theme.text_success if winner is not None else theme.text_primary),
        (
            f"Player 1 walls: {state.walls_left[0]}  |  "
            f"Player 2 walls: {state.walls_left[1]}",
            theme.text_muted,
        ),
        (error_message or "", theme.text_error),
    )
    line_height = font.get_linesize()
    banner_width = surface.get_width() - origin[0] * 2
    banner_height = line_height + theme.space_sm
    pygame.draw.rect(
        surface,
        theme.surface,
        (origin[0], origin[1], banner_width, banner_height),
    )
    message_y = origin[1] + 2 * (line_height + theme.space_xs)
    pygame.draw.rect(
        surface,
        theme.surface,
        (origin[0], message_y, banner_width, banner_height),
    )
    for index, (text, color) in enumerate(lines):
        rendered = font.render(text, True, color)
        surface.blit(
            rendered,
            (origin[0], origin[1] + index * (line_height + theme.space_xs)),
        )


def draw_board(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
    preview: Optional[WallPreview] = None,
) -> None:
    draw_squares(surface, origin, theme)
    draw_highlights(surface, pawn_destinations(state), origin, theme)
    draw_walls(surface, state, origin, theme)
    draw_wall_preview(surface, preview, origin, theme)
    draw_pawns(surface, state, origin, theme)
