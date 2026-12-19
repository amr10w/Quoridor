"""Design system: every colour, size and font lives here as a design token.

Rules for UI code (Omar): never write a raw colour or pixel value in drawing
code; read it from the Theme. Changing the look of the whole game then means
editing this one file. The Theme is a frozen dataclass (immutable), so a
second theme (e.g. dark/high-contrast) is just another instance.
"""
from dataclasses import dataclass
from typing import Tuple

Color = Tuple[int, int, int]


@dataclass(frozen=True)
class Theme:
    # --- colour tokens (semantic names, not "red"/"blue") ---
    background: Color = (30, 33, 40)
    surface: Color = (45, 50, 60)
    board_square: Color = (222, 196, 150)
    board_square_alt: Color = (205, 175, 125)
    wall: Color = (92, 52, 28)
    wall_preview_ok: Color = (110, 170, 90)
    wall_preview_bad: Color = (200, 70, 60)
    wall_preview_alpha: int = 128
    pawn_player0: Color = (235, 235, 235)
    pawn_player1: Color = (40, 40, 40)
    highlight_move: Color = (90, 160, 230)
    text_primary: Color = (240, 240, 240)
    text_muted: Color = (160, 165, 175)
    text_error: Color = (235, 100, 90)
    text_success: Color = (120, 200, 120)
    # --- spacing scale (px) ---
    space_xs: int = 4
    space_sm: int = 8
    space_md: int = 16
    space_lg: int = 24
    # --- board geometry (px) ---
    cell_size: int = 60
    wall_thickness: int = 10
    pawn_radius: int = 20
    frame_rate: int = 60
    menu_button_width: int = 360
    menu_button_height: int = 56
    menu_button_gap: int = 12
    action_button_width: int = 120
    action_button_height: int = 36
    # --- typography (px) ---
    font_body: int = 20
    font_title: int = 32
    font_hud: int = 24


DEFAULT_THEME = Theme()
