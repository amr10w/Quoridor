"""Single source of truth for game constants (no magic numbers elsewhere)."""
BOARD_SIZE = 9          # 9x9 squares
WALLS_PER_PLAYER = 10
WALL_GRID = BOARD_SIZE - 1   # walls are anchored on an 8x8 grid of intersections

# Player 0 starts at the bottom centre and walks UP to row 0.
# Player 1 starts at the top centre and walks DOWN to row BOARD_SIZE-1.
START_POSITIONS = ((BOARD_SIZE - 1, BOARD_SIZE // 2), (0, BOARD_SIZE // 2))
GOAL_ROWS = (0, BOARD_SIZE - 1)
