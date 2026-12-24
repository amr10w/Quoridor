"""Tests for Human vs. Human match controls and app interactions."""
import pygame

from game import GameState
from ui.app import (
    Match,
    apply_match_move,
    apply_pawn_click,
    apply_wall_click,
    move_notation,
    resign_match,
    undo_match_move,
)
from ui.board import board_pixel_size, square_center, wall_preview_info
from ui.menu import build_menu_layout, game_sidebar_layout, game_window_size
from ui.theme import DEFAULT_THEME


def center(rect):
    x, y, width, height = rect
    return x + width // 2, y + height // 2


def click(position):
    return pygame.event.Event(
        pygame.MOUSEBUTTONDOWN,
        {"button": pygame.BUTTON_LEFT, "pos": position},
    )


def menu_click(key):
    layout = build_menu_layout(game_window_size())
    button = next(button for button in layout.buttons if button.key == key)
    return click(center(button.rect))


def test_pawn_click_still_applies_only_engine_legal_moves():
    state = GameState()
    origin = (DEFAULT_THEME.space_lg, DEFAULT_THEME.space_lg)
    updated = apply_pawn_click(state, square_center(7, 4, origin), origin)

    assert updated.pawns[0] == (7, 4)
    assert updated.turn == 1
    assert state.pawns[0] == (8, 4)
    assert apply_pawn_click(state, square_center(0, 0, origin), origin) is state
    assert apply_pawn_click(state, (0, 0), origin) is state


def test_wall_click_uses_engine_legality_and_rejection_reason():
    state = GameState()
    updated, error = apply_wall_click(state, 3, 3, "H")
    assert error is None
    assert updated.walls == frozenset({("H", 3, 3)})
    assert updated.walls_left == (9, 10)
    assert updated.turn == 1
    assert state.walls == frozenset()

    blocked, error = apply_wall_click(updated, 3, 4, "H")
    assert blocked is updated
    assert error == "wall overlaps an existing wall"

    no_walls = GameState(walls_left=(0, 10))
    assert wall_preview_info(no_walls, 3, 3, "H") is None
    assert apply_wall_click(no_walls, 3, 3, "H") == (no_walls, "no walls left")


def test_move_notation_uses_algebraic_coordinates_and_wall_orientation():
    assert move_notation(0, ("M", 7, 4)) == "P1: moved to e2"
    assert move_notation(1, ("W", 1, 3, "H")) == "P2: placed wall d8h"
    assert move_notation(0, ("W", 4, 5, "V")) == "P1: placed wall f5v"


def test_undo_restores_state_history_and_last_wall():
    match = Match()
    initial = match.state.copy()
    assert apply_match_move(match, ("M", 7, 4)) == (True, None)
    after_pawn = match.state.copy()
    assert apply_match_move(match, ("W", 3, 3, "H")) == (True, None)
    assert match.last_wall == ("H", 3, 3)
    assert match.wall_owners == {("H", 3, 3): 1}
    assert match.move_history == ["P1: moved to e2", "P2: placed wall d6h"]

    assert undo_match_move(match)
    assert match.state == after_pawn
    assert match.last_wall is None
    assert match.wall_owners == {}
    assert match.move_history == ["P1: moved to e2"]
    assert undo_match_move(match)
    assert match.state == initial
    assert match.move_history == []
    assert not undo_match_move(match)


def test_undo_can_reopen_a_natural_win_and_resign_blocks_further_play():
    near_goal = Match(state=GameState(pawns=((1, 4), (4, 8))))
    assert apply_match_move(near_goal, ("M", 0, 4)) == (True, None)
    assert near_goal.is_over and near_goal.winner == 0
    assert undo_match_move(near_goal)
    assert not near_goal.is_over
    assert near_goal.state.pawns[0] == (1, 4)

    resigned = Match()
    assert resign_match(resigned)
    assert resigned.is_over and resigned.resigned_by == 0 and resigned.winner == 1
    assert not resign_match(resigned)
    assert apply_match_move(resigned, ("M", 7, 4)) == (False, None)
    assert not undo_match_move(resigned)


def test_headless_human_game_can_place_walls_and_reach_a_goal():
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


