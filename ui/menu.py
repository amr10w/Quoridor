"""Menu, sidebar layout, and sidebar drawing helpers."""
from dataclasses import dataclass
from typing import Literal, Optional, Tuple

import pygame

from game import GameState
from .board import board_pixel_size
from .theme import DEFAULT_THEME, Theme

Rect = Tuple[int, int, int, int]
MenuPage = Literal["main"]


@dataclass(frozen=True)
class MenuButton:
    key: str
    label: str
    rect: Rect
    enabled: bool = True
    is_toggle: bool = False
    toggle_on: bool = False


@dataclass(frozen=True)
class MenuLayout:
    title: str
    title_y: int
    message: Optional[str]
    message_y: int
    buttons: Tuple[MenuButton, ...]


@dataclass(frozen=True)
class SidebarLayout:
    bounds: Rect
    player1: Rect
    vs_badge: Rect
    player2: Rect
    status: Rect
    buttons: Tuple[MenuButton, ...]
    controls: Rect
    history: Rect
    copy_history_button: MenuButton


def game_window_size(theme: Theme = DEFAULT_THEME) -> Tuple[int, int]:
    frame_size = board_pixel_size(theme) + theme.board_frame_padding * 2
    board_block_height = (
        frame_size
        + theme.direction_label_height * 2
        + theme.direction_label_gap * 2
    )
    return (
        theme.layout_margin * 2
        + frame_size
        + theme.layout_gap
        + theme.sidebar_width,
        theme.layout_margin * 2 + board_block_height,
    )


def build_menu_layout(
    screen_size: Tuple[int, int],
    page: MenuPage = "main",
    theme: Theme = DEFAULT_THEME,
    message: Optional[str] = None,
    computer_first: bool = False,
) -> MenuLayout:
    if page != "main":
        raise ValueError(f"unknown menu page: {page}")

    entries = (
        ("hvh", "Human vs Human", False, False),
        ("hvc_easy", "Human vs Computer - Easy", False, False),
        ("hvc_medium", "Human vs Computer - Medium", False, False),
        ("hvc_hard", "Human vs Computer - Hard", False, False),
        ("toggle_first", "Computer starts first", True, computer_first),
        ("quit", "Quit", False, False),
    )
    width, height = screen_size
    button_width = min(theme.menu_button_width, width - theme.space_lg * 2)
    content_height = (
        theme.font_title
        + theme.space_md
        + len(entries) * theme.menu_button_height
        + (len(entries) - 1) * theme.menu_button_gap
        + theme.space_md
        + (theme.font_body if message else 0)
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
            is_toggle=is_toggle,
            toggle_on=toggle_on,
        )
        for index, (key, label, is_toggle, toggle_on) in enumerate(entries)
    )
    message_y = button_y + len(entries) * (
        theme.menu_button_height + theme.menu_button_gap
    )
    return MenuLayout("Quoridor", title_y, message, message_y, buttons)


def button_at(position: Tuple[int, int], buttons: Tuple[MenuButton, ...]) -> Optional[str]:
    x, y = position
    for button in buttons:
        left, top, width, height = button.rect
        if button.enabled and left <= x < left + width and top <= y < top + height:
            return button.key
    return None


def game_sidebar_layout(
    screen_size: Tuple[int, int],
    theme: Theme = DEFAULT_THEME,
    undo_enabled: bool = False,
    match_over: bool = False,
    copy_enabled: bool = False,
) -> SidebarLayout:
    screen_width, screen_height = screen_size
    frame_size = board_pixel_size(theme) + theme.board_frame_padding * 2
    x = theme.layout_margin + frame_size + theme.layout_gap
    width = min(theme.sidebar_width, screen_width - x - theme.layout_margin)
    y = theme.layout_margin
    padding = theme.sidebar_padding
    inner_x = x + padding
    inner_width = width - padding * 2

    card_gap = theme.space_sm
    badge_width = theme.space_lg
    player_width = (inner_width - badge_width - card_gap * 2) // 2
    player1 = (inner_x, y, player_width, theme.sidebar_player_card_height)
    vs_badge = (
        inner_x + player_width + card_gap,
        y + (theme.sidebar_player_card_height - theme.space_lg) // 2,
        badge_width,
        theme.space_lg,
    )
    player2 = (
        vs_badge[0] + badge_width + card_gap,
        y,
        player_width,
        theme.sidebar_player_card_height,
    )

    y = player1[1] + player1[3] + theme.sidebar_gap
    status = (x, y, width, theme.sidebar_status_height)
    y = status[1] + status[3] + theme.sidebar_gap

    action_gap = theme.sidebar_action_gap
    action_width = (inner_width - action_gap) // 2
    action_height = theme.sidebar_action_height
    buttons = (
        MenuButton(
            "undo",
            "Undo",
            (inner_x, y, action_width, action_height),
            undo_enabled,
        ),
        MenuButton(
            "resign",
            "Resign",
            (inner_x + action_width + action_gap, y, action_width, action_height),
            not match_over,
        ),
        MenuButton(
            "restart",
            "Restart",
            (inner_x, y + action_height + action_gap, action_width, action_height),
        ),
        MenuButton(
            "leave",
            "Leave",
            (
                inner_x + action_width + action_gap,
                y + action_height + action_gap,
                action_width,
                action_height,
            ),
        ),
    )
    actions_bottom = y + action_height * 2 + action_gap
    controls_y = actions_bottom + theme.sidebar_gap
    controls = (x, controls_y, width, theme.sidebar_controls_height)
    history_y = controls[1] + controls[3] + theme.sidebar_gap
    history = (
        x,
        history_y,
        width,
        max(0, screen_height - theme.layout_margin - history_y),
    )
    copy_width = 64
    copy_height = theme.space_lg
    copy_button = MenuButton(
        "copy_history",
        "Copy",
        (
            history[0] + history[2] - padding - copy_width,
            history[1] + padding - theme.space_xs,
            copy_width,
            copy_height,
        ),
        enabled=copy_enabled,
    )
    return SidebarLayout(
        (x, theme.layout_margin, width, screen_height - theme.layout_margin * 2),
        player1,
        vs_badge,
        player2,
        status,
        buttons,
        controls,
        history,
        copy_button,
    )


