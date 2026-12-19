"""Tests for mouse-to-engine interaction."""
import pygame

from game import GameState
from ui.app import apply_pawn_click, apply_wall_click
from ui.board import (
    board_pixel_size,
    square_center,
    status_panel_height,
    wall_preview_info,
)
from ui.menu import build_menu_layout, game_action_buttons
from ui.theme import DEFAULT_THEME


def window_size():
    theme = DEFAULT_THEME
    margin = theme.space_lg
    board_size = board_pixel_size(theme)
    hud_height = status_panel_height(theme)
    return board_size + margin * 2, board_size + margin * 2 + hud_height


def menu_click(key):
    layout = build_menu_layout(window_size(), "main")
    button = next(button for button in layout.buttons if button.key == key)
    x, y, width, height = button.rect
    return pygame.event.Event(
        pygame.MOUSEBUTTONDOWN,
        {"button": pygame.BUTTON_LEFT, "pos": (x + width // 2, y + height // 2)},
    )


def test_hvh_menu_starts_game_and_new_game_resets_state_headlessly(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    from ui import app

    theme = DEFAULT_THEME
    margin = theme.space_lg
    origin = (margin, margin + status_panel_height(theme))
    action_buttons = game_action_buttons(window_size()[0], theme)
    new_game = next(button for button in action_buttons if button.key == "new_game")
    x, y, width, height = new_game.rect
    events = [
        menu_click("hvh"),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {
                "button": pygame.BUTTON_LEFT,
                "pos": square_center(7, 4, origin),
            },
        ),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {
                "button": pygame.BUTTON_LEFT,
                "pos": (x + width // 2, y + height // 2),
            },
        ),
        pygame.event.Event(pygame.QUIT),
    ]
    positions = []
    real_draw_board = app.draw_board

    def record_state(*args, **kwargs):
        positions.append(args[1].pawns)
        return real_draw_board(*args, **kwargs)

    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_board", record_state)

    app.run()

    assert positions[0] == ((8, 4), (0, 4))
    assert positions[1] == ((7, 4), (0, 4))
    assert positions[2:] == [((8, 4), (0, 4)), ((8, 4), (0, 4))]
    assert not pygame.get_init()


def test_hvc_menu_explains_deferred_difficulties_and_returns_to_main(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    from ui import app

    difficulty_layout = build_menu_layout(
        window_size(),
        "difficulty",
        message="Computer options are coming soon.",
    )
    easy = next(button for button in difficulty_layout.buttons if button.key == "easy")
    back = next(button for button in difficulty_layout.buttons if button.key == "back")

    def button_click(button):
        x, y, width, height = button.rect
        return pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {
                "button": pygame.BUTTON_LEFT,
                "pos": (x + width // 2, y + height // 2),
            },
        )

    events = [
        menu_click("hvc"),
        button_click(easy),
        button_click(back),
        pygame.event.Event(pygame.QUIT),
    ]
    pages = []
    real_draw_menu = app.draw_menu

    def record_menu(surface, layout, theme):
        pages.append((layout.title, layout.message))
        return real_draw_menu(surface, layout, theme)

    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_menu", record_menu)

    app.run()

    assert pages[:3] == [
        ("Choose a difficulty", "Computer options are coming soon."),
        ("Choose a difficulty", "Computer options are coming soon."),
        ("Quoridor", None),
    ]
    assert not pygame.get_init()


def test_terminal_game_blocks_board_input_but_allows_new_game(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    from ui import app

    theme = DEFAULT_THEME
    margin = theme.space_lg
    origin = (margin, margin + status_panel_height(theme))
    new_game = next(
        button
        for button in game_action_buttons(window_size()[0], theme)
        if button.key == "new_game"
    )
    x, y, width, height = new_game.rect
    real_game_state = app.GameState
    created_states = 0

    def game_state_factory():
        nonlocal created_states
        created_states += 1
        if created_states == 2:
            return real_game_state(pawns=((0, 4), (0, 5)))
        return real_game_state()

    events = [
        menu_click("hvh"),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {
                "button": pygame.BUTTON_LEFT,
                "pos": square_center(7, 4, origin),
            },
        ),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {
                "button": pygame.BUTTON_LEFT,
                "pos": (x + width // 2, y + height // 2),
            },
        ),
        pygame.event.Event(pygame.QUIT),
    ]
    winners = []
    real_draw_status = app.draw_status

    def record_winner(surface, state, error_message, status_origin, theme):
        winners.append(state.winner())
        return real_draw_status(surface, state, error_message, status_origin, theme)

    monkeypatch.setattr(app, "GameState", game_state_factory)
    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_status", record_winner)

    app.run()

    assert winners == [0, 0, None, None]
    assert not pygame.get_init()


def test_clicking_legal_square_applies_engine_move_and_changes_turn():
    state = GameState()
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_lg)
    position = square_center(7, 4, origin)

    updated = apply_pawn_click(state, position, origin)

    assert updated.pawns[0] == (7, 4)
    assert updated.turn == 1
    assert state.pawns[0] == (8, 4)
    assert state.turn == 0


def test_clicking_illegal_square_or_outside_board_preserves_state():
    state = GameState()
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_lg)

    assert apply_pawn_click(state, square_center(0, 0, origin), origin) is state
    assert apply_pawn_click(state, (0, 0), origin) is state


def test_legal_wall_click_places_wall_and_changes_turn():
    state = GameState()

    updated, error = apply_wall_click(state, 3, 3, "H")

    assert error is None
    assert updated.walls == frozenset({("H", 3, 3)})
    assert updated.walls_left == (9, 10)
    assert updated.turn == 1
    assert state.walls == frozenset()


def test_illegal_wall_click_preserves_state_and_returns_engine_reason():
    state = GameState(walls=frozenset({("H", 3, 3)}))

    updated, error = apply_wall_click(state, 3, 4, "H")

    assert updated is state
    assert error == "wall overlaps an existing wall"


def test_zero_wall_preview_is_hidden_and_click_reports_engine_reason():
    state = GameState(walls_left=(0, 10))
    assert wall_preview_info(state, 3, 3, "H") is None

    updated, error = apply_wall_click(state, 3, 3, "H")

    assert updated is state
    assert error == "no walls left"


def test_headless_human_game_can_use_walls_and_finish_with_input_blocked():
    state, error = apply_wall_click(GameState(), 3, 3, "H")
    assert error is None
    state, error = apply_wall_click(state, 5, 5, "V")
    assert error is None

    player_paths = (
        [(8, col) for col in (3, 2, 1, 0)] + [(row, 0) for row in range(7, -1, -1)],
        [(0, col) for col in range(5, 9)] + [(row, 8) for row in range(1, 9)],
    )
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_lg)
    for player0_target, player1_target in zip(*player_paths):
        state = apply_pawn_click(state, square_center(*player0_target, origin), origin)
        if state.is_terminal():
            break
        state = apply_pawn_click(state, square_center(*player1_target, origin), origin)

    assert state.winner() == 0
    assert apply_pawn_click(state, square_center(0, 1, origin), origin) is state
    assert apply_wall_click(state, 3, 4, "H") == (state, None)


