"""Core game rules for `fall`, independent of any graphics or input library.

The field is a grid of WIDTH x HEIGHT cells; row 0 is the top. Each cell holds
None (empty) or a color index in range(NUM_COLORS).

The game is a small state machine driven by `Game.update(dt, soft_drop)`:

  FALLING   a piece of three vertically stacked blocks is falling.
            When it cannot move down any more it locks into the field.
            The player may put it in the hold area once per piece.
  FLASHING  some runs of 3+ same-colored blocks were found; they flash for
            FLASH_TIME seconds, then vanish, the blocks above drop, and the
            field is checked again (chain). When nothing more matches, a new
            piece spawns.
  GAME_OVER a new piece could not be placed.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum, auto

WIDTH = 9
HEIGHT = 18
NUM_COLORS = 5
PIECE_LEN = 3
MIN_RUN = 3

FALL_INTERVAL = 0.6  # seconds per row, normal fall
SOFT_DROP_INTERVAL = 0.04  # seconds per row while Down is held
FLASH_TIME = 0.5  # seconds matched blocks flash before vanishing

SPAWN_X = WIDTH // 2

# Directions to scan for runs: horizontal, vertical, and both diagonals.
DIRECTIONS = ((1, 0), (0, 1), (1, 1), (1, -1))

Cell = tuple[int, int]  # (x, y)
Grid = list[list[int | None]]  # grid[y][x]


class State(Enum):
    FALLING = auto()
    FLASHING = auto()
    GAME_OVER = auto()


@dataclass
class Piece:
    x: int
    y: int  # row of the top block
    colors: list[int]  # top to bottom

    def cells(self) -> list[tuple[int, int, int]]:
        """(x, y, color) of each block, top to bottom."""
        return [(self.x, self.y + i, c) for i, c in enumerate(self.colors)]


def empty_grid() -> Grid:
    return [[None] * WIDTH for _ in range(HEIGHT)]


def in_bounds(x: int, y: int) -> bool:
    return 0 <= x < WIDTH and 0 <= y < HEIGHT


def find_matches(grid: Grid) -> set[Cell]:
    """Return every cell that belongs to a run of MIN_RUN or more same-colored
    blocks in a horizontal, vertical or diagonal line."""
    matched: set[Cell] = set()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            color = grid[y][x]
            if color is None:
                continue
            for dx, dy in DIRECTIONS:
                # Only start counting at the beginning of a run.
                px, py = x - dx, y - dy
                if in_bounds(px, py) and grid[py][px] == color:
                    continue
                run = [(x, y)]
                nx, ny = x + dx, y + dy
                while in_bounds(nx, ny) and grid[ny][nx] == color:
                    run.append((nx, ny))
                    nx, ny = nx + dx, ny + dy
                if len(run) >= MIN_RUN:
                    matched.update(run)
    return matched


def apply_gravity(grid: Grid) -> None:
    """Drop every block straight down until it rests on another block or the
    floor. Modifies grid in place."""
    for x in range(WIDTH):
        column = [grid[y][x] for y in range(HEIGHT) if grid[y][x] is not None]
        pad = HEIGHT - len(column)
        for y in range(HEIGHT):
            grid[y][x] = None if y < pad else column[y - pad]


class Game:
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()
        self.reset()

    def reset(self) -> None:
        self.grid: Grid = empty_grid()
        self.piece: Piece | None = None
        self.state = State.FALLING
        self.flashing: set[Cell] = set()
        self.timer = 0.0
        self.chain = 0  # how many vanish steps the current lock has caused
        self.next_colors = self.random_colors()  # the piece after this one
        self.held_colors: list[int] | None = None  # the piece in the hold area
        self.can_hold = True  # False once hold is used, until the piece lands
        self.spawn()

    # ----- queries -------------------------------------------------------

    def is_free(self, x: int, y: int) -> bool:
        return in_bounds(x, y) and self.grid[y][x] is None

    def piece_fits(self, x: int, y: int) -> bool:
        return all(self.is_free(x, y + i) for i in range(PIECE_LEN))

    # ----- piece lifecycle -----------------------------------------------

    def random_colors(self) -> list[int]:
        return [self.rng.randrange(NUM_COLORS) for _ in range(PIECE_LEN)]

    def spawn(self) -> None:
        """Bring in the waiting next piece and pick a new next piece."""
        self.timer = 0.0
        if not self.piece_fits(SPAWN_X, 0):
            # The waiting piece stays in the preview: it is the one that
            # could not get in.
            self.piece = None
            self.state = State.GAME_OVER
            return
        self.piece = Piece(SPAWN_X, 0, self.next_colors)
        self.next_colors = self.random_colors()
        self.state = State.FALLING

    def lock(self) -> None:
        assert self.piece is not None
        for x, y, c in self.piece.cells():
            self.grid[y][x] = c
        self.piece = None
        self.chain = 0
        self.can_hold = True
        self.resolve()

    def resolve(self) -> None:
        """Start flashing any matches, or spawn the next piece if none."""
        matches = find_matches(self.grid)
        if matches:
            self.flashing = matches
            self.state = State.FLASHING
            self.timer = 0.0
        else:
            self.flashing = set()
            self.spawn()

    def vanish(self) -> None:
        for x, y in self.flashing:
            self.grid[y][x] = None
        self.flashing = set()
        self.chain += 1
        apply_gravity(self.grid)
        self.resolve()

    # ----- player input --------------------------------------------------

    def move(self, dx: int) -> bool:
        if self.state is not State.FALLING or self.piece is None:
            return False
        if self.piece_fits(self.piece.x + dx, self.piece.y):
            self.piece.x += dx
            return True
        return False

    def rotate(self) -> None:
        """Cycle the piece's colors downward: the bottom color moves to the top."""
        if self.state is not State.FALLING or self.piece is None:
            return
        c = self.piece.colors
        self.piece.colors = [c[-1]] + c[:-1]

    def hold(self) -> bool:
        """Put the falling piece in the hold area. If a piece was already
        held, it takes the falling piece's place at the same position;
        otherwise the next piece spawns at the top. Allowed once per piece:
        hold is unavailable again until a piece lands."""
        if self.state is not State.FALLING or self.piece is None or not self.can_hold:
            return False
        self.can_hold = False
        colors = self.piece.colors
        if self.held_colors is None:
            self.held_colors = colors
            self.piece = None
            self.spawn()
        else:
            self.piece.colors, self.held_colors = self.held_colors, colors
        return True

    # ----- time ----------------------------------------------------------

    def step_down(self) -> None:
        """Move the falling piece down one row, locking it if it can't move."""
        assert self.piece is not None
        if self.piece_fits(self.piece.x, self.piece.y + 1):
            self.piece.y += 1
        else:
            self.lock()

    def update(self, dt: float, soft_drop: bool = False) -> None:
        if self.state is State.FALLING:
            interval = SOFT_DROP_INTERVAL if soft_drop else FALL_INTERVAL
            self.timer += dt
            while self.state is State.FALLING and self.timer >= interval:
                self.timer -= interval
                self.step_down()
        elif self.state is State.FLASHING:
            self.timer += dt
            if self.timer >= FLASH_TIME:
                self.vanish()
