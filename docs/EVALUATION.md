# Evaluation Function v1 (`ai/evaluator.py`)

This document describes the v1 heuristic state evaluator in [`ai/evaluator.py`](../ai/evaluator.py), why each feature and terminal score is included, and how its weights behave. Unit tests per feature live in [`tests/test_ai_evaluator.py`](../tests/test_ai_evaluator.py).

## Formula

For a non-terminal `GameState` from the perspective of `player` (`opp = 1 - player`):

$$
\text{score}(s, \text{player}) = w_1 \cdot (\text{opp\_path} - \text{my\_path}) + w_2 \cdot (\text{my\_walls} - \text{opp\_walls}) + w_3 \cdot \text{mobility} + w_4 \cdot \text{post\_jump\_distance}
$$

Terminal states bypass the linear sum and return exact bounds:

- `WIN_SCORE = 10_000.0` when `state.winner() == player`
- `LOSS_SCORE = -10_000.0` when `state.winner() == opp`

### Default weights (`DEFAULT_WEIGHTS`)

| Feature key | Weight | Definition | Default |
|---|---|---|---|
| `path_diff` ($w_1$) | `10.0` | `opp_path - my_path` | Primary racing term |
| `wall_diff` ($w_2$) | `8.0` | `walls_left[player] - walls_left[opp]` | Conserves walls |
| `mobility` ($w_3$) | `0.5` | `len(my_pawn_moves) - len(opp_pawn_moves)` | Tie-breaker / anti-boxing |
| `post_jump_distance` ($w_4$) | `1.2` | `opp_post_jump - my_post_jump` | Immediate jump tempo |

All four features are **antisymmetric** (`evaluate(s, 0) == -evaluate(s, 1)`), allowing direct use in Negamax (`HardPlayer`) and a side-agnostic Zobrist transposition table without sign-correction bugs.

---

## Why Each Component Is Included

### 1. Shortest-path difference: `w1 * (opp_path - my_path)`
- **What it measures:** The difference between the opponent's BFS shortest-path distance to their goal row and the player's BFS shortest-path distance to their own goal row (`distance_to_goal_map` in [`ai/algorithms/search_helpers.py`](../ai/algorithms/search_helpers.py)).
- **Why it is included:** Quoridor is fundamentally a shortest-path race. Euclidean or Manhattan row distance fails as soon as walls create detours or switchbacks; exact BFS distance captures true remaining steps around all placed walls. Using the difference (`opp_path - my_path`) rewards both advancing toward our goal and placing walls that lengthen the opponent's path.

### 2. Remaining wall difference: `w2 * (my_walls - opp_walls)`
- **What it measures:** The difference in unspent walls (`walls_left[player] - walls_left[opp]`).
- **Why it is included:** Walls are a finite, non-renewable resource (10 per player). Without a wall-conservation term, a pure path-difference evaluator treats any wall that slows the opponent by even 1 step as pure gain and burns all 10 walls in the opening, leaving the AI defenseless in the endgame.
- **Weight rationale (`8.0` vs `path_diff = 10.0`):** With $w_1 = 10.0$ and $w_2 = 8.0$, spending a wall costs $8.0$ points of wall advantage. A 1-step detour only yields $+10.0 - 8.0 = +2.0$, which loses to simply advancing 1 step ($+10.0$), whereas a 2-step detour yields $+20.0 - 8.0 = +12.0 > +10.0$. This prevents the AI from burning walls early for tiny 1-step slowdowns and reserves them for 2+ step detours or defensive rescues.

### 3. Mobility: `w3 * (my_legal_pawn_moves - opp_legal_pawn_moves)`
- **What it measures:** The difference in the number of legal pawn moves currently available to each player (`pawn_moves_for`), including jumps.
- **Why it is included:** A pawn boxed into a corridor or pocket with 1–2 exits is vulnerable to further walling and has fewer path-switching options. Conversely, a pawn in open territory (up to 4 orthogonal moves, or extra diagonal side-jumps when adjacent) retains tactical flexibility. Kept at a small weight (`0.5`) so it acts as a positional tie-breaker without overriding real path progress.

### 4. Post-jump distance: `w4 * (opp_post_jump - my_post_jump)`
- **What it measures:** The difference between the best shortest-path distance the opponent can reach in one legal pawn move and the best distance the player can reach in one legal pawn move (`min(dist_map[next_square])`).
- **Why it is included:** `distance_to_goal_map` intentionally ignores the opponent's pawn (following the Quoridor path-rule BFS). When pawns are adjacent, however, a legal **straight jump** or **diagonal side-jump** can cut 2 steps off the path in a single turn instead of 1, or conversely be blocked near an edge/wall. `post_jump_distance` surfaces that immediate tactical jump advantage at leaf nodes without waiting for an extra ply of search.

### 5. Terminal win/loss scores: `WIN_SCORE` / `LOSS_SCORE`
- **What it measures:** Exact terminal detection via `state.winner()` returning `+10_000.0` for a win and `-10_000.0` for a loss.
- **Why it is included:** A winning terminal position must strictly dominate any heuristic combination of walls or mobility (e.g., reaching the goal row with 0 walls left against an opponent with 10 walls must still score as a forced win). `WIN_SCORE` (`10_000.0`) is orders of magnitude larger than the maximum possible heuristic score (~`10 * 81 + 8 * 10 + ... < 1,000`), ensuring search never prefers delaying a win to hoard walls. Inside `MediumPlayer` and `HardPlayer`, remaining search `depth` is added to prefer faster wins and slower losses.

---

## Weight-Sensitivity Example

In [`test_changing_weights_changes_preferred_move`](../tests/test_ai_evaluator.py), player 0 at `(5, 0)` (5 steps from row 0) faces player 1 at `(6, 4)` (2 steps from row 8, framed by vertical walls at `(6, 3)` and `(6, 5)`):

- **Advance (`("M", 4, 0)`):** `path_diff` increases by `+1`, `wall_diff` changes by `0`.
- **Block (`("W", 6, 4, "H")`):** forces player 1 around the vertical corridor (`path_diff` increases by `+2`), while `wall_diff` changes by `-1`.

With `path_diff = 10.0, wall_diff = 1.0`, blocking scores `+19.0` vs advancing `+10.0` (AI blocks). With `path_diff = 2.0, wall_diff = 5.0`, advancing scores `+2.0` vs blocking `-1.0` (AI conserves its wall and advances).

For full self-play weight tuning runs and a board-diagram walkthrough showing how changing a single weight flips `HardPlayer`'s decision, see [`docs/WEIGHT_TUNING.md`](WEIGHT_TUNING.md).