def test_headless_app_routes_hvc_move_through_ai_worker(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    from ui import app

    class ImmediateFuture:
        def done(self):
            return True

        def result(self):
            return ("M", 1, 4)

    class ImmediateWorker:
        def __init__(self):
            self.submissions = []

        def submit(self, player, state):
            self.submissions.append((player.name, state.turn))
            return ImmediateFuture()

        def close(self):
            pass

    worker = ImmediateWorker()
    monkeypatch.setattr(app, "AIWorker", lambda: worker)

    theme = DEFAULT_THEME
    width, height = game_window_size(theme)
    origin = (
        theme.layout_margin + theme.board_frame_padding,
        (height - board_pixel_size(theme)) // 2,
    )
    events = [
        menu_click("hvc_easy"),
        click(square_center(7, 4, origin)),
        pygame.event.Event(pygame.QUIT),
    ]
    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])

    app.run()

    assert worker.submissions == [("Greedy", 1)]


def test_headless_app_supports_computer_moving_first(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    from ui import app

    class ImmediateFuture:
        def __init__(self, move):
            self._move = move

        def done(self):
            return True

        def result(self):
            return self._move

    class ImmediateWorker:
        def __init__(self):
            self.submissions = []
            self._moves = iter([("M", 7, 4), ("M", 6, 4)])

        def submit(self, player, state):
            self.submissions.append((player.name, state.turn, state.pawns))
            return ImmediateFuture(next(self._moves))

        def close(self):
            pass

    worker = ImmediateWorker()
    monkeypatch.setattr(app, "AIWorker", lambda: worker)

    theme = DEFAULT_THEME
    width, height = game_window_size(theme)
    origin = (
        theme.layout_margin + theme.board_frame_padding,
        (height - board_pixel_size(theme)) // 2,
    )
    events = [
        menu_click("toggle_first"),
        menu_click("hvc_easy"),
        click(square_center(1, 4, origin)),
        pygame.event.Event(pygame.QUIT),
    ]
    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])

    app.run()

    assert worker.submissions == [
        ("Greedy", 0, ((8, 4), (0, 4))),
        ("Greedy", 0, ((7, 4), (1, 4))),
    ]


