"""Console snake game, ported from Gauche's examples/snake.scm."""

import curses
import random
import time

DELTA = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}
KEYS = {
    ord("h"): "W", curses.KEY_LEFT: "W",
    ord("j"): "S", curses.KEY_DOWN: "S",
    ord("k"): "N", curses.KEY_UP: "N",
    ord("l"): "E", curses.KEY_RIGHT: "E",
}
SNAKE, FOOD, WALL, TEXT, BURST = 1, 2, 3, 4, 5
# One more food stays on the board for every FOOD_STEP foods eaten.
FOOD_STEP = 5

# Rings of the eating effect, as (dx, dy) offsets from where the food was.
BURST_RINGS = [
    {(-1, -1): "\\", (0, -1): "|", (1, -1): "/", (-1, 0): "-", (1, 0): "-",
     (-1, 1): "/", (0, 1): "|", (1, 1): "\\"},
    {(0, -2): "|", (0, 2): "|", (-2, 0): "-", (2, 0): "-",
     (-2, -2): ".", (2, -2): ".", (-2, 2): ".", (2, 2): "."},
    {(0, -3): ".", (0, 3): ".", (-3, 0): ".", (3, 0): "."},
]
BURST_STEP = 0.1
BURST_LIFE = BURST_STEP * (2 * len(BURST_RINGS) - 1)


def next_point(pt, d):
    dx, dy = DELTA[d]
    return pt[0] + dx, pt[1] + dy


def burst_cells(center, age):
    # Ring i is visible during phases i .. i+len-1, so rings appear from
    # the center outward and then vanish in the same order.
    phase = int(age / BURST_STEP)
    cx, cy = center
    return {(cx + dx, cy + dy): ch
            for i, ring in enumerate(BURST_RINGS)
            if i <= phase < i + len(BURST_RINGS)
            for (dx, dy), ch in ring.items()}


class Field:
    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.walls = {(x, y) for x in range(cols) for y in (0, rows - 1)}
        self.walls |= {(x, y) for y in range(rows) for x in (0, cols - 1)}
        # Two partitions hanging from the top and bottom walls at the center.
        for k in range(rows // 5 * 2):
            self.walls |= {(cols // 2, k), (cols // 2, rows - k - 1)}

    def wall(self, pt):
        x, y = pt
        return pt in self.walls or not (0 <= x < self.cols and 0 <= y < self.rows)

    def random_point(self):
        return random.randrange(self.cols), random.randrange(self.rows)


def new_snake(field):
    while True:
        tail = field.random_point()
        d = random.choice("NEWS")
        head = next_point(tail, d)
        if not field.wall(tail) and not field.wall(head):
            return d, [head, tail]


def new_food(field, body, foods):
    while True:
        pt = field.random_point()
        if not field.wall(pt) and pt not in body and pt not in foods:
            return pt


def put(scr, pt, ch, pair):
    scr.addstr(pt[1], pt[0], ch, curses.color_pair(pair) | curses.A_BOLD)


def game(scr):
    curses.curs_set(0)
    scr.nodelay(True)
    curses.init_pair(SNAKE, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(FOOD, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
    curses.init_pair(WALL, curses.COLOR_CYAN, curses.COLOR_BLUE)
    curses.init_pair(TEXT, curses.COLOR_WHITE, curses.COLOR_BLACK)
    curses.init_pair(BURST, curses.COLOR_YELLOW, curses.COLOR_BLACK)

    rows, cols = scr.getmaxyx()
    if rows < 12 or cols < 30:
        return f"Terminal too small ({cols}x{rows}); need at least 30x12."
    # The bottom row is reserved for the score; writing there at the
    # bottom-right corner would also make curses raise.
    field = Field(rows - 1, cols)
    for pt in field.walls:
        scr.addch(pt[1], pt[0], "#", curses.color_pair(WALL))
    d, body = new_snake(field)
    for pt in body[1:]:
        put(scr, pt, "*", SNAKE)
    foods = {new_food(field, body, set())}
    score = 0
    bursts = []  # (center, start time)
    shown = {}   # burst cells currently on screen

    def free(pt):
        return not field.wall(pt) and pt not in body and pt not in foods

    while True:
        now = time.monotonic()
        bursts = [b for b in bursts if now - b[1] < BURST_LIFE]
        want = {}
        for center, t0 in bursts:
            want.update(burst_cells(center, now - t0))
        want = {pt: ch for pt, ch in want.items() if free(pt)}
        for pt in shown.keys() - want.keys():
            if free(pt):
                put(scr, pt, " ", TEXT)
        for pt, ch in want.items():
            put(scr, pt, ch, BURST)
        shown = want

        put(scr, body[0], "@", SNAKE)
        for pt in foods:
            put(scr, pt, "o", FOOD)
        scr.addstr(rows - 1, 5, f"S C O R E : {score:3d}", curses.color_pair(TEXT))
        scr.refresh()
        # Characters are taller than wide, so vertical moves wait longer
        # to make the speed look the same in both directions.
        time.sleep(0.18 if d in "NS" else 0.09)

        newdir = KEYS.get(scr.getch())
        if newdir and newdir != OPPOSITE[d]:
            d = newdir
        head = next_point(body[0], d)

        if field.wall(head) or head in body:
            put(scr, body[0], "*", SNAKE)
            put(scr, head, "@", SNAKE)
            return game_over(scr, field)

        # Only redraw the cells that changed: old head becomes body,
        # and the vacated tail cell is erased unless we just ate.
        put(scr, body[0], "*", SNAKE)
        body.insert(0, head)
        if head in foods:
            foods.remove(head)
            score += 1
            bursts.append((head, time.monotonic()))
            while len(foods) < 1 + score // FOOD_STEP:
                foods.add(new_food(field, body, foods))
        else:
            put(scr, body.pop(), " ", TEXT)


def game_over(scr, field):
    msg = "Game over!"
    scr.addstr(field.rows // 2, field.cols // 2 - 5, msg,
               curses.color_pair(TEXT) | curses.A_REVERSE)
    scr.refresh()
    # Ignore keys pressed in the moment of the crash, then wait for any key.
    time.sleep(1)
    curses.flushinp()
    scr.nodelay(False)
    scr.getch()


def main():
    try:
        if err := curses.wrapper(game):
            raise SystemExit(err)
    except KeyboardInterrupt:
        pass
