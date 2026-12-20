"""Tests for menu/sidebar layout and button hit testing."""
import pygame

from game import GameState
from ui.menu import (
    build_menu_layout,
    button_at,
    draw_sidebar,
    game_sidebar_layout,
    game_window_size,
)
from ui.theme import DEFAULT_THEME


def center(button):
    x, y, width, height = button.rect
    return x + width // 2, y + height // 2


def test_main_menu_offers_human_modes_difficulty_levels_and_quit():
    layout = build_menu_layout(game_window_size())
    buttons = {button.key: button for button in layout.buttons}

    assert set(buttons) == {
        "hvh",
        "hvc_easy",
        "hvc_medium",
        "hvc_hard",
        "quit",
    }
    assert button_at(center(buttons["hvh"]), layout.buttons) == "hvh"
    assert button_at(center(buttons["hvc_easy"]), layout.buttons) == "hvc_easy"
    assert button_at(center(buttons["hvc_medium"]), layout.buttons) == "hvc_medium"
    assert button_at(center(buttons["hvc_hard"]), layout.buttons) == "hvc_hard"
    assert button_at(center(buttons["quit"]), layout.buttons) == "quit"


def test_sidebar_buttons_use_their_rendered_rects_and_disable_by_match_state():
    size = game_window_size()
    sidebar = game_sidebar_layout(size, undo_enabled=False, match_over=False)
    buttons = {button.key: button for button in sidebar.buttons}

    assert set(buttons) == {"undo", "resign", "restart", "leave"}
    assert not buttons["undo"].enabled
    assert buttons["resign"].enabled
    assert button_at(center(buttons["undo"]), sidebar.buttons) is None
    assert button_at(center(buttons["resign"]), sidebar.buttons) == "resign"
    assert button_at(center(buttons["restart"]), sidebar.buttons) == "restart"
    assert button_at(center(buttons["leave"]), sidebar.buttons) == "leave"

    ended = game_sidebar_layout(size, undo_enabled=False, match_over=True)
    ended_buttons = {button.key: button for button in ended.buttons}
    assert not ended_buttons["resign"].enabled
    assert button_at(center(ended_buttons["resign"]), ended.buttons) is None


def test_sidebar_panels_fit_and_action_buttons_form_two_rows():
    width, height = game_window_size()
    sidebar = game_sidebar_layout((width, height), DEFAULT_THEME)
    left, top, panel_width, panel_height = sidebar.bounds

    assert left >= DEFAULT_THEME.layout_margin
    assert left + panel_width <= width - DEFAULT_THEME.layout_margin
    assert top + panel_height == height - DEFAULT_THEME.layout_margin
    assert sidebar.player1[1] == sidebar.player2[1]
    assert sidebar.buttons[0].rect[1] == sidebar.buttons[1].rect[1]
    assert sidebar.buttons[2].rect[1] == sidebar.buttons[3].rect[1]
    assert sidebar.buttons[2].rect[1] > sidebar.buttons[0].rect[1]
    assert sidebar.history[1] + sidebar.history[3] <= height - DEFAULT_THEME.layout_margin


def test_player_card_pawn_icons_use_a_bright_white_specular_highlight():
    pygame.font.init()
    theme = DEFAULT_THEME
    size = game_window_size(theme)
    surface = pygame.Surface(size)
    surface.fill(theme.background)
    layout = game_sidebar_layout(size, theme)

    draw_sidebar(surface, layout, GameState(), (), None, None, None, theme)

    for rect in (layout.player1, layout.player2):
        icon_center = (
            rect[0] + theme.sidebar_padding,
            rect[1] + theme.space_md,
        )
        sample = (
            icon_center[0] + theme.sidebar_pawn_gloss_offset[0],
            icon_center[1] + theme.sidebar_pawn_gloss_offset[1],
        )
        highlight = surface.get_at(sample)
        assert min(highlight[:3]) > 160
        assert sum(highlight[:3]) > 650
