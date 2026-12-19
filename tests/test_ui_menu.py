"""Tests for pure menu layout and click selection."""
from ui.menu import button_at, build_menu_layout, game_action_buttons
from ui.theme import DEFAULT_THEME


def center(button):
    x, y, width, height = button.rect
    return x + width // 2, y + height // 2


def test_main_menu_offers_hvh_hvc_and_quit_actions():
    layout = build_menu_layout((668, 772), "main")
    buttons = {button.key: button for button in layout.buttons}

    assert set(buttons) == {"hvh", "hvc", "quit"}
    assert button_at(center(buttons["hvh"]), layout.buttons) == "hvh"
    assert button_at(center(buttons["hvc"]), layout.buttons) == "hvc"


def test_difficulty_menu_shows_unavailable_levels_as_disabled():
    layout = build_menu_layout(
        (668, 772),
        "difficulty",
        message="Computer options are coming soon.",
    )
    buttons = {button.key: button for button in layout.buttons}

    assert set(buttons) == {"easy", "medium", "hard", "back"}
    for key in ("easy", "medium", "hard"):
        assert not buttons[key].enabled
        assert button_at(center(buttons[key]), layout.buttons) is None
    assert button_at(center(buttons["back"]), layout.buttons) == "back"
    assert layout.message == "Computer options are coming soon."


def test_game_action_buttons_fit_inside_window():
    buttons = game_action_buttons(668)

    assert [button.key for button in buttons] == ["menu", "new_game"]
    assert all(button.rect[0] >= DEFAULT_THEME.space_lg for button in buttons)
    assert all(button.rect[0] + button.rect[2] <= 668 - DEFAULT_THEME.space_lg for button in buttons)
    assert button_at(center(buttons[0]), buttons) == "menu"
    assert button_at(center(buttons[1]), buttons) == "new_game"
