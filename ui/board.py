"""Board geometry and rendering for the Quoridor Pygame interface."""
from math import floor
from typing import Literal, Mapping, Optional, Set, Tuple

import pygame

from game import BOARD_SIZE, GameState
from game.constants import WALL_GRID
from game.moves import Orientation, WallMove
from .theme import DEFAULT_THEME, Color, Theme

Pixel = Tuple[float, float]
Origin = Tuple[int, int]
Square = Tuple[int, int]
ClickTarget = Tuple[Literal["pawn", "wall"], int, int]
WallPreview = Tuple[WallMove, bool, Optional[str]]


def board_pixel_size(theme: Theme = DEFAULT_THEME) -> int:
    """Return the total square board width/height in pixels for `theme`."""
    return BOARD_SIZE * theme.cell_size + (BOARD_SIZE - 1) * theme.wall_thickness


def square_center(
    row: int,
    col: int,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> Origin:
    """Return the pixel center `(x, y)` of board square `(row, col)`."""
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
    """Map a pixel coordinate to `(row, col)`, or None if on a groove or off-board."""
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
    """Flip wall orientation between horizontal (`'H'`) and vertical (`'V'`)."""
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
    """Return the `(x, y, width, height)` bounding rectangle for a wall."""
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
    """Return `(move, is_legal, rejection_reason)` for a hovered wall, or None if unavailable."""
    if state.is_terminal() or state.walls_left[state.turn] <= 0:
        return None

    move = ("W", row, col, orientation)
    reason = state.wall_rejection_reason(orientation, row, col)
    return move, (reason is None), reason


def pawn_destinations(state: GameState) -> Set[Square]:
    """Return the set of board squares the active player's pawn can legally move to."""
    if state.is_terminal():
        return set()
    return {(move[1], move[2]) for move in state.pawn_moves_for()}


def draw_squares(
    surface: pygame.Surface,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
) -> None:
    stride = theme.cell_size + theme.wall_thickness
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            color = theme.board_square
            if row == 0:
                color = theme.goal_row_p2
            elif row == BOARD_SIZE - 1:
                color = theme.goal_row_p1
            rect = (
                origin[0] + col * stride,
                origin[1] + row * stride,
                theme.cell_size,
                theme.cell_size,
            )
            pygame.draw.rect(
                surface,
                color,
                rect,
                border_radius=theme.board_tile_radius,
            )
            pygame.draw.rect(
                surface,
                theme.board_square_border,
                rect,
                width=theme.outline_width,
                border_radius=theme.board_tile_radius,
            )


def draw_highlights(
    surface: pygame.Surface,
    destinations: Set[Square],
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
    active_player: int = 0,
) -> None:
    color = (
        theme.highlight_move_p1
        if active_player == 0
        else theme.highlight_move_p2
    )
    stride = theme.cell_size + theme.wall_thickness
    for row, col in destinations:
        rect = (
            origin[0] + col * stride,
            origin[1] + row * stride,
            theme.cell_size,
            theme.cell_size,
        )
        pygame.draw.rect(
            surface,
            color,
            rect,
            width=theme.move_border_width,
            border_radius=theme.board_tile_radius,
        )
        _draw_smooth_circle(
            surface,
            color,
            (rect[0] + theme.cell_size // 2, rect[1] + theme.cell_size // 2),
            theme.move_dot_radius,
            theme.pawn_supersample_scale,
        )


def _draw_smooth_circle(
    surface: pygame.Surface,
    color: Color,
    center: Origin,
    radius: int,
    scale: int,
) -> None:
    diameter = radius * 2
    circle = pygame.Surface((diameter * scale, diameter * scale), pygame.SRCALPHA)
    pygame.draw.circle(
        circle,
        color,
        (radius * scale, radius * scale),
        radius * scale,
    )
    image = pygame.transform.smoothscale(circle, (diameter, diameter))
    surface.blit(image, (center[0] - radius, center[1] - radius))


def draw_board_frame(
    surface: pygame.Surface,
    origin: Origin,
    theme: Theme,
) -> None:
    board_size = board_pixel_size(theme)
    padding = theme.board_frame_padding
    frame = (
        origin[0] - padding,
        origin[1] - padding,
        board_size + padding * 2,
        board_size + padding * 2,
    )
    pygame.draw.rect(
        surface,
        theme.board_frame,
        frame,
        width=theme.board_frame_width,
        border_radius=theme.panel_corner_radius,
    )


def draw_direction_labels(
    surface: pygame.Surface,
    origin: Origin,
    theme: Theme,
) -> None:
    font = pygame.font.Font(None, theme.font_body)
    board_size = board_pixel_size(theme)
    padding = theme.board_frame_padding
    gap = theme.direction_label_gap
    top = font.render("PLAYER 2", True, theme.pawn_player1)
    bottom = font.render("PLAYER 1", True, theme.pawn_player0)
    center_x = origin[0] + board_size // 2
    top_y = origin[1] - padding - gap - top.get_height()
    bottom_y = origin[1] + board_size + padding + gap
    marker = theme.direction_marker_size
    label_gap = theme.space_sm
    for label, y, color, points in (
        (
            top,
            top_y,
            theme.pawn_player1,
            ((0, marker), (marker, marker), (marker // 2, 0)),
        ),
        (
            bottom,
            bottom_y,
            theme.pawn_player0,
            ((0, 0), (marker, 0), (marker // 2, marker)),
        ),
    ):
        total_width = marker + label_gap + label.get_width()
        left = center_x - total_width // 2
        marker_y = y + (label.get_height() - marker) // 2
        polygon = tuple((left + px, marker_y + py) for px, py in points)
        pygame.draw.polygon(surface, color, polygon)
        surface.blit(label, (left + marker + label_gap, y))


def draw_walls(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
    last_wall: Optional[Tuple[str, int, int]] = None,
    wall_owners: Optional[Mapping[Tuple[str, int, int], int]] = None,
) -> None:
    for orientation, row, col in state.walls:
        wall_id = (orientation, row, col)
        owner = wall_owners.get(wall_id) if wall_owners is not None else None
        color = (
            theme.wall_player0
            if owner == 0
            else theme.wall_player1
            if owner == 1
            else theme.wall
        )
        rect = wall_pixel_rect(row, col, orientation, origin, theme)
        pygame.draw.rect(
            surface,
            color,
            rect,
            border_radius=theme.wall_corner_radius,
        )
        if last_wall == (orientation, row, col):
            pygame.draw.rect(
                surface,
                theme.wall_last_outline,
                rect,
                width=theme.wall_last_outline_width,
                border_radius=theme.wall_corner_radius,
            )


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
    pygame.draw.rect(
        overlay,
        (*color, theme.wall_preview_alpha),
        overlay.get_rect(),
        border_radius=theme.wall_corner_radius,
    )
    surface.blit(overlay, rect[:2])


def draw_pawns(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
    active_player: Optional[int] = 0,
) -> None:
    for player, (row, col) in enumerate(state.pawns):
        center = square_center(row, col, origin, theme)
        color = theme.pawn_player0 if player == 0 else theme.pawn_player1
        scale = theme.pawn_supersample_scale
        padding = theme.pawn_render_padding
        diameter = theme.pawn_radius * 2
        render_size = (diameter + padding * 2) * scale
        pawn_surface = pygame.Surface((render_size, render_size), pygame.SRCALPHA)
        scaled_center = ((padding + theme.pawn_radius) * scale,) * 2
        scaled_radius = theme.pawn_radius * scale
        shadow_color = (*theme.pawn_shadow, theme.pawn_shadow_alpha)
        pygame.draw.circle(
            pawn_surface,
            shadow_color,
            (scaled_center[0], scaled_center[1] + (theme.pawn_shadow_offset + 1) * scale),
            scaled_radius + scale,
        )
        pygame.draw.circle(
            pawn_surface,
            shadow_color,
            (scaled_center[0], scaled_center[1] + theme.pawn_shadow_offset * scale),
            scaled_radius,
        )
        pygame.draw.circle(pawn_surface, color, scaled_center, scaled_radius)
        gloss_center = (
            scaled_center[0] - scaled_radius // 3,
            scaled_center[1] - scaled_radius // 3,
        )
        gloss_layer = pygame.Surface((render_size, render_size), pygame.SRCALPHA)
        pygame.draw.circle(
            gloss_layer,
            (*theme.pawn_gloss, theme.pawn_gloss_alpha),
            gloss_center,
            theme.pawn_gloss_radius * scale,
        )
        pygame.draw.circle(
            gloss_layer,
            (*theme.pawn_gloss, theme.pawn_gloss_core_alpha),
            (
                gloss_center[0] - theme.pawn_gloss_radius * scale // 3,
                gloss_center[1] - theme.pawn_gloss_radius * scale // 3,
            ),
            theme.pawn_gloss_core_radius * scale,
        )
        pawn_surface.blit(gloss_layer, (0, 0))
        if player == active_player:
            rim = theme.pawn_active_rim_p0 if player == 0 else theme.pawn_active_rim_p1
            pygame.draw.circle(
                pawn_surface,
                rim,
                scaled_center,
                scaled_radius,
                width=theme.pawn_active_rim_width * scale,
            )
        pawn_image = pygame.transform.smoothscale(
            pawn_surface, (diameter + padding * 2, diameter + padding * 2)
        )
        surface.blit(
            pawn_image,
            (
                center[0] - theme.pawn_radius - padding,
                center[1] - theme.pawn_radius - padding,
            ),
        )


def draw_board(
    surface: pygame.Surface,
    state: GameState,
    origin: Origin = (0, 0),
    theme: Theme = DEFAULT_THEME,
    preview: Optional[WallPreview] = None,
    last_wall: Optional[Tuple[str, int, int]] = None,
    active_player: Optional[int] = 0,
    wall_owners: Optional[Mapping[Tuple[str, int, int], int]] = None,
) -> None:
    draw_board_frame(surface, origin, theme)
    draw_direction_labels(surface, origin, theme)
    draw_squares(surface, origin, theme)
    if active_player is not None:
        draw_highlights(
            surface,
            pawn_destinations(state),
            origin,
            theme,
            active_player,
        )
    draw_walls(surface, state, origin, theme, last_wall, wall_owners)
    draw_wall_preview(surface, preview, origin, theme)
    draw_pawns(surface, state, origin, theme, active_player)