def test_r_and_right_click_both_toggle_wall_orientation_headlessly(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    from ui import app

    theme = DEFAULT_THEME
    margin = theme.space_lg
    origin = (margin, margin + status_panel_height(theme))
    stride = theme.cell_size + theme.wall_thickness
    hover = (
        origin[0] + 3 * stride + theme.cell_size // 2,
        origin[1] + 3 * stride + theme.cell_size + theme.wall_thickness // 2,
    )
    events = [
        menu_click("hvh"),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": hover}),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_r}),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"button": pygame.BUTTON_RIGHT, "pos": hover}
        ),
        pygame.event.Event(pygame.QUIT),
    ]
    orientations = []
    real_draw_board = app.draw_board

    def record_preview(*args, **kwargs):
        preview = args[4] if len(args) > 4 else kwargs.get("preview")
        if preview is not None:
            orientations.append(preview[0][3])
        return real_draw_board(*args, **kwargs)

    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_board", record_preview)

    app.run()

    assert orientations == ["H", "V", "H", "H"]
    assert not pygame.get_init()


def test_headless_illegal_wall_click_shows_reason_until_hover_changes(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    from ui import app

    theme = DEFAULT_THEME
    margin = theme.space_lg
    origin = (margin, margin + status_panel_height(theme))
    stride = theme.cell_size + theme.wall_thickness
    first_anchor = theme.cell_size + theme.wall_thickness // 2

    def anchor_position(row, col):
        return (
            origin[0] + first_anchor + col * stride,
            origin[1] + first_anchor + row * stride,
        )

    first_wall = anchor_position(3, 3)
    overlapping_wall = anchor_position(3, 4)
    next_anchor = anchor_position(3, 5)
    events = [
        menu_click("hvh"),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": first_wall}),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"button": pygame.BUTTON_LEFT, "pos": first_wall}
        ),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": overlapping_wall}),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": pygame.BUTTON_LEFT, "pos": overlapping_wall},
        ),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": next_anchor}),
        pygame.event.Event(pygame.QUIT),
    ]
    messages = []
    real_draw_status = app.draw_status

    def record_status(*args, **kwargs):
        messages.append(args[2] if len(args) > 2 else kwargs.get("error_message"))
        return real_draw_status(*args, **kwargs)

    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_status", record_status)

    app.run()

    assert "wall overlaps an existing wall" in messages
    assert messages[-1] is None
    assert not pygame.get_init()
