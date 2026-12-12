import random

from fall.game import (
    FALL_INTERVAL,
    FLASH_TIME,
    HEIGHT,
    SOFT_DROP_INTERVAL,
    SPAWN_X,
    WIDTH,
    Game,
    Piece,
    State,
    apply_gravity,
    empty_grid,
    find_matches,
)


def make_game(seed: int = 0) -> Game:
    return Game(random.Random(seed))


def bottom(n: int = 0) -> int:
    return HEIGHT - 1 - n


# ----- find_matches -------------------------------------------------------


def test_no_matches_in_empty_grid():
    assert find_matches(empty_grid()) == set()


def test_two_in_a_row_is_not_a_match():
    g = empty_grid()
    g[bottom()][0] = g[bottom()][1] = 1
    assert find_matches(g) == set()


def test_horizontal_match():
    g = empty_grid()
    for x in range(3):
        g[bottom()][x] = 2
    g[bottom()][3] = 3
    assert find_matches(g) == {(0, bottom()), (1, bottom()), (2, bottom())}


def test_vertical_match_of_four():
    g = empty_grid()
    for i in range(4):
        g[bottom(i)][5] = 0
    assert find_matches(g) == {(5, bottom(i)) for i in range(4)}


def test_diagonal_matches_both_directions():
    g = empty_grid()
    for i in range(3):
        g[bottom(i)][i] = 4  # rising to the right
        g[bottom(i)][8 - i] = 1  # rising to the left
    assert find_matches(g) == {(i, bottom(i)) for i in range(3)} | {
        (8 - i, bottom(i)) for i in range(3)
    }


def test_crossing_runs_share_a_cell():
    g = empty_grid()
    for i in range(3):
        g[bottom()][i] = 3
        g[bottom(i)][1] = 3
    assert find_matches(g) == {(0, bottom()), (1, bottom()), (2, bottom()),
                               (1, bottom(1)), (1, bottom(2))}


# ----- apply_gravity ------------------------------------------------------


def test_gravity_compacts_columns_keeping_order():
    g = empty_grid()
    g[0][0] = 1
    g[5][0] = 2
    g[bottom()][0] = 3
    g[3][4] = 0
    apply_gravity(g)
    assert [g[bottom(i)][0] for i in range(4)] == [3, 2, 1, None]
    assert g[bottom()][4] == 0
    assert sum(c is not None for row in g for c in row) == 4


# ----- piece movement -----------------------------------------------------


def test_spawn_at_center_top():
    game = make_game()
    assert game.state is State.FALLING
    assert (game.piece.x, game.piece.y) == (SPAWN_X, 0)
    assert len(game.piece.colors) == 3


def test_next_piece_comes_in_after_landing():
    game = make_game()
    upcoming = list(game.next_colors)
    assert len(upcoming) == 3
    drop_to_bottom(game)
    assert game.piece.colors == upcoming
    assert len(game.next_colors) == 3


def test_move_stops_at_walls_and_blocks():
    game = make_game()
    for _ in range(WIDTH):
        game.move(-1)
    assert game.piece.x == 0
    assert not game.move(-1)
    game.grid[game.piece.y + 2][1] = 0
    assert not game.move(1)


def test_rotate_cycles_colors_down():
    game = make_game()
    game.piece.colors = [0, 1, 2]
    game.rotate()
    assert game.piece.colors == [2, 0, 1]


def test_piece_falls_with_time_and_faster_with_soft_drop():
    game = make_game()
    game.update(FALL_INTERVAL * 2 + 0.001)
    assert game.piece.y == 2
    game.update(SOFT_DROP_INTERVAL * 3 + 0.001, soft_drop=True)
    assert game.piece.y == 5


def drop_to_bottom(game: Game) -> None:
    piece = game.piece
    while game.piece is piece and game.state is State.FALLING:
        game.step_down()


def test_piece_locks_on_floor_and_next_spawns():
    game = make_game()
    game.piece.colors = [0, 1, 2]
    drop_to_bottom(game)
    assert [game.grid[bottom(i)][SPAWN_X] for i in range(3)] == [2, 1, 0]
    assert game.state is State.FALLING
    assert game.piece.y == 0


def test_piece_locks_on_existing_block():
    game = make_game()
    game.grid[bottom()][SPAWN_X] = 4
    game.piece.colors = [0, 1, 2]
    drop_to_bottom(game)
    assert [game.grid[bottom(i)][SPAWN_X] for i in range(4)] == [4, 2, 1, 0]


# ----- vanish and chains --------------------------------------------------


