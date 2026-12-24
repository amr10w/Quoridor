"""Pygame application entry point for Quoridor."""
from concurrent.futures import Future
from dataclasses import dataclass, field
import subprocess
import sys
import time
from typing import Dict, List, Optional, Tuple

import pygame

from ai import create_player
from ai.base import Player
from game import BOARD_SIZE, GameState
from game.moves import Move, Orientation, is_wall_move
from .ai_worker import AIWorker
from .board import (
    ClickTarget,
    board_pixel_size,
    classify_click,
    draw_board,
    pixel_to_square,
    toggle_orientation,
    wall_preview_info,
)
from .menu import (
    build_menu_layout,
    button_at,
    draw_menu,
    draw_sidebar,
    format_move_history,
    game_sidebar_layout,
    game_window_size,
    move_history_max_scroll,
)
from .theme import DEFAULT_THEME, Theme

WallId = Tuple[Orientation, int, int]
MatchSnapshot = Tuple[GameState, Optional[WallId], Tuple[Tuple[WallId, int], ...]]


@dataclass
class Match:
    """Mutable UI session state wrapping an immutable `GameState`, undo/redo history, and metadata."""

    state: GameState = field(default_factory=GameState)
    undo_stack: List[MatchSnapshot] = field(default_factory=list)
    redo_stack: List[Tuple[MatchSnapshot, str]] = field(default_factory=list)
    move_history: List[str] = field(default_factory=list)
    last_wall: Optional[WallId] = None
    wall_owners: Dict[WallId, int] = field(default_factory=dict)
    resigned_by: Optional[int] = None

    @property
    def is_over(self) -> bool:
        """True if either player resigned or reached their goal row."""
        return self.resigned_by is not None or self.state.is_terminal()

    @property
    def winner(self) -> Optional[int]:
        """Return the winning player index (0 or 1), or None while the match is active."""
        if self.resigned_by is not None:
            return 1 - self.resigned_by
        return self.state.winner()


def _square_notation(row: int, col: int) -> str:
    return f"{chr(ord('a') + col)}{BOARD_SIZE - row}"


def move_notation(player: int, move: Move) -> str:
    """Format a move into human-readable algebraic notation for the sidebar log."""
    if is_wall_move(move):
        orientation = move[3].lower()
        return f"P{player + 1}: placed wall {_square_notation(move[1], move[2])}{orientation}"
    return f"P{player + 1}: moved to {_square_notation(move[1], move[2])}"


def apply_wall_click(
    state: GameState,
    row: int,
    col: int,
    orientation: Orientation,
) -> Tuple[GameState, Optional[str]]:
    """Attempt to place a wall at `(row, col, orientation)`; return `(next_state, error)`."""
    if state.is_terminal():
        return state, None

    reason = state.wall_rejection_reason(orientation, row, col)
    if reason is None:
        return state.apply(("W", row, col, orientation), validate=False), None
    return state, reason


def apply_pawn_click(
    state: GameState,
    position: tuple[int, int],
    origin: tuple[int, int],
    theme: Theme = DEFAULT_THEME,
) -> GameState:
    """Apply a pawn move if `position` lands on a legal destination square."""
    square = pixel_to_square(position, origin, theme)
    if square is None:
        return state
    move = ("M", square[0], square[1])
    if state.is_legal(move):
        return state.apply(move)
    return state


def apply_match_move(match: Match, move: Move) -> Tuple[bool, Optional[str]]:
    """Validate and apply `move` to `match`, recording undo snapshot and move log."""
    if match.is_over:
        return False, None

    player = match.state.turn
    if is_wall_move(move):
        next_state, error = apply_wall_click(
            match.state,
            move[1],
            move[2],
            move[3],
        )
        if next_state is match.state:
            return False, error
    else:
        if not match.state.is_legal(move):
            return False, "That pawn move is not legal."
        next_state = match.state.apply(move)

    match.undo_stack.append(
        (match.state.copy(), match.last_wall, tuple(match.wall_owners.items()))
    )
    match.redo_stack.clear()
    match.move_history.append(move_notation(player, move))
    match.state = next_state
    if is_wall_move(move):
        match.last_wall = (move[3], move[1], move[2])
        match.wall_owners[match.last_wall] = player
    return True, None


