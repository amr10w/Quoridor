# Weight Tuning Runs & Decision-Change Example

This document records the self-play weight tuning experiments and a concrete position (with board diagram) where changing a single evaluation weight changes the AI's chosen move.

- **Tuning runner:** [`experiments/tune_weights.py`](../experiments/tune_weights.py)
- **Arena helper:** [`experiments/arena.py`](../experiments/arena.py)
- **Recorded match CSV:** [`experiments/results/weight_tuning.csv`](../experiments/results/weight_tuning.csv)
- **Regression tests:** [`tests/test_ai_evaluator.py`](../tests/test_ai_evaluator.py)

---

## 1. Small Self-Play Tuning Matches

### Experimental Setup
- **Search agent:** `AlphaBetaPlayer(time_limit=None, max_depth=2, use_tt=True)`
- **Openings:** 8 deterministic openings generated via 4 seeded random pawn plies (`--openings 8 --opening-plies 4 --seed 42`), keeping all 10 walls per player available.
- **Side alternation:** Each opening is played twice (`16` games per pairing), alternating which preset plays as Player 0 (`p0`) and Player 1 (`p1`) so opening/first-player bias cancels out.
- **Baseline:** `v1_default` (`DEFAULT_WEIGHTS` in [`ai/evaluator.py`](../ai/evaluator.py)).

### Weight Presets Tested

| Preset | `path_diff` ($w_1$) | `wall_diff` ($w_2$) | `mobility` ($w_3$) | `post_jump_distance` ($w_4$) | Notes |
|---|---:|---:|---:|---:|---|
| `v1_default` | `10.0` | `8.0` | `0.5` | `1.2` | Current default weights |
| `v0_low_wall` | `10.0` | `1.2` | `0.4` | `0.6` | Pre-tuning weights (early wall burn) |
| `wall_conservative` | `10.0` | `12.0` | `0.5` | `1.2` | Higher wall conservation penalty |
| `high_jump_mobility` | `10.0` | `8.0` | `1.5` | `2.5` | Stronger mobility & jump tempo |
| `path_dominant` | `14.0` | `6.0` | `0.5` | `1.2` | Stronger path-race weight |

### Results (64 games total)

Command run:
```bash
python -m experiments.tune_weights --openings 8 --depth 2
```

| Candidate vs Baseline (`v1_default`) | Games | Candidate Wins | Baseline Wins | Draws | Candidate Win Rate | Avg Plies |
|---|---:|---:|---:|---:|---:|---:|
| `wall_conservative` vs `v1_default` | 16 | 13 | 3 | 0 | **81.2%** | 57.6 |
| `high_jump_mobility` vs `v1_default` | 16 | 10 | 6 | 0 | **62.5%** | 67.4 |
| `v0_low_wall` vs `v1_default` | 16 | 5 | 11 | 0 | **31.2%** | 69.2 |
| `path_dominant` vs `v1_default` | 16 | 5 | 11 | 0 | **31.2%** | 68.1 |

### Observations
1. **Avoiding early wall burn is essential:** `v1_default` (`wall_diff = 8.0`) defeated both `v0_low_wall` (`wall_diff = 1.2`) and `path_dominant` (`wall_diff = 6.0`) by **11–5 (68.8%)**. Presets that spend walls too cheaply run out of walls before the endgame and lose.
2. **Even higher wall conservation is promising at shallow depth:** `wall_conservative` (`wall_diff = 12.0`) beat `v1_default` **13–3 (81.2%)** with shorter games (`57.6` avg plies), suggesting that keeping `wall_diff >= path_diff` further reduces premature midgame wall spending.
3. **Jump & mobility tuning helps:** Boosting `mobility` (`1.5`) and `post_jump_distance` (`2.5`) edged out `v1_default` **10–6 (62.5%)**.

---

## 2. Weight-Change Decision Example

### Position
- **Pawns:** Player 0 (`P0`, moving up to row `0`) at `(5, 0)`; Player 1 (`P1`, moving down to row `8`) at `(6, 4)`
- **Existing walls:** `("V", 6, 3)` and `("V", 6, 5)` (forming a vertical corridor around column `4` on rows `6..7`)
- **Walls remaining:** `(5, 5)`
- **Turn:** `0` (`P0` to move)

### Board Diagram

```text
      c0   c1   c2   c3   c4   c5   c6   c7   c8
    +----+----+----+----+----+----+----+----+----+
r0  |    |    |    |    |    |    |    |    |    |  <- P0 goal row
    +----+----+----+----+----+----+----+----+----+
r1  |    |    |    |    |    |    |    |    |    |
    +----+----+----+----+----+----+----+----+----+
r2  |    |    |    |    |    |    |    |    |    |
    +----+----+----+----+----+----+----+----+----+
r3  |    |    |    |    |    |    |    |    |    |
    +----+----+----+----+----+----+----+----+----+
r4  |  * |    |    |    |    |    |    |    |    |  <- * = ("M", 4, 0) advance
    +----+----+----+----+----+----+----+----+----+
r5  | P0 |    |    |    |    |    |    |    |    |
    +----+----+----+----+----+----+----+----+----+
r6  |    |    |    |    ║ P1 |    ║    |    |    |  <- ║ = ("V",6,3) & ("V",6,5)
    +----+----+----+----+════+════+----+----+----+  <- ═ = ("W", 6, 4, "H") block
r7  |    |    |    |    ║    |    ║    |    |    |
    +----+----+----+----+----+----+----+----+----+
r8  |    |    |    |    |    |    |    |    |    |  <- P1 goal row
    +----+----+----+----+----+----+----+----+----+
```

### Candidate Moves & Feature Breakdown

Before moving, `P0` has shortest path `5` and `P1` has shortest path `2` (`path_diff = -3.0`).

| Move | Description | Resulting paths `(P0, P1)` | `path_diff` | `wall_diff` | `mobility` | `post_jump_distance` |
|---|---|---|---:|---:|---:|---:|
| `("M", 4, 0)` | Advance toward row `0` | `(4, 2)` | `-2.0` | `0.0` | `0.0` | `-2.0` |
| `("W", 6, 4, "H")` | Cap `P1`'s corridor | `(5, 5)` | `0.0` | `-1.0` | `+1.0` | `0.0` |

### How Changing a Single Weight (`wall_diff`) Flips the AI's Move

Keeping `path_diff = 10.0`, `mobility = 0.5`, and `post_jump_distance = 1.2` fixed, and varying **only** `wall_diff` (`w2`) in `AlphaBetaPlayer(time_limit=None, max_depth=3)` (verified in [`test_changing_single_weight_changes_ai_chosen_move`](../tests/test_ai_evaluator.py)):

| Configuration | `wall_diff` ($w_2$) | 3-ply score for `("W", 6, 4, "H")` | 3-ply score for `("M", 4, 0)` | AI Chosen Move |
|---|---:|---:|---:|---|
| Default (`v1_default`) | `8.0` | **`-10.7`** | `-11.2` | **`("W", 6, 4, "H")`** (block opponent) |
| Wall-conservative | `12.0` | `-12.5` | **`-11.2`** | **`("M", 4, 0)`** (conserve wall & race) |

Reproduce directly from the command line:
```bash
python -m experiments.tune_weights --decision-example
```