def test_vertical_piece_of_one_color_flashes_then_vanishes():
    game = make_game()
    game.piece.colors = [3, 3, 3]
    drop_to_bottom(game)
    assert game.state is State.FLASHING
    assert game.piece is None
    assert game.flashing == {(SPAWN_X, bottom(i)) for i in range(3)}
    game.update(FLASH_TIME / 2)
    assert game.state is State.FLASHING
    game.update(FLASH_TIME / 2)
    assert game.state is State.FALLING
    assert all(c is None for row in game.grid for c in row)


def test_chain_reaction():
    # Bottom two rows before the piece lands (col 3 is where it drops):
    #   b2:  .  R  R  .
    #   b1:  R  B  B  .
    #   b0:  G  G  Y  Y
    # The piece [P, Y, B] lands on col 3, completing B B B on b1.
    # When those vanish, the reds in cols 1 and 2 drop to b1 and form
    # R R R with col 0, which vanish in turn.
    game = make_game()
    R, G, B, Y, P = range(5)
    g = game.grid
    g[bottom()][0], g[bottom(1)][0] = G, R
    g[bottom()][1], g[bottom(1)][1], g[bottom(2)][1] = G, B, R
    g[bottom()][2], g[bottom(1)][2], g[bottom(2)][2] = Y, B, R
    g[bottom()][3] = Y
    game.piece = Piece(3, 0, [P, Y, B])
    drop_to_bottom(game)
    assert game.state is State.FLASHING
    assert game.flashing == {(1, bottom(1)), (2, bottom(1)), (3, bottom(1))}

    game.update(FLASH_TIME)
    assert game.chain == 1
    assert game.state is State.FLASHING
    assert game.flashing == {(0, bottom(1)), (1, bottom(1)), (2, bottom(1))}

    game.update(FLASH_TIME)
    assert game.chain == 2
    assert game.state is State.FALLING  # nothing more matches; next piece
    assert game.piece is not None
    assert [g[bottom()][x] for x in range(4)] == [G, G, Y, Y]
    assert [g[bottom(1)][x] for x in range(4)] == [None, None, None, Y]
    assert g[bottom(2)][3] == P


# ----- game over ----------------------------------------------------------


def test_game_over_when_spawn_is_blocked():
    game = make_game()
    for y in range(3, HEIGHT):
        game.grid[y][SPAWN_X] = y % 2  # alternating, no vertical run
    game.piece.colors = [2, 3, 4]
    game.step_down()  # can't move: locks at rows 0-2
    assert game.state is State.GAME_OVER
    assert game.piece is None
    blocked = list(game.next_colors)
    game.move(1)
    game.rotate()
    game.update(10.0)
    assert game.state is State.GAME_OVER
    assert game.next_colors == blocked  # preview shows the piece that didn't fit
    game.reset()
    assert game.state is State.FALLING
    assert all(c is None for row in game.grid for c in row)


# ----- hold ---------------------------------------------------------------


def test_hold_with_empty_hold_area_spawns_next_piece():
    game = make_game()
    game.piece.colors = [0, 1, 2]
    upcoming = list(game.next_colors)
    game.update(FALL_INTERVAL * 3 + 0.001)
    assert game.hold()
    assert game.held_colors == [0, 1, 2]
    assert game.piece.colors == upcoming
    assert (game.piece.x, game.piece.y) == (SPAWN_X, 0)
    assert len(game.next_colors) == 3


def test_hold_swaps_with_held_piece_in_place():
    game = make_game()
    game.held_colors = [3, 3, 4]
    game.piece.colors = [0, 1, 2]
    upcoming = list(game.next_colors)
    game.move(-1)
    game.update(FALL_INTERVAL * 4 + 0.001)
    pos = (game.piece.x, game.piece.y)
    assert game.hold()
    assert game.piece.colors == [3, 3, 4]
    assert (game.piece.x, game.piece.y) == pos
    assert game.held_colors == [0, 1, 2]
    assert game.next_colors == upcoming


def test_hold_only_once_until_piece_lands():
    game = make_game()
    assert game.hold()
    held = list(game.held_colors)
    colors = list(game.piece.colors)
    assert not game.hold()
    assert game.held_colors == held
    assert game.piece.colors == colors
    drop_to_bottom(game)
    assert game.can_hold
    assert game.hold()
    assert game.piece.colors == held


def test_hold_is_cleared_on_reset():
    game = make_game()
    game.hold()
    game.reset()
    assert game.held_colors is None
    assert game.can_hold
