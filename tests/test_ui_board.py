"""Tests for board geometry and engine-driven pawn destinations."""
from dataclasses import replace

import pytest
import pygame

from game import GameState
from ui.board import (
    board_pixel_size,
    classify_click,
    draw_board,
    draw_highlights,
    draw_pawns,
    draw_walls,
    draw_wall_preview,
    nearest_wall_anchor,
    pawn_destinations,
    pixel_to_square,
    square_center,
    toggle_orientation,
    wall_pixel_rect,
    wall_preview_info,
)
from ui.theme import DEFAULT_THEME


@pytest.mark.parametrize(
    ("row", "col"),
    [(row, col) for row in range(9) for col in range(9)],
)
def test_square_center_round_trips(row, col):
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_md)
    center = square_center(row, col, origin)
    assert pixel_to_square(center, origin) == (row, col)


def test_pixel_to_square_returns_none_outside_board_and_in_grooves():
    size = board_pixel_size()
    stride = DEFAULT_THEME.cell_size + DEFAULT_THEME.wall_thickness
    assert pixel_to_square((-1, 0)) is None
    assert pixel_to_square((0, -1)) is None
    assert pixel_to_square((size, 0)) is None
    assert pixel_to_square((0, size)) is None
    assert pixel_to_square((DEFAULT_THEME.cell_size, 1)) is None
    assert pixel_to_square((1, DEFAULT_THEME.cell_size)) is None
    assert pixel_to_square((stride, stride)) == (1, 1)
    assert pixel_to_square((0, 0)) == (0, 0)
    assert pixel_to_square((DEFAULT_THEME.cell_size - 1, 0)) == (0, 0)


def test_wall_anchor_snaps_to_nearest_grid_intersection_at_edges_and_corners():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_md)
    size = board_pixel_size(theme)
    stride = theme.cell_size + theme.wall_thickness
    first_anchor = theme.cell_size + theme.wall_thickness // 2
    assert nearest_wall_anchor((origin[0], origin[1]), origin) == (0, 0)
    assert nearest_wall_anchor((origin[0] + size - 1, origin[1]), origin) == (0, 7)
    assert nearest_wall_anchor((origin[0], origin[1] + size - 1), origin) == (7, 0)
    assert nearest_wall_anchor(
        (origin[0] + size - 1, origin[1] + size - 1), origin
    ) == (7, 7)
    assert nearest_wall_anchor(
        (origin[0] + first_anchor + 4 * stride, origin[1] + first_anchor + 2 * stride),
        origin,
    ) == (2, 4)
    assert nearest_wall_anchor((origin[0] + size, origin[1]), origin) is None


def test_click_classification_distinguishes_square_groove_and_outside():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    row, col = 2, 3
    stride = theme.cell_size + theme.wall_thickness
    groove_center = (
        origin[0] + col * stride + theme.cell_size // 2,
        origin[1] + row * stride + theme.cell_size + theme.wall_thickness // 2,
    )
    vertical_groove_center = (
        origin[0] + col * stride + theme.cell_size + theme.wall_thickness // 2,
        origin[1] + row * stride + theme.cell_size // 2,
    )
    assert classify_click(square_center(row, col, origin), origin) == ("pawn", row, col)
    assert classify_click(groove_center, origin) == ("wall", row, col)
    assert classify_click(vertical_groove_center, origin) == ("wall", row, col)
    assert classify_click((origin[0] - 1, origin[1]), origin) is None
    assert classify_click((origin[0] + board_pixel_size(), origin[1]), origin) is None


def test_orientation_toggle_switches_both_directions():
    assert toggle_orientation("H") == "V"
    assert toggle_orientation("V") == "H"


def test_wall_pixel_rect_uses_engine_anchor_and_two_square_length():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_md)
    horizontal = wall_pixel_rect(3, 4, "H", origin, theme)
    vertical = wall_pixel_rect(3, 4, "V", origin, theme)
    assert horizontal[2:] == (2 * theme.cell_size + theme.wall_thickness, theme.wall_thickness)
    assert vertical[2:] == (theme.wall_thickness, 2 * theme.cell_size + theme.wall_thickness)


@pytest.mark.parametrize(
    "state",
    [
        GameState(),
        GameState(pawns=((4, 4), (3, 4)), turn=0),
        GameState(
            pawns=((4, 4), (3, 4)),
            walls=frozenset({("H", 2, 4)}),
            turn=0,
        ),
    ],
    ids=("initial", "straight-jump", "diagonal-jump"),
)
def test_pawn_destinations_matches_legal_pawn_moves(state):
    expected = {
        (move[1], move[2])
        for move in state.legal_moves()
        if move[0] == "M"
    }
    assert pawn_destinations(state) == expected


