"""Shared visual tokens for the Quoridor Pygame interface."""
from dataclasses import dataclass
from typing import Tuple

Color = Tuple[int, int, int]


@dataclass(frozen=True)
class Theme:
    """Immutable color palette, layout dimensions, and typography tokens for the UI."""

    background: Color = (13, 18, 28)
    surface: Color = (20, 27, 40)
    surface_hover: Color = (29, 39, 58)
    border: Color = (44, 56, 78)
    board_frame: Color = (226, 232, 240)
    board_square: Color = (20, 27, 39)
    board_square_border: Color = (45, 58, 79)
    goal_row_p1: Color = (42, 42, 46)
    goal_row_p2: Color = (22, 44, 62)
    pawn_player0: Color = (56, 210, 240)
    pawn_player1: Color = (245, 166, 76)
    pawn_gloss: Color = (255, 255, 255)
    highlight_move_p1: Color = (56, 210, 240)
    highlight_move_p2: Color = (245, 166, 76)
    wall_player0: Color = (56, 210, 240)
    wall_player1: Color = (245, 152, 66)
    pawn_shadow: Color = (0, 0, 0)
    pawn_active_rim_p0: Color = (180, 246, 255)
    pawn_active_rim_p1: Color = (255, 220, 174)
    highlight_move: Color = (56, 210, 240)
    wall: Color = (245, 152, 66)
    wall_last_outline: Color = (248, 250, 252)
    wall_preview_ok: Color = (64, 212, 140)
    wall_preview_bad: Color = (240, 82, 82)
    wall_preview_alpha: int = 170
    text_primary: Color = (241, 245, 249)
    text_muted: Color = (148, 163, 184)
    text_error: Color = (248, 113, 113)
    text_success: Color = (74, 222, 128)

    space_xs: int = 4
    space_sm: int = 8
    space_md: int = 16
    space_lg: int = 24
    layout_margin: int = 32
    layout_gap: int = 32
    sidebar_width: int = 330
    sidebar_padding: int = 14
    sidebar_gap: int = 12
    sidebar_player_card_height: int = 82
    sidebar_status_height: int = 96
    sidebar_controls_height: int = 72
    sidebar_controls_padding: int = 10
    sidebar_action_height: int = 48
    sidebar_action_gap: int = 10
    direction_label_height: int = 24
    direction_label_gap: int = 8
    direction_marker_size: int = 10
    board_frame_padding: int = 12

    cell_size: int = 60
    wall_thickness: int = 10
    pawn_radius: int = 20
    frame_rate: int = 60
    menu_button_width: int = 360
    menu_button_height: int = 56
    menu_button_gap: int = 12

    ui_corner_radius: int = 8
    panel_corner_radius: int = 12
    board_tile_radius: int = 6
    wall_corner_radius: int = 4
    outline_width: int = 1
    board_frame_width: int = 2
    move_border_width: int = 2
    move_dot_radius: int = 5
    wall_last_outline_width: int = 2
    pawn_supersample_scale: int = 2
    pawn_render_padding: int = 3
    pawn_shadow_offset: int = 2
    pawn_shadow_alpha: int = 76
    pawn_gloss_alpha: int = 110
    pawn_gloss_core_alpha: int = 165
    pawn_gloss_radius: int = 8
    pawn_gloss_core_radius: int = 4
    sidebar_pawn_radius: int = 10
    sidebar_pawn_gloss_offset: Tuple[int, int] = (-2, -3)
    move_history_line_gap: int = 3
    pawn_active_rim_width: int = 1

    font_title: int = 36
    font_body: int = 18
    font_player: int = 18
    font_status: int = 21
    font_button: int = 16
    font_small: int = 14
    font_move: int = 15


DEFAULT_THEME = Theme()
