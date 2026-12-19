"""Pygame application entry point.

Wall orientation resets to horizontal after a successful placement. Illegal-wall
feedback clears when the hover target changes, the orientation changes, or an
action succeeds.
"""
from typing import Optional, Tuple

import pygame

from game import GameState
from game.moves import Orientation
from .board import (
    ClickTarget,
    board_pixel_size,
    classify_click,
    draw_board,
    draw_status,
    pixel_to_square,
    status_panel_height,
    toggle_orientation,
    wall_preview_info,
)
from .menu import (
    MenuPage,
    build_menu_layout,
    button_at,
    draw_buttons,
    draw_menu,
    game_action_buttons,
)
from .theme import DEFAULT_THEME, Theme


def apply_wall_click(
    state: GameState,
    row: int,
    col: int,
    orientation: Orientation,
) -> Tuple[GameState, Optional[str]]:
    if state.is_terminal():
        return state, None

    move = ("W", row, col, orientation)
    if state.is_legal(move):
        return state.apply(move), None

    reason = state.wall_rejection_reason(orientation, row, col)
    if reason is None:
        raise RuntimeError("engine rejected a wall without providing a rejection reason")
    return state, reason


def apply_pawn_click(
    state: GameState,
    position: tuple[int, int],
    origin: tuple[int, int],
    theme: Theme = DEFAULT_THEME,
) -> GameState:
    square = pixel_to_square(position, origin, theme)
    if square is None:
        return state
    move = ("M", square[0], square[1])
    if state.is_legal(move):
        return state.apply(move)
    return state


def run() -> None:
    theme = DEFAULT_THEME
    try:
        pygame.init()
        margin = theme.space_lg
        board_size = board_pixel_size(theme)
        hud_height = status_panel_height(theme)
        origin = (margin, margin + hud_height)
        screen = pygame.display.set_mode(
            (board_size + margin * 2, board_size + margin * 2 + hud_height)
        )
        pygame.display.set_caption("Quoridor")
        clock = pygame.time.Clock()
        state = GameState()
        orientation: Orientation = "H"
        screen_page = "menu"
        menu_page: MenuPage = "main"
        menu_message: Optional[str] = None
        mouse_position = pygame.mouse.get_pos()
        hovered_target: Optional[ClickTarget] = classify_click(mouse_position, origin, theme)
        error_message: Optional[str] = None
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif screen_page == "menu":
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                        layout = build_menu_layout(
                            screen.get_size(), menu_page, theme, menu_message
                        )
                        action = button_at(event.pos, layout.buttons)
                        if action == "hvh":
                            state = GameState()
                            orientation = "H"
                            error_message = None
                            screen_page = "game"
                        elif action == "hvc":
                            menu_page = "difficulty"
                            menu_message = "Computer options are coming soon."
                        elif action == "back":
                            menu_page = "main"
                            menu_message = None
                        elif action == "quit":
                            running = False
                    continue
                elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == pygame.BUTTON_LEFT
                ):
                    mouse_position = event.pos
                    action = button_at(
                        event.pos, game_action_buttons(screen.get_width(), theme)
                    )
                    if action == "new_game":
                        state = GameState()
                        orientation = "H"
                        error_message = None
                        hovered_target = None
                        continue
                    if action == "menu":
                        screen_page = "menu"
                        menu_page = "main"
                        menu_message = None
                        hovered_target = None
                        error_message = None
                        continue
                    if state.is_terminal():
                        continue

                    next_target = classify_click(mouse_position, origin, theme)
                    if next_target != hovered_target:
                        error_message = None
                    hovered_target = next_target
                    if hovered_target is None:
                        continue
                    kind, row, col = hovered_target
                    if kind == "pawn":
                        next_state = apply_pawn_click(state, mouse_position, origin, theme)
                        if next_state is not state:
                            state = next_state
                            error_message = None
                    else:
                        next_state, error_message = apply_wall_click(
                            state, row, col, orientation
                        )
                        if next_state is not state:
                            state = next_state
                            orientation = "H"
                            error_message = None
                    continue
                elif state.is_terminal():
                    continue
                elif event.type == pygame.MOUSEMOTION:
                    mouse_position = event.pos
                    next_target = classify_click(mouse_position, origin, theme)
                    if next_target != hovered_target:
                        error_message = None
                    hovered_target = next_target
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    orientation = toggle_orientation(orientation)
                    error_message = None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_RIGHT:
                    mouse_position = event.pos
                    next_target = classify_click(mouse_position, origin, theme)
                    if next_target != hovered_target:
                        error_message = None
                    hovered_target = next_target
                    orientation = toggle_orientation(orientation)
                    error_message = None

            screen.fill(theme.background)
            if screen_page == "menu":
                layout = build_menu_layout(screen.get_size(), menu_page, theme, menu_message)
                draw_menu(screen, layout, theme)
            else:
                preview = None
                if hovered_target is not None and hovered_target[0] == "wall":
                    preview = wall_preview_info(
                        state, hovered_target[1], hovered_target[2], orientation
                    )
                draw_status(screen, state, error_message, (margin, margin), theme)
                draw_buttons(
                    screen,
                    game_action_buttons(screen.get_width(), theme),
                    theme,
                )
                draw_board(screen, state, origin, theme, preview)
            pygame.display.flip()
            clock.tick(theme.frame_rate)
    finally:
        pygame.quit()


if __name__ == "__main__":
    run()
