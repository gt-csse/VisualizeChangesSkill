"""pygame (SDL) front end for `fall`."""

from __future__ import annotations

import pygame

from .game import FLASH_TIME, HEIGHT, PIECE_LEN, WIDTH, Game, State

CELL = 32
MARGIN = 16
FIELD_W = WIDTH * CELL
FIELD_H = HEIGHT * CELL
# The hold area (left of the field) and the next-piece preview (right of
# the field) are boxes 3 cells wide and as tall as a piece, top-aligned with
# the field so the preview is at the same height the piece will appear at.
BOX_W = 3 * CELL
BOX_H = PIECE_LEN * CELL
HOLD_X = MARGIN
FIELD_X = HOLD_X + BOX_W + MARGIN
PREVIEW_X = FIELD_X + FIELD_W + MARGIN
SCREEN_W = PREVIEW_X + BOX_W + MARGIN
SCREEN_H = FIELD_H + 2 * MARGIN
FPS = 60

BACKGROUND = (24, 24, 32)
FIELD_BG = (8, 8, 12)
GRID_LINE = (32, 32, 44)
FLASH_COLOR = (255, 255, 255)
LABEL_COLOR = (200, 200, 210)
DIM_LABEL_COLOR = (90, 90, 100)
COLORS = [
    (220, 50, 50),  # red
    (50, 180, 70),  # green
    (60, 110, 230),  # blue
    (235, 200, 40),  # yellow
    (170, 70, 200),  # purple
]

KEY_REPEAT_DELAY_MS = 170
KEY_REPEAT_INTERVAL_MS = 50


def draw_block(
    surface: pygame.Surface, x: int, y: int, color, origin_x: int = FIELD_X
) -> None:
    """Draw a block at cell (x, y) of a grid whose left edge is origin_x."""
    rect = pygame.Rect(origin_x + x * CELL, MARGIN + y * CELL, CELL, CELL)
    pygame.draw.rect(surface, color, rect.inflate(-2, -2), border_radius=4)


def dim(color):
    return tuple(v // 3 for v in color)


def draw_side_box(
    surface: pygame.Surface,
    font: pygame.font.Font,
    box_x: int,
    title: str,
    colors: list[int] | None,
    active: bool = True,
) -> None:
    """Draw a piece-sized box at box_x with a title below it. An inactive
    box is drawn dimmed."""
    pygame.draw.rect(surface, FIELD_BG, (box_x, MARGIN, BOX_W, BOX_H))
    for i, c in enumerate(colors or []):
        color = COLORS[c] if active else dim(COLORS[c])
        draw_block(surface, 1, i, color, origin_x=box_x)
    label = font.render(title, True, LABEL_COLOR if active else DIM_LABEL_COLOR)
    surface.blit(
        label, label.get_rect(midtop=(box_x + BOX_W // 2, MARGIN + BOX_H + 8))
    )


def draw(surface: pygame.Surface, game: Game, font: pygame.font.Font) -> None:
    surface.fill(BACKGROUND)
    pygame.draw.rect(surface, FIELD_BG, (FIELD_X, MARGIN, FIELD_W, FIELD_H))
    for x in range(1, WIDTH):
        px = FIELD_X + x * CELL
        pygame.draw.line(surface, GRID_LINE, (px, MARGIN), (px, MARGIN + FIELD_H - 1))
    for y in range(1, HEIGHT):
        py = MARGIN + y * CELL
        pygame.draw.line(surface, GRID_LINE, (FIELD_X, py), (FIELD_X + FIELD_W - 1, py))

    # Matched blocks blink: three on/off cycles over the flash time.
    blink_on = int(game.timer / (FLASH_TIME / 6)) % 2 == 0
    for y in range(HEIGHT):
        for x in range(WIDTH):
            c = game.grid[y][x]
            if c is None:
                continue
            if (x, y) in game.flashing:
                draw_block(surface, x, y, FLASH_COLOR if blink_on else COLORS[c])
            else:
                draw_block(surface, x, y, COLORS[c])

    if game.piece is not None:
        for x, y, c in game.piece.cells():
            draw_block(surface, x, y, COLORS[c])

    draw_side_box(surface, font, HOLD_X, "HOLD", game.held_colors, game.can_hold)
    draw_side_box(surface, font, PREVIEW_X, "NEXT", game.next_colors)

    if game.state is State.GAME_OVER:
        shade = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        surface.blit(shade, (FIELD_X, MARGIN))
        lines = ["GAME OVER", "R: restart   Esc: quit"]
        cx = FIELD_X + FIELD_W // 2
        cy = SCREEN_H // 2 - 20
        for i, text in enumerate(lines):
            img = font.render(text, True, (255, 255, 255))
            surface.blit(img, img.get_rect(center=(cx, cy + i * 36)))


def main() -> None:
    pygame.init()
    pygame.display.set_caption("fall")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.key.set_repeat(KEY_REPEAT_DELAY_MS, KEY_REPEAT_INTERVAL_MS)
    font = pygame.font.Font(None, 32)
    clock = pygame.time.Clock()
    game = Game()
    up_held = False  # rotate once per press, not on key repeat

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_LEFT:
                    game.move(-1)
                elif event.key == pygame.K_RIGHT:
                    game.move(1)
                elif event.key == pygame.K_UP and not up_held:
                    up_held = True
                    game.rotate()
                elif event.key == pygame.K_c:
                    game.hold()
                elif event.key == pygame.K_r and game.state is State.GAME_OVER:
                    game.reset()
            elif event.type == pygame.KEYUP and event.key == pygame.K_UP:
                up_held = False

        soft_drop = pygame.key.get_pressed()[pygame.K_DOWN]
        game.update(dt, soft_drop)
        draw(screen, game, font)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