def test_headless_app_scrolls_and_copies_move_history(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    from ui import app

    copied = []
    monkeypatch.setattr(app, "copy_text_to_clipboard", lambda text: (copied.append(text), True)[1])

    theme = DEFAULT_THEME
    width, height = game_window_size(theme)
    origin = (
        theme.layout_margin + theme.board_frame_padding,
        (height - board_pixel_size(theme)) // 2,
    )
    sidebar = game_sidebar_layout((width, height), theme, copy_enabled=True)
    history_center = center(sidebar.history)
    copy_center = center(sidebar.copy_history_button.rect)

    # Play enough legal moves back and forth so history overflows the panel.
    events = [menu_click("hvh")]
    p0_seq = [(7, 4), (8, 4)]
    p1_seq = [(1, 4), (0, 4)]
    for i in range(18):
        events.append(click(square_center(*p0_seq[i % 2], origin)))
        events.append(click(square_center(*p1_seq[i % 2], origin)))
    events.extend([
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": history_center}),
        pygame.event.Event(pygame.MOUSEWHEEL, {"x": 0, "y": 5}),
        click(copy_center),
        pygame.event.Event(pygame.QUIT),
    ])

    recorded_scrolls = []
    recorded_feedback = []
    real_draw_sidebar = app.draw_sidebar

    def record_sidebar(*args, **kwargs):
        recorded_scrolls.append(kwargs.get("history_scroll", 0))
        recorded_feedback.append(kwargs.get("copy_feedback", False))
        return real_draw_sidebar(*args, **kwargs)

    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_sidebar", record_sidebar)

    app.run()

    assert max(recorded_scrolls) > 0
    assert any(recorded_feedback)
    assert len(copied) == 1
    lines = copied[0].splitlines()
    assert len(lines) == 36
    assert lines[0] == "1. P1: moved to e2"
    assert lines[1] == "2. P2: moved to e8"


def test_headless_app_routes_board_and_sidebar_actions(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    from ui import app

    theme = DEFAULT_THEME
    width, height = game_window_size(theme)
    origin = (
        theme.layout_margin + theme.board_frame_padding,
        (height - board_pixel_size(theme)) // 2,
    )
    stride = theme.cell_size + theme.wall_thickness
    first_anchor = theme.cell_size + theme.wall_thickness // 2
    groove = (
        origin[0] + 3 * stride + first_anchor,
        origin[1] + 3 * stride + first_anchor,
    )
    next_groove = (
        origin[0] + 5 * stride + first_anchor,
        origin[1] + 3 * stride + first_anchor,
    )
    initial_sidebar = game_sidebar_layout((width, height), undo_enabled=True)
    buttons = {button.key: button for button in initial_sidebar.buttons}
    terminal_sidebar = game_sidebar_layout(
        (width, height), undo_enabled=False, match_over=True
    )
    terminal_buttons = {button.key: button for button in terminal_sidebar.buttons}

    events = [
        menu_click("hvh"),
        click(square_center(7, 4, origin)),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": groove}),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_r}),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": pygame.BUTTON_RIGHT, "pos": groove},
        ),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_r}),
        click(groove),
        click(groove),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": next_groove}),
        click(center(buttons["undo"].rect)),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_r}),
        click(center(buttons["resign"].rect)),
        click(square_center(1, 4, origin)),
        click(center(terminal_buttons["undo"].rect)),
        click(center(terminal_buttons["restart"].rect)),
        click(center(terminal_buttons["leave"].rect)),
        menu_click("hvh"),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": groove}),
        pygame.event.Event(pygame.QUIT),
    ]
    board_frames = []
    sidebar_frames = []
    real_draw_board = app.draw_board
    real_draw_sidebar = app.draw_sidebar

    def record_board(*args, **kwargs):
        state = args[1]
        preview = args[4]
        last_wall = args[5]
        wall_owners = kwargs.get("wall_owners", {})
        board_frames.append(
            (
                state.pawns,
                state.walls,
                None if preview is None else preview[0][3],
                last_wall,
                dict(wall_owners),
            )
        )
        return real_draw_board(*args, **kwargs)

    def record_sidebar(*args, **kwargs):
        sidebar_frames.append((args[2].pawns, args[3], args[4], args[5]))
        return real_draw_sidebar(*args, **kwargs)

    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_board", record_board)
    monkeypatch.setattr(app, "draw_sidebar", record_sidebar)

    app.run()

    assert [frame[2] for frame in board_frames[:6] if frame[2] is not None] == [
        "H",
        "V",
        "H",
        "V",
    ]
    assert any(frame[1] == frozenset({("V", 3, 3)}) for frame in board_frames)
    assert any(frame[3] == ("V", 3, 3) for frame in board_frames)
    assert any(frame[4] == {("V", 3, 3): 1} for frame in board_frames)
    assert any(
        frame[1] == frozenset()
        and frame[0][0] == (7, 4)
        and frame[4] == {}
        for frame in board_frames
    )
    history_after_wall = ("P1: moved to e2", "P2: placed wall d6v")
    error_index = next(
        index
        for index, (_, history, error, _) in enumerate(sidebar_frames)
        if history == history_after_wall and error == "wall crosses an existing wall"
    )
    assert sidebar_frames[error_index + 1][1:3] == (history_after_wall, None)
    resigned_frames = [frame for frame in sidebar_frames if frame[3] == 1]
    assert len(resigned_frames) == 3
    assert all(frame[0] == ((7, 4), (0, 4)) for frame in resigned_frames)
    assert sidebar_frames[-1] == (((8, 4), (0, 4)), (), None, None)
    assert board_frames[-1][1] == frozenset()
    assert board_frames[-1][4] == {}
    assert board_frames[-1][2] == "H"
    assert not pygame.get_init()


