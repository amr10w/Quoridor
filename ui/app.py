"""Pygame application entry point."""
import pygame

from game import GameState
from .board import board_pixel_size, draw_board, pixel_to_square
from .theme import DEFAULT_THEME, Theme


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
        window_size = board_size + margin * 2
        origin = (margin, margin)
        screen = pygame.display.set_mode((window_size, window_size))
        pygame.display.set_caption("Quoridor")
        clock = pygame.time.Clock()
        state = GameState()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    state = apply_pawn_click(state, event.pos, origin, theme)

            screen.fill(theme.background)
            draw_board(screen, state, origin, theme)
            pygame.display.flip()
            clock.tick(theme.frame_rate)
    finally:
        pygame.quit()


if __name__ == "__main__":
    run()
