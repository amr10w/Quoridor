"""Pure menu layout and Pygame drawing helpers."""
from dataclasses import dataclass
from typing import Literal, Optional, Tuple

import pygame

from .theme import DEFAULT_THEME, Theme

Rect = Tuple[int, int, int, int]
MenuPage = Literal["main", "difficulty"]


@dataclass(frozen=True)
class MenuButton:
    key: str
    label: str
    rect: Rect
    enabled: bool = True


@dataclass(frozen=True)
class MenuLayout:
    title: str
    title_y: int
    message: Optional[str]
    message_y: int
    buttons: Tuple[MenuButton, ...]


def build_menu_layout(
    screen_size: Tuple[int, int],
    page: MenuPage,
    theme: Theme = DEFAULT_THEME,
    message: Optional[str] = None,
) -> MenuLayout:
    if page == "main":
        title = "Quoridor"
        entries = (
            ("hvh", "Human vs Human", True),
            ("hvc", "Human vs Computer", True),
            ("quit", "Quit", True),
        )
    elif page == "difficulty":
        title = "Choose a difficulty"
        entries = (
            ("easy", "Easy", False),
            ("medium", "Medium", False),
            ("hard", "Hard", False),
            ("back", "Back", True),
        )
    else:
        raise ValueError(f"unknown menu page: {page}")

    width, height = screen_size
    button_width = min(theme.menu_button_width, width - theme.space_lg * 2)
    content_height = (
        theme.font_title
        + theme.space_md
        + len(entries) * theme.menu_button_height
        + (len(entries) - 1) * theme.menu_button_gap
        + theme.space_md
        + theme.font_body
    )
    title_y = max(0, (height - content_height) // 2)
    button_y = title_y + theme.font_title + theme.space_md
    button_x = (width - button_width) // 2
    buttons = tuple(
        MenuButton(
            key=key,
            label=label,
            rect=(
                button_x,
                button_y + index * (theme.menu_button_height + theme.menu_button_gap),
                button_width,
                theme.menu_button_height,
            ),
            enabled=enabled,
        )
        for index, (key, label, enabled) in enumerate(entries)
    )
    message_y = button_y + len(entries) * (
        theme.menu_button_height + theme.menu_button_gap
    )
    return MenuLayout(title, title_y, message, message_y, buttons)


def button_at(position: Tuple[int, int], buttons: Tuple[MenuButton, ...]) -> Optional[str]:
    x, y = position
    for button in buttons:
        left, top, width, height = button.rect
        if button.enabled and left <= x < left + width and top <= y < top + height:
            return button.key
    return None


def game_action_buttons(
    screen_width: int,
    theme: Theme = DEFAULT_THEME,
) -> Tuple[MenuButton, ...]:
    button_width = theme.action_button_width
    button_height = theme.action_button_height
    gap = theme.space_xs
    right = screen_width - theme.space_lg
    top = theme.space_sm
    return (
        MenuButton(
            "menu",
            "Menu",
            (right - button_width * 2 - gap, top, button_width, button_height),
        ),
        MenuButton(
            "new_game",
            "New Game",
            (right - button_width, top, button_width, button_height),
        ),
    )


def draw_buttons(
    surface: pygame.Surface,
    buttons: Tuple[MenuButton, ...],
    theme: Theme = DEFAULT_THEME,
    font_size: Optional[int] = None,
) -> None:
    font = pygame.font.Font(None, font_size or theme.font_body)
    for button in buttons:
        color = theme.surface if button.enabled else theme.background
        text_color = theme.text_primary if button.enabled else theme.text_muted
        pygame.draw.rect(surface, color, button.rect)
        text = font.render(button.label, True, text_color)
        surface.blit(
            text,
            (
                button.rect[0] + (button.rect[2] - text.get_width()) // 2,
                button.rect[1] + (button.rect[3] - text.get_height()) // 2,
            ),
        )


def draw_menu(
    surface: pygame.Surface,
    layout: MenuLayout,
    theme: Theme = DEFAULT_THEME,
) -> None:
    title_font = pygame.font.Font(None, theme.font_title)
    title = title_font.render(layout.title, True, theme.text_primary)
    surface.blit(
        title,
        ((surface.get_width() - title.get_width()) // 2, layout.title_y),
    )
    draw_buttons(surface, layout.buttons, theme)
    if layout.message:
        message_font = pygame.font.Font(None, theme.font_body)
        message = message_font.render(layout.message, True, theme.text_muted)
        surface.blit(
            message,
            ((surface.get_width() - message.get_width()) // 2, layout.message_y),
        )