def undo_match_move(match: Match) -> bool:
    """Revert the most recent move in `match` and record it for redo; return False if unavailable."""
    if match.resigned_by is not None or not match.undo_stack:
        return False
    current_snapshot: MatchSnapshot = (
        match.state.copy(),
        match.last_wall,
        tuple(match.wall_owners.items()),
    )
    notation = match.move_history.pop()
    match.redo_stack.append((current_snapshot, notation))
    match.state, match.last_wall, owners = match.undo_stack.pop()
    match.wall_owners = dict(owners)
    return True


def redo_match_move(match: Match) -> bool:
    """Reapply the most recently undone move in `match`; return False if unavailable."""
    if match.resigned_by is not None or not match.redo_stack:
        return False
    match.undo_stack.append(
        (match.state.copy(), match.last_wall, tuple(match.wall_owners.items()))
    )
    snapshot, notation = match.redo_stack.pop()
    match.state, match.last_wall, owners = snapshot
    match.wall_owners = dict(owners)
    match.move_history.append(notation)
    return True


def resign_match(match: Match) -> bool:
    """Mark the active player as having resigned; return False if already over."""
    if match.is_over:
        return False
    match.resigned_by = match.state.turn
    return True


def _board_origin(screen_size: Tuple[int, int], theme: Theme) -> Tuple[int, int]:
    return (
        theme.layout_margin + theme.board_frame_padding,
        (screen_size[1] - board_pixel_size(theme)) // 2,
    )


