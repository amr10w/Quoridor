# Quoridor QA Test Checklist

Manual and automated verification checklist covering every Quoridor rule, AI requirement, and GUI interaction.

---

## 1. Board Setup & Core State
- [x] Board is 9×9 squares with 8×8 wall intersection anchors (`0..7`).
- [x] Player 1 (P0) starts at bottom center `(8, 4)` with goal row `0` and `10` walls.
- [x] Player 2 (P1) starts at top center `(0, 4)` with goal row `8` and `10` walls.
- [x] Player 1 moves first (`turn == 0`); turns alternate strictly after every legal move.
- [x] `GameState.apply()` never mutates the previous state; `copy()` returns an independent copy.

## 2. Pawn Movement Rules
- [x] Pawn can move 1 square orthogonally (up, down, left, right) within board bounds.
- [x] Pawn cannot move off the board or diagonally under normal conditions.
- [x] Pawn cannot cross a horizontal or vertical wall blocking the adjacent edge.
- [x] **Straight jump**: When adjacent to the opponent with no wall between them and no wall/edge behind the opponent, the pawn can jump straight over the opponent.
- [x] **Diagonal side-jump (wall behind opponent)**: When straight jump is blocked by a wall behind the opponent, the pawn can move to unblocked squares orthogonally adjacent to the opponent (diagonally from itself).
- [x] **Diagonal side-jump (board edge behind opponent)**: When the opponent sits on the board edge blocking a straight jump, unblocked side-jumps are legal.
- [x] **Blocked side-jump**: If a wall blocks a side-jump edge between the opponent and the side square, that diagonal jump is illegal.

## 3. Wall Placement Rules
- [x] Each wall spans 2 squares (`H` blocks rows `r`/`r+1` across cols `c, c+1`; `V` blocks cols `c`/`c+1` across rows `r, r+1`).
- [x] Placing a legal wall decrements the active player's `walls_left` by `1`.
- [x] Player with `0` walls left cannot place any wall (rejected with `"no walls left"`).
- [x] Out-of-bounds wall anchors (`< 0` or `>= 8`) are rejected.
- [x] Duplicate walls at the same `(orientation, r, c)` are rejected.
- [x] Crossing walls (`H` and `V` at the same anchor `(r, c)`) are rejected.
- [x] Overlapping walls (`H` at `(r, c±1)` or `V` at `(r±1, c)`) are rejected.
- [x] **BFS Path Rule**: Any wall that completely traps either Player 1 or Player 2 (leaving no path to their goal row) is rejected with `"wall blocks a player's path"`.
- [x] Walls that lengthen a path without trapping either player are allowed.

## 4. Win Detection & Game End
- [x] Reaching any column of row `0` declares Player 1 (`0`) the winner immediately.
- [x] Reaching any column of row `8` declares Player 2 (`1`) the winner immediately.
- [x] Once terminal, `legal_moves()` returns `[]`, `is_legal()` returns `False`, and `apply()` raises `IllegalMoveError`.
- [x] Resigning immediately ends the match and awards the win to the opponent.

## 5. AI Requirements
- [x] **Easy (Greedy)** always plays legal moves and advances along a shortest path.
- [x] **Medium (Minimax)** plays legal moves using fixed-depth Minimax (`depth >= 3`).
- [x] **Hard (Alpha-Beta)** plays legal moves within the 2.0-second deadline across opening, mid-game, and endgame positions.
- [x] All registered players reject terminal states cleanly with `ValueError`.
- [x] AI runs in a background thread (`AIWorker`) so the Pygame window remains responsive while the AI thinks.

## 6. GUI & Interaction Requirements
- [x] **Main Menu**: Displays Human vs Human, Human vs Computer (Easy / Medium / Hard), first-mover toggle, and Quit; hover highlights work.
- [x] **Board Rendering**: 9×9 grid, goal row styling, pawns with active-turn indicator, and placed walls colored by owner with last-wall outline.
- [x] **Pawn Click-to-Move**: Legal pawn destinations are highlighted; clicking a highlighted square moves the pawn; clicking an illegal square is rejected cleanly.
- [x] **Wall Preview & Placement**: Hovering a groove displays a translucent preview (green when legal, red when illegal).
- [x] **Wall Rotation**: Pressing `R` or right-clicking toggles preview orientation between `H` and `V`.
- [x] **Illegal Wall Feedback**: Clicking an illegal wall shows a clear error message in the sidebar status area without crashing or consuming a turn.
- [x] **AI Turn Protection**: During the AI's turn, human clicks on the board and wall previews are ignored; window title reflects the active mode.
- [x] **Sidebar HUD**: Shows active turn, remaining walls for both players, winner/resignation banner, keyboard shortcuts note, and scrollable move history (`Mouse wheel` + `Ctrl+C`/Copy button).
- [x] **Match Controls**:
  - [x] **Undo / Redo**: `Undo` / `Ctrl+Z` reverts the last move in HvH (and steps back past the AI reply in HvC); `Ctrl+Y` / `Ctrl+Shift+Z` redoes undone moves, restoring state, walls, and move history.
  - [x] **Resign**: Ends match and displays winner.
  - [x] **Restart**: Resets board, walls, and move history in the current mode.
  - [x] **Leave**: Returns cleanly to the main menu.

## 7. Bonus Features & Persistence
- [x] **Save/Load (JSON)**: `GameState` round-trips cleanly via `save_state()` / `load_state()` (`game/serialization.py`) and rejects corrupted or invalid JSON files.
- [x] **Move-Stack Undo/Redo**: Pure engine `GameHistory` (`game/history.py`) and UI `Match` undo/redo stacks verified across branching and terminal/resign edge cases.
- [x] **Transposition Table**: Zobrist hashing and TT cutoffs work without returning illegal moves or inconsistent scores.

## 8. Automated Verification
- [x] `python -m pytest` passes with zero failures from a clean checkout (**244 passed**).