def test_pawn_destinations_include_straight_jump():
    state = GameState(pawns=((4, 4), (3, 4)), turn=0)
    assert (2, 4) in pawn_destinations(state)


def test_pawn_destinations_include_diagonal_jumps():
    state = GameState(
        pawns=((4, 4), (3, 4)),
        walls=frozenset({("H", 2, 4)}),
        turn=0,
    )
    assert pawn_destinations(state) == {(5, 4), (4, 3), (4, 5), (3, 3), (3, 5)}


def test_wall_preview_legality_comes_from_engine_for_legal_and_rejected_walls():
    path_blocking_walls = frozenset({
        ("H", 1, 2), ("H", 3, 2), ("H", 3, 5), ("H", 4, 0),
        ("H", 4, 2), ("H", 4, 4), ("H", 5, 1), ("H", 5, 3),
        ("H", 5, 5), ("H", 6, 2), ("V", 0, 1), ("V", 0, 2),
        ("V", 1, 7), ("V", 7, 1),
    })
    scenarios = (
        (GameState(), (3, 3, "H"), True, None),
        (
            GameState(walls=frozenset({("H", 3, 3)})),
            (3, 4, "H"),
            False,
            "wall overlaps an existing wall",
        ),
        (
            GameState(walls=frozenset({("H", 3, 3)})),
            (3, 3, "V"),
            False,
            "wall crosses an existing wall",
        ),
        (
            GameState(
                pawns=((8, 0), (0, 8)),
                walls_left=(3, 3),
                walls=path_blocking_walls,
            ),
            (5, 2, "V"),
            False,
            "wall blocks a player's path",
        ),
    )
    for state, (row, col, orientation), expected_legal, expected_reason in scenarios:
        preview = wall_preview_info(state, row, col, orientation)
        assert preview is not None
        move, shown_legal, reason = preview
        assert shown_legal is state.is_legal(move) is expected_legal
        assert reason == expected_reason


def test_wall_preview_is_hidden_when_current_player_has_no_walls():
    state = GameState(walls_left=(0, 10))
    assert wall_preview_info(state, 3, 3, "H") is None