def _draw_panel(
    surface: pygame.Surface,
    rect: Rect,
    theme: Theme,
    border_color: Optional[Tuple[int, int, int]] = None,
    border_width: Optional[int] = None,
) -> None:
    pygame.draw.rect(
        surface,
        theme.surface,
        rect,
        border_radius=theme.panel_corner_radius,
    )
    pygame.draw.rect(
        surface,
        border_color or theme.border,
        rect,
        width=border_width or theme.outline_width,
        border_radius=theme.panel_corner_radius,
    )


def draw_buttons(
    surface: pygame.Surface,
    buttons: Tuple[MenuButton, ...],
    theme: Theme = DEFAULT_THEME,
    hovered_key: Optional[str] = None,
    font_size: Optional[int] = None,
) -> None:
    font = pygame.font.Font(None, font_size or theme.font_button)
    for button in buttons:
        if not button.enabled:
            fill = theme.background
            text_color = theme.text_muted
        elif button.key == hovered_key:
            fill = theme.surface_hover
            text_color = theme.text_primary
        else:
            fill = theme.surface
            text_color = theme.text_primary
        pygame.draw.rect(
            surface,
            fill,
            button.rect,
            border_radius=theme.ui_corner_radius,
        )
        pygame.draw.rect(
            surface,
            theme.border,
            button.rect,
            width=theme.outline_width,
            border_radius=theme.ui_corner_radius,
        )
        text = font.render(button.label, True, text_color)
        if button.is_toggle:
            track_width = 48
            track_height = 26
            track_x = button.rect[0] + button.rect[2] - theme.space_md - track_width
            track_y = button.rect[1] + (button.rect[3] - track_height) // 2
            track_color = theme.pawn_player0 if button.toggle_on else theme.border
            pygame.draw.rect(
                surface,
                track_color,
                (track_x, track_y, track_width, track_height),
                border_radius=track_height // 2,
            )
            knob_margin = 3
            knob_radius = (track_height - knob_margin * 2) // 2
            knob_x = (
                track_x + track_width - knob_margin - knob_radius
                if button.toggle_on
                else track_x + knob_margin + knob_radius
            )
            knob_y = track_y + track_height // 2
            pygame.draw.circle(surface, theme.text_primary, (knob_x, knob_y), knob_radius)
            surface.blit(
                text,
                (
                    button.rect[0] + theme.space_md,
                    button.rect[1] + (button.rect[3] - text.get_height()) // 2,
                ),
            )
        else:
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
    hovered_key: Optional[str] = None,
) -> None:
    title_font = pygame.font.Font(None, theme.font_title)
    title = title_font.render(layout.title, True, theme.text_primary)
    surface.blit(
        title,
        ((surface.get_width() - title.get_width()) // 2, layout.title_y),
    )
    draw_buttons(surface, layout.buttons, theme, hovered_key, theme.font_body)
    if layout.message:
        message_font = pygame.font.Font(None, theme.font_small)
        message = message_font.render(layout.message, True, theme.text_muted)
        surface.blit(
            message,
            ((surface.get_width() - message.get_width()) // 2, layout.message_y),
        )


def _wrap_text(text: str, font: pygame.font.Font, width: int) -> Tuple[str, ...]:
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return tuple(lines)


def _draw_player_card(
    surface: pygame.Surface,
    rect: Rect,
    player: int,
    state: GameState,
    active: bool,
    theme: Theme,
) -> None:
    accent = theme.pawn_player0 if player == 0 else theme.pawn_player1
    _draw_panel(
        surface,
        rect,
        theme,
        accent if active else theme.border,
        theme.board_frame_width if active else theme.outline_width,
    )
    icon_center = (rect[0] + theme.sidebar_padding, rect[1] + theme.space_md)
    icon_radius = theme.sidebar_pawn_radius
    pygame.draw.circle(surface, accent, icon_center, icon_radius)
    gloss_size = icon_radius * 2
    gloss = pygame.Surface((gloss_size, gloss_size), pygame.SRCALPHA)
    gloss_center = (
        icon_radius + theme.sidebar_pawn_gloss_offset[0],
        icon_radius + theme.sidebar_pawn_gloss_offset[1],
    )
    pygame.draw.circle(
        gloss,
        (*theme.pawn_gloss, theme.pawn_gloss_alpha),
        gloss_center,
        theme.space_xs,
    )
    pygame.draw.circle(
        gloss,
        (*theme.pawn_gloss, theme.pawn_gloss_core_alpha),
        gloss_center,
        theme.space_xs // 2,
    )
    surface.blit(gloss, (icon_center[0] - icon_radius, icon_center[1] - icon_radius))
    font = pygame.font.Font(None, theme.font_player)
    name = font.render(f"Player {player + 1}", True, theme.text_primary)
    surface.blit(name, (rect[0] + theme.sidebar_padding * 2, rect[1] + theme.space_sm))
    small_font = pygame.font.Font(None, theme.font_small)
    walls = small_font.render(
        f"Walls: {state.walls_left[player]}",
        True,
        theme.text_muted,
    )
    surface.blit(
        walls,
        (rect[0] + theme.sidebar_padding * 2, rect[1] + theme.space_md * 2),
    )


def format_move_history(move_history: Tuple[str, ...]) -> str:
    return "\n".join(
        f"{index + 1}. {entry}" for index, entry in enumerate(move_history)
    )


def _history_metrics(
    layout: SidebarLayout,
    theme: Theme,
) -> Tuple[int, int, int, int]:
    label_font = pygame.font.Font(None, theme.font_small)
    move_font = pygame.font.Font(None, theme.font_move)
    header_height = max(label_font.get_height(), layout.copy_history_button.rect[3])
    content_y = layout.history[1] + theme.sidebar_padding + header_height + theme.space_sm
    available_height = (
        layout.history[1] + layout.history[3] - theme.sidebar_padding - content_y
    )
    line_step = move_font.get_linesize() + theme.move_history_line_gap
    visible_count = max(
        0,
        (available_height + theme.move_history_line_gap) // line_step,
    )
    return content_y, available_height, line_step, visible_count


def move_history_max_scroll(
    layout: SidebarLayout,
    move_history: Tuple[str, ...],
    theme: Theme = DEFAULT_THEME,
) -> int:
    _, _, _, visible_count = _history_metrics(layout, theme)
    return max(0, len(move_history) - visible_count)


def draw_sidebar(
    surface: pygame.Surface,
    layout: SidebarLayout,
    state: GameState,
    move_history: Tuple[str, ...],
    error_message: Optional[str],
    resigned_by: Optional[int],
    hovered_key: Optional[str],
    theme: Theme = DEFAULT_THEME,
    history_scroll: int = 0,
    copy_feedback: bool = False,
) -> None:
    winner = 1 - resigned_by if resigned_by is not None else state.winner()
    match_over = winner is not None
    active_player = state.turn if not match_over else None
    _draw_player_card(
        surface,
        layout.player1,
        0,
        state,
        active_player == 0,
        theme,
    )
    _draw_panel(surface, layout.vs_badge, theme)
    vs_font = pygame.font.Font(None, theme.font_small)
    vs_text = vs_font.render("VS", True, theme.text_muted)
    surface.blit(
        vs_text,
        (
            layout.vs_badge[0] + (layout.vs_badge[2] - vs_text.get_width()) // 2,
            layout.vs_badge[1] + (layout.vs_badge[3] - vs_text.get_height()) // 2,
        ),
    )
    _draw_player_card(
        surface,
        layout.player2,
        1,
        state,
        active_player == 1,
        theme,
    )

    _draw_panel(surface, layout.status, theme)
    label_font = pygame.font.Font(None, theme.font_small)
    status_font = pygame.font.Font(None, theme.font_status)
    label = label_font.render("MATCH STATUS", True, theme.text_muted)
    content_x = layout.status[0] + theme.sidebar_padding
    content_width = layout.status[2] - theme.sidebar_padding * 2
    if resigned_by is not None:
        status_lines = (
            (f"Player {resigned_by + 1} resigned", theme.text_primary),
            (f"Player {winner + 1} wins!", theme.text_success),
        )
    elif winner is not None:
        status_lines = ((f"Player {winner + 1} wins!", theme.text_success),)
    else:
        status_lines = ((f"Player {state.turn + 1}'s turn", theme.text_primary),)
    rendered_status = [
        status_font.render(line, True, color)
        for text, color in status_lines
        for line in _wrap_text(text, status_font, content_width)
    ]
    label_gap = theme.space_xs
    status_y = layout.status[1]
    if error_message and not match_over:
        label_y = status_y + theme.sidebar_padding
        surface.blit(label, (content_x, label_y))
        content_y = label_y + label.get_height() + label_gap
        for rendered in rendered_status:
            surface.blit(rendered, (content_x, content_y))
            content_y += rendered.get_height()
        error_font = pygame.font.Font(None, theme.font_small)
        error_lines = _wrap_text(error_message, error_font, content_width)[:2]
        rendered_errors = [
            error_font.render(line, True, theme.text_error) for line in error_lines
        ]
        error_gap = theme.space_xs
        error_height = sum(image.get_height() for image in rendered_errors)
        error_height += error_gap * max(0, len(rendered_errors) - 1)
        error_y = status_y + layout.status[3] - theme.sidebar_padding - error_height
        for rendered in rendered_errors:
            surface.blit(rendered, (content_x, error_y))
            error_y += rendered.get_height() + error_gap
    else:
        content_height = label.get_height() + label_gap
        content_height += sum(image.get_height() for image in rendered_status)
        content_height += label_gap * max(0, len(rendered_status) - 1)
        content_y = status_y + (layout.status[3] - content_height) // 2
        surface.blit(label, (content_x, content_y))
        content_y += label.get_height() + label_gap
        for rendered in rendered_status:
            surface.blit(rendered, (content_x, content_y))
            content_y += rendered.get_height() + label_gap

    draw_buttons(surface, layout.buttons, theme, hovered_key)

    _draw_panel(surface, layout.controls, theme)
    controls_font = pygame.font.Font(None, theme.font_small)
    control_lines = (
        "Click a highlighted square to move",
        "Click a groove to place a wall",
        "Right-click or R: rotate wall",
        "Ctrl+Z: Undo | Ctrl+Y: Redo | Ctrl+C: Copy history",
    )
    controls_padding = theme.sidebar_controls_padding
    controls_y = layout.controls[1] + controls_padding
    for line in control_lines:
        rendered = controls_font.render(line, True, theme.text_muted)
        surface.blit(
            rendered,
            (layout.controls[0] + controls_padding, controls_y),
        )
        controls_y += rendered.get_height()

    _draw_panel(surface, layout.history, theme)
    history_x = layout.history[0] + theme.sidebar_padding
    header_y = layout.history[1] + theme.sidebar_padding
    title = label_font.render("MOVE HISTORY", True, theme.text_muted)
    surface.blit(title, (history_x, header_y))
    copy_btn = layout.copy_history_button
    if copy_feedback:
        copy_btn = MenuButton(
            copy_btn.key,
            "Copied!",
            copy_btn.rect,
            enabled=copy_btn.enabled,
        )
    draw_buttons(surface, (copy_btn,), theme, hovered_key, theme.font_small)

    history_y, available_height, line_step, visible_count = _history_metrics(
        layout, theme
    )
    move_font = pygame.font.Font(None, theme.font_move)
    if not move_history:
        empty = move_font.render("No moves yet", True, theme.text_muted)
        surface.blit(empty, (history_x, history_y))
        return

    max_scroll = max(0, len(move_history) - visible_count)
    scroll = max(0, min(history_scroll, max_scroll))
    end_index = len(move_history) - scroll
    first_index = max(0, end_index - visible_count)
    for index in range(first_index, end_index):
        text = move_font.render(
            f"{index + 1}. {move_history[index]}",
            True,
            theme.text_primary,
        )
        surface.blit(text, (history_x, history_y))
        history_y += line_step

    if max_scroll > 0 and available_height > 0:
        track_width = 6
        track_x = layout.history[0] + layout.history[2] - theme.space_sm - track_width
        track_y, _, _, _ = _history_metrics(layout, theme)
        pygame.draw.rect(
            surface,
            theme.background,
            (track_x, track_y, track_width, available_height),
            border_radius=track_width // 2,
        )
        thumb_ratio = visible_count / len(move_history)
        thumb_height = max(16, int(available_height * thumb_ratio))
        travel = available_height - thumb_height
        scroll_ratio = (max_scroll - scroll) / max_scroll
        thumb_y = track_y + int(travel * scroll_ratio)
        pygame.draw.rect(
            surface,
            theme.border,
            (track_x, thumb_y, track_width, thumb_height),
            border_radius=track_width // 2,
        )