def test_headless_app_ctrl_z_ctrl_y_undo_redo_preview_and_captions(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    from ui import app

    theme = DEFAULT_THEME
    width, height = game_window_size(theme)
    origin = (
        theme.layout_margin + theme.board_frame_padding,
        (height - board_pixel_size(theme)) // 2,
    )
    stride = theme.cell_size + theme.wall_thickness
    first_anchor = theme.cell_size + theme.wall_thickness // 2
    groove = (
        origin[0] + 3 * stride + first_anchor,
        origin[1] + 3 * stride + first_anchor,
    )
    sidebar = game_sidebar_layout((width, height), undo_enabled=True)
    buttons = {button.key: button for button in sidebar.buttons}

    events = [
        menu_click("hvh"),
        click(square_center(7, 4, origin)),
        click(square_center(1, 4, origin)),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_z, "mod": pygame.KMOD_CTRL}),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_y, "mod": pygame.KMOD_CTRL}),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_z, "mod": pygame.KMOD_CTRL}),
        pygame.event.Event(
            pygame.KEYDOWN,
            {"key": pygame.K_z, "mod": pygame.KMOD_CTRL | pygame.KMOD_SHIFT},
        ),
        click(center(buttons["resign"].rect)),
        pygame.event.Event(pygame.MOUSEMOTION, {"pos": groove}),
        click(center(buttons["leave"].rect)),
        pygame.event.Event(pygame.QUIT),
    ]

    captions = []
    board_frames = []
    real_set_caption = pygame.display.set_caption
    real_draw_board = app.draw_board

    def record_caption(title, *args, **kwargs):
        captions.append(title)
        return real_set_caption(title, *args, **kwargs)

    def record_board(*args, **kwargs):
        board_frames.append((args[1].pawns, args[4]))
        return real_draw_board(*args, **kwargs)

    monkeypatch.setattr(pygame.display, "set_caption", record_caption)
    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_board", record_board)

    app.run()

    assert captions == ["Quoridor", "Quoridor — Human vs Human", "Quoridor"]
    pawns_seq = [frame[0] for frame in board_frames]
    # Played (7,4) & (1,4), Ctrl+Z -> (7,4)/(0,4), Ctrl+Y -> (7,4)/(1,4), Ctrl+Z -> (7,4)/(0,4), Ctrl+Shift+Z -> (7,4)/(1,4)
    assert ((7, 4), (1, 4)) in pawns_seq
    assert pawns_seq[3] == ((7, 4), (0, 4))
    assert pawns_seq[4] == ((7, 4), (1, 4))
    assert pawns_seq[5] == ((7, 4), (0, 4))
    assert pawns_seq[6] == ((7, 4), (1, 4))
    # Hovering over a groove after resignation must NOT show a wall preview.
    assert board_frames[-1][1] is None


def test_headless_app_hvc_undo_redo_steps_across_ai_turn(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    from ui import app

    class ImmediateFuture:
        def done(self):
            return True

        def result(self):
            return ("M", 1, 4)

    class ImmediateWorker:
        def submit(self, player, state):
            return ImmediateFuture()

        def close(self):
            pass

    theme = DEFAULT_THEME
    width, height = game_window_size(theme)
    origin = (
        theme.layout_margin + theme.board_frame_padding,
        (height - board_pixel_size(theme)) // 2,
    )

    events = [
        menu_click("hvc_easy"),
        click(square_center(7, 4, origin)),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_z, "mod": pygame.KMOD_CTRL}),
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_y, "mod": pygame.KMOD_CTRL}),
        pygame.event.Event(pygame.QUIT),
    ]

    captions = []
    states = []
    real_set_caption = pygame.display.set_caption
    real_draw_board = app.draw_board

    def record_caption(title, *args, **kwargs):
        captions.append(title)
        return real_set_caption(title, *args, **kwargs)

    def record_board(*args, **kwargs):
        states.append((args[1].pawns, args[1].turn))
        return real_draw_board(*args, **kwargs)

    monkeypatch.setattr(app, "AIWorker", ImmediateWorker)
    monkeypatch.setattr(pygame.display, "set_caption", record_caption)
    monkeypatch.setattr(pygame.event, "get", lambda: [events.pop(0)])
    monkeypatch.setattr(app, "draw_board", record_board)

    app.run()

    assert captions == ["Quoridor", "Quoridor — Human vs Computer (Greedy)"]
    # Frame 1: human moved (7,4) and AI immediately replied (1,4) -> back to human turn 0.
    assert states[1] == (((7, 4), (1, 4)), 0)
    # Frame 2: Ctrl+Z undoes BOTH AI reply and human move -> back to start, human turn 0.
    assert states[2] == (((8, 4), (0, 4)), 0)
    # Frame 3: Ctrl+Y redoes BOTH moves -> back to ((7, 4), (1, 4)), human turn 0.
    assert states[3] == (((7, 4), (1, 4)), 0)