def test_wall_preview_uses_theme_valid_and_invalid_colours():
    theme = replace(
        DEFAULT_THEME,
        wall_preview_ok=(10, 200, 30),
        wall_preview_bad=(220, 20, 10),
        wall_preview_alpha=255,
    )
    origin = (theme.space_lg, theme.space_lg)
    size = board_pixel_size(theme) + theme.space_lg * 2
    legal_state = GameState()
    illegal_state = GameState(walls=frozenset({("H", 3, 3)}))
    legal_preview = wall_preview_info(legal_state, 3, 3, "H")
    illegal_preview = wall_preview_info(illegal_state, 3, 4, "H")
    legal_surface = pygame.Surface((size, size))
    illegal_surface = pygame.Surface((size, size))

    draw_wall_preview(legal_surface, legal_preview, origin, theme)
    draw_wall_preview(illegal_surface, illegal_preview, origin, theme)

    legal_rect = wall_pixel_rect(3, 3, "H", origin, theme)
    illegal_rect = wall_pixel_rect(3, 4, "H", origin, theme)
    legal_sample = (legal_rect[0] + legal_rect[2] // 2, legal_rect[1] + legal_rect[3] // 2)
    illegal_sample = (
        illegal_rect[0] + illegal_rect[2] // 2,
        illegal_rect[1] + illegal_rect[3] // 2,
    )
    assert legal_surface.get_at(legal_sample)[:3] == theme.wall_preview_ok
    assert illegal_surface.get_at(illegal_sample)[:3] == theme.wall_preview_bad


def test_wall_preview_uses_theme_alpha_for_transparency():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    size = board_pixel_size(theme) + theme.space_lg * 2
    surface = pygame.Surface((size, size))
    surface.fill(theme.background)
    preview = wall_preview_info(GameState(), 3, 3, "H")
    rect = wall_pixel_rect(3, 3, "H", origin, theme)

    draw_wall_preview(surface, preview, origin, theme)

    sample = (rect[0] + rect[2] // 2, rect[1] + rect[3] // 2)
    color = surface.get_at(sample)[:3]
    assert color != theme.background
    assert color != theme.wall_preview_ok


def test_draw_board_renders_pawns_highlights_and_existing_wall_grooves():
    pygame.font.init()
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    size = board_pixel_size(theme) + theme.space_lg * 2
    surface = pygame.Surface((size, size))
    state = GameState(walls=frozenset({("H", 3, 2), ("V", 5, 5)}))

    draw_board(surface, state, origin, theme)

    horizontal_sample = (
        origin[0] + 2 * (theme.cell_size + theme.wall_thickness) + theme.cell_size // 2,
        origin[1] + 3 * (theme.cell_size + theme.wall_thickness) + theme.cell_size + theme.wall_thickness // 2,
    )
    vertical_sample = (
        origin[0] + 5 * (theme.cell_size + theme.wall_thickness) + theme.cell_size + theme.wall_thickness // 2,
        origin[1] + 5 * (theme.cell_size + theme.wall_thickness) + theme.cell_size // 2,
    )
    assert surface.get_at(horizontal_sample)[:3] == theme.wall
    assert surface.get_at(vertical_sample)[:3] == theme.wall
    assert surface.get_at(square_center(8, 4, origin, theme))[:3] == theme.pawn_player0
    assert surface.get_at(square_center(0, 4, origin, theme))[:3] == theme.pawn_player1
    assert surface.get_at(square_center(7, 4, origin, theme))[:3] == theme.highlight_move


def test_board_goal_rows_and_last_wall_highlight_render():
    pygame.font.init()
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    size = board_pixel_size(theme) + theme.space_lg * 2
    surface = pygame.Surface((size, size))
    state = GameState(walls=frozenset({("H", 3, 2), ("V", 5, 5)}))

    draw_board(surface, state, origin, theme, last_wall=("H", 3, 2))

    assert surface.get_at(square_center(0, 0, origin, theme))[:3] == theme.goal_row_p2
    assert surface.get_at(square_center(4, 0, origin, theme))[:3] == theme.board_square
    assert surface.get_at(square_center(8, 0, origin, theme))[:3] == theme.goal_row_p1
    last_wall_rect = wall_pixel_rect(3, 2, "H", origin, theme)
    outline_pixel = (last_wall_rect[0] + last_wall_rect[2] // 2, last_wall_rect[1] + 1)
    assert surface.get_at(outline_pixel)[:3] == theme.wall_last_outline


def test_legal_move_highlight_color_tracks_the_active_player():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    surface = pygame.Surface((board_pixel_size(theme) + 64,) * 2)
    center = square_center(3, 3, origin, theme)

    draw_highlights(surface, {(3, 3)}, origin, theme, active_player=0)
    assert surface.get_at(center)[:3] == theme.highlight_move_p1

    surface.fill(theme.background)
    draw_highlights(surface, {(3, 3)}, origin, theme, active_player=1)
    assert surface.get_at(center)[:3] == theme.highlight_move_p2


def test_placed_wall_colors_follow_ui_owner_map_without_changing_engine_walls():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    surface = pygame.Surface((board_pixel_size(theme) + 64,) * 2)
    walls = frozenset({("H", 3, 2), ("V", 5, 5)})
    state = GameState(walls=walls)
    owners = {("H", 3, 2): 0, ("V", 5, 5): 1}

    draw_walls(surface, state, origin, theme, wall_owners=owners)

    horizontal = wall_pixel_rect(3, 2, "H", origin, theme)
    vertical = wall_pixel_rect(5, 5, "V", origin, theme)
    horizontal_center = (
        horizontal[0] + horizontal[2] // 2,
        horizontal[1] + horizontal[3] // 2,
    )
    vertical_center = (
        vertical[0] + vertical[2] // 2,
        vertical[1] + vertical[3] // 2,
    )
    assert surface.get_at(horizontal_center)[:3] == theme.wall_player0
    assert surface.get_at(vertical_center)[:3] == theme.wall_player1
    assert state.walls == walls


def test_pawn_specular_highlights_are_translucent_white_not_dark_spots():
    theme = DEFAULT_THEME
    origin = (theme.space_lg, theme.space_lg)
    surface = pygame.Surface((board_pixel_size(theme) + 64,) * 2)
    surface.fill(theme.background)

    draw_pawns(surface, GameState(), origin, theme, active_player=None)

    scale = theme.pawn_supersample_scale
    radius = theme.pawn_radius
    padding = theme.pawn_render_padding
    scaled_radius = radius * scale
    gloss_center = (padding + radius) * scale - scaled_radius // 3
    core_center = gloss_center - theme.pawn_gloss_radius * scale // 3
    sample_offset = core_center // scale - radius - padding
    for pawn_center in (
        square_center(8, 4, origin, theme),
        square_center(0, 4, origin, theme),
    ):
        sample = (
            pawn_center[0] + sample_offset,
            pawn_center[1] + sample_offset,
        )
        highlight = surface.get_at(sample)
        assert min(highlight[:3]) > 160
        assert sum(highlight[:3]) > 650