def _point_in_rect(position: Tuple[int, int], rect: Tuple[int, int, int, int]) -> bool:
    x, y = position
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def copy_text_to_clipboard(text: str) -> bool:
    """Copy plain text to the system clipboard, returning True on success."""
    if not text:
        return False
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        pygame.scrap.put(pygame.SCRAP_TEXT, text.encode("utf-8"))
        return True
    except pygame.error:
        pass

    if sys.platform == "win32":
        try:
            subprocess.run(
                ["clip"],
                input=text.encode("utf-16-le"),
                check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return True
        except (OSError, subprocess.SubprocessError):
            pass

    return False


def run() -> None:
    theme = DEFAULT_THEME
    ai_worker = AIWorker()
    try:
        pygame.init()
        screen = pygame.display.set_mode(game_window_size(theme))
        pygame.display.set_caption("Quoridor")
        clock = pygame.time.Clock()
        match = Match()
        orientation: Orientation = "H"
        screen_page = "menu"
        error_message: Optional[str] = None
        mouse_position = pygame.mouse.get_pos()
        menu_hover_key: Optional[str] = None
        hovered_target: Optional[ClickTarget] = None
        ai_player: Optional[Player] = None
        ai_turn = 1
        computer_first = False
        ai_future: Optional[Future[Move]] = None
        history_scroll = 0
        history_copied_until = 0.0
        running = True

        def _make_sidebar() -> object:
            return game_sidebar_layout(
                screen.get_size(),
                theme,
                undo_enabled=(
                    bool(match.undo_stack)
                    and match.resigned_by is None
                    and ai_future is None
                    and not (
                        ai_player is not None
                        and match.state.turn == ai_turn
                    )
                ),
                match_over=match.is_over,
                copy_enabled=bool(match.move_history),
            )

        def _copy_history() -> None:
            nonlocal error_message, history_copied_until
            text = format_move_history(tuple(match.move_history))
            if not text:
                return
            if copy_text_to_clipboard(text):
                history_copied_until = time.monotonic() + 1.5
                error_message = None
            else:
                error_message = "Could not copy move history."

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif screen_page == "menu":
                    layout = build_menu_layout(
                        screen.get_size(),
                        theme=theme,
                        computer_first=computer_first,
                    )
                    if event.type == pygame.MOUSEMOTION:
                        mouse_position = event.pos
                        menu_hover_key = button_at(mouse_position, layout.buttons)
                    elif (
                        event.type == pygame.MOUSEBUTTONDOWN
                        and event.button == pygame.BUTTON_LEFT
                    ):
                        action = button_at(event.pos, layout.buttons)
                        if action == "toggle_first":
                            computer_first = not computer_first
                        elif action == "hvh":
                            match = Match()
                            orientation = "H"
                            error_message = None
                            hovered_target = None
                            menu_hover_key = None
                            ai_player = None
                            ai_turn = 1
                            ai_future = None
                            history_scroll = 0
                            history_copied_until = 0.0
                            screen_page = "game"
                            pygame.display.set_caption("Quoridor — Human vs Human")
                        elif action in {"hvc_easy", "hvc_medium", "hvc_hard"}:
                            level = action.removeprefix("hvc_")
                            match = Match()
                            orientation = "H"
                            error_message = None
                            hovered_target = None
                            menu_hover_key = None
                            ai_player = create_player(level)
                            ai_turn = 0 if computer_first else 1
                            ai_future = None
                            history_scroll = 0
                            history_copied_until = 0.0
                            screen_page = "game"
                            pygame.display.set_caption(
                                f"Quoridor — Human vs Computer ({ai_player.name})"
                            )
                        elif action == "quit":
                            running = False
                    continue
                elif event.type == pygame.MOUSEWHEEL:
                    sidebar = _make_sidebar()
                    if _point_in_rect(mouse_position, sidebar.history):
                        max_scroll = move_history_max_scroll(
                            sidebar, tuple(match.move_history), theme
                        )
                        history_scroll = max(
                            0,
                            min(history_scroll + event.y, max_scroll),
                        )
                elif event.type == pygame.MOUSEMOTION:
                    mouse_position = event.pos
                    next_target = classify_click(
                        mouse_position,
                        _board_origin(screen.get_size(), theme),
                        theme,
                    )
                    if next_target != hovered_target:
                        error_message = None
                    hovered_target = next_target
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    if not match.is_over:
                        orientation = toggle_orientation(orientation)
                        error_message = None
                elif (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_c
                    and (event.mod & pygame.KMOD_CTRL)
                ):
                    _copy_history()
                elif (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_z
                    and (event.mod & pygame.KMOD_CTRL)
                    and not (event.mod & pygame.KMOD_SHIFT)
                ):
                    if (
                        ai_future is None
                        and not (ai_player is not None and match.state.turn == ai_turn)
                        and undo_match_move(match)
                    ):
                        if (
                            ai_player is not None
                            and match.state.turn == ai_turn
                            and match.undo_stack
                        ):
                            undo_match_move(match)
                        error_message = None
                        max_scroll = move_history_max_scroll(
                            _make_sidebar(), tuple(match.move_history), theme
                        )
                        history_scroll = min(history_scroll, max_scroll)
                elif (
                    event.type == pygame.KEYDOWN
                    and (
                        event.key == pygame.K_y
                        or (event.key == pygame.K_z and (event.mod & pygame.KMOD_SHIFT))
                    )
                    and (event.mod & pygame.KMOD_CTRL)
                ):
                    if (
                        ai_future is None
                        and not (ai_player is not None and match.state.turn == ai_turn)
                        and redo_match_move(match)
                    ):
                        if (
                            ai_player is not None
                            and match.state.turn == ai_turn
                            and match.redo_stack
                        ):
                            redo_match_move(match)
                        error_message = None
                        max_scroll = move_history_max_scroll(
                            _make_sidebar(), tuple(match.move_history), theme
                        )
                        history_scroll = min(history_scroll, max_scroll)
                elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == pygame.BUTTON_RIGHT
                ):
                    mouse_position = event.pos
                    hovered_target = classify_click(
                        mouse_position,
                        _board_origin(screen.get_size(), theme),
                        theme,
                    )
                    if not match.is_over:
                        orientation = toggle_orientation(orientation)
                        error_message = None
                elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == pygame.BUTTON_LEFT
                ):
                    mouse_position = event.pos
                    sidebar = _make_sidebar()
                    if (
                        button_at(mouse_position, (sidebar.copy_history_button,))
                        == "copy_history"
                    ):
                        _copy_history()
                        continue
                    action = button_at(mouse_position, sidebar.buttons)
                    if action == "undo":
                        if ai_future is None and undo_match_move(match):
                            # In Human vs Computer, step back past the AI's reply so control returns to the human.
                            if (
                                ai_player is not None
                                and match.state.turn == ai_turn
                                and match.undo_stack
                            ):
                                undo_match_move(match)
                            error_message = None
                            max_scroll = move_history_max_scroll(
                                _make_sidebar(), tuple(match.move_history), theme
                            )
                            history_scroll = min(history_scroll, max_scroll)
                        continue
                    if action == "resign":
                        if resign_match(match):
                            error_message = None
                        ai_future = None
                        continue
                    if action == "restart":
                        match = Match()
                        orientation = "H"
                        error_message = None
                        hovered_target = None
                        ai_future = None
                        history_scroll = 0
                        history_copied_until = 0.0
                        continue
                    if action == "leave":
                        match = Match()
                        orientation = "H"
                        error_message = None
                        hovered_target = None
                        menu_hover_key = None
                        ai_player = None
                        ai_turn = 1
                        ai_future = None
                        history_scroll = 0
                        history_copied_until = 0.0
                        screen_page = "menu"
                        pygame.display.set_caption("Quoridor")
                        continue
                    if match.is_over:
                        continue
                    if ai_player is not None and match.state.turn == ai_turn:
                        continue

                    origin = _board_origin(screen.get_size(), theme)
                    next_target = classify_click(mouse_position, origin, theme)
                    if next_target != hovered_target:
                        error_message = None
                    hovered_target = next_target
                    if hovered_target is None:
                        continue
                    kind, row, col = hovered_target
                    if kind == "pawn":
                        square = pixel_to_square(mouse_position, origin, theme)
                        if square is not None:
                            succeeded, error_message = apply_match_move(
                                match,
                                ("M", square[0], square[1]),
                            )
                            if succeeded:
                                error_message = None
                    else:
                        succeeded, error_message = apply_match_move(
                            match,
                            ("W", row, col, orientation),
                        )
                        if succeeded:
                            orientation = "H"
                            error_message = None

            if (
                running
                and screen_page == "game"
                and ai_player is not None
                and not match.is_over
                and match.state.turn == ai_turn
                and ai_future is None
            ):
                ai_future = ai_worker.submit(ai_player, match.state)

            if ai_future is not None and ai_future.done():
                try:
                    ai_move = ai_future.result()
                    succeeded, ai_error = apply_match_move(match, ai_move)
                    if succeeded:
                        error_message = None
                    elif ai_error is not None:
                        error_message = ai_error
                except Exception as exc:
                    error_message = f"Computer move failed: {exc}"
                finally:
                    ai_future = None

            screen.fill(theme.background)
            if screen_page == "menu":
                layout = build_menu_layout(
                    screen.get_size(),
                    theme=theme,
                    computer_first=computer_first,
                )
                menu_hover_key = button_at(mouse_position, layout.buttons)
                draw_menu(screen, layout, theme, menu_hover_key)
            else:
                origin = _board_origin(screen.get_size(), theme)
                sidebar = _make_sidebar()
                preview = None
                is_ai_turn = ai_player is not None and match.state.turn == ai_turn
                if (
                    not match.is_over
                    and not is_ai_turn
                    and hovered_target is not None
                    and hovered_target[0] == "wall"
                ):
                    preview = wall_preview_info(
                        match.state,
                        hovered_target[1],
                        hovered_target[2],
                        orientation,
                    )
                draw_board(
                    screen,
                    match.state,
                    origin,
                    theme,
                    preview,
                    match.last_wall,
                    None if match.is_over else match.state.turn,
                    wall_owners=match.wall_owners,
                )
                action_hover = button_at(
                    mouse_position,
                    sidebar.buttons + (sidebar.copy_history_button,),
                )
                draw_sidebar(
                    screen,
                    sidebar,
                    match.state,
                    tuple(match.move_history),
                    error_message,
                    match.resigned_by,
                    action_hover,
                    theme,
                    history_scroll=history_scroll,
                    copy_feedback=time.monotonic() < history_copied_until,
                )
            pygame.display.flip()
            clock.tick(theme.frame_rate)
    finally:
        ai_worker.close()
        pygame.quit()


if __name__ == "__main__":
    run()
