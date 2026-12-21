"""Tests for menu/sidebar layout and button hit testing."""
import pygame

from game import GameState
from ui.menu import (
    build_menu_layout,
    button_at,
    draw_menu,
    draw_sidebar,
    format_move_history,
    game_sidebar_layout,
    game_window_size,
    move_history_max_scroll,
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
        "toggle_first",
        "quit",
    }
    assert buttons["toggle_first"].label == "Computer starts first"
    assert buttons["toggle_first"].is_toggle is True
    assert buttons["toggle_first"].toggle_on is False
    assert button_at(center(buttons["hvh"]), layout.buttons) == "hvh"
    assert button_at(center(buttons["hvc_easy"]), layout.buttons) == "hvc_easy"
    assert button_at(center(buttons["hvc_medium"]), layout.buttons) == "hvc_medium"
    assert button_at(center(buttons["hvc_hard"]), layout.buttons) == "hvc_hard"
    assert button_at(center(buttons["toggle_first"]), layout.buttons) == "toggle_first"
    assert button_at(center(buttons["quit"]), layout.buttons) == "quit"

    computer_first_layout = build_menu_layout(
        game_window_size(),
        computer_first=True,
    )
    computer_first_buttons = {
        button.key: button for button in computer_first_layout.buttons
    }
    assert computer_first_buttons["toggle_first"].label == "Computer starts first"
    assert computer_first_buttons["toggle_first"].is_toggle is True
    assert computer_first_buttons["toggle_first"].toggle_on is True

    pygame.font.init()
    surface_off = pygame.Surface(game_window_size())
    surface_on = pygame.Surface(game_window_size())
    draw_menu(surface_off, layout, DEFAULT_THEME)
    draw_menu(surface_on, computer_first_layout, DEFAULT_THEME)
    # Pill toggle knob moves from left (OFF) to right (ON) and track turns cyan.
    btn = buttons["toggle_first"].rect
    left_knob = (btn[0] + btn[2] - DEFAULT_THEME.space_md - 35, btn[1] + btn[3] // 2)
    right_knob = (btn[0] + btn[2] - DEFAULT_THEME.space_md - 13, btn[1] + btn[3] // 2)
    assert surface_off.get_at(left_knob)[:3] == DEFAULT_THEME.text_primary
    assert surface_off.get_at(right_knob)[:3] == DEFAULT_THEME.border
    assert surface_on.get_at(left_knob)[:3] == DEFAULT_THEME.pawn_player0
    assert surface_on.get_at(right_knob)[:3] == DEFAULT_THEME.text_primary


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


def test_move_history_formatting_scroll_and_copy_button():
    pygame.font.init()
    theme = DEFAULT_THEME
    size = game_window_size(theme)
    empty_sidebar = game_sidebar_layout(size, theme, copy_enabled=False)
    assert not empty_sidebar.copy_history_button.enabled
    assert button_at(center(empty_sidebar.copy_history_button), (empty_sidebar.copy_history_button,)) is None

    sidebar = game_sidebar_layout(size, theme, copy_enabled=True)
    copy_rect = sidebar.copy_history_button.rect
    hist_rect = sidebar.history
    assert copy_rect[0] >= hist_rect[0]
    assert copy_rect[0] + copy_rect[2] <= hist_rect[0] + hist_rect[2]
    assert copy_rect[1] >= hist_rect[1]
    assert button_at(center(sidebar.copy_history_button), (sidebar.copy_history_button,)) == "copy_history"

    short_history = ("P1: moved to e2", "P2: moved to e8")
    assert format_move_history(short_history) == "1. P1: moved to e2\n2. P2: moved to e8"
    assert move_history_max_scroll(sidebar, short_history, theme) == 0

    long_history = tuple(f"P{(i % 2) + 1}: moved to e{(i % 8) + 1}" for i in range(40))
    max_scroll = move_history_max_scroll(sidebar, long_history, theme)
    assert max_scroll > 0

    surface = pygame.Surface(size)
    draw_sidebar(
        surface,
        sidebar,
        GameState(),
        long_history,
        None,
        None,
        None,
        theme,
        history_scroll=max_scroll,
        copy_feedback=True,
    )
    # Scrollbar thumb should render at the top of the track when scrolled all the way up.
    track_x = hist_rect[0] + hist_rect[2] - theme.space_sm - 3
    assert surface.get_at((track_x, copy_rect[1] + copy_rect[3] + theme.space_sm + 6))[:3] == theme.border
