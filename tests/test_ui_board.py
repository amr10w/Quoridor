"""Tests for board geometry and engine-driven pawn destinations."""
import pytest
import pygame

from game import GameState
from ui.board import (
    board_pixel_size,
    draw_board,
    pawn_destinations,
    pixel_to_square,
    square_center,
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


def test_draw_board_renders_pawns_highlights_and_existing_wall_grooves():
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
