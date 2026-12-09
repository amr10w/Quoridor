# Architecture, Design Patterns and SOLID

## Layers (dependencies point downwards only)

```
ui/           Pygame: drawing, input, menus          -> depends on game, ai (interfaces only)
experiments/  headless tournaments, charts            -> depends on game, ai
ai/           players, evaluation, search             -> depends on game
game/         pure rules, BFS path rule               -> depends on nothing
```

`game/` must never import pygame, `ai/` or `ui/`. This is what lets the GUI,
AI and experiment code be built in parallel against the same contract.

## API contract (published for issue #2)

| Item | Definition |
|---|---|
| Move | tuple: `("M", row, col)` or `("W", row, col, "H"\|"V")` |
| `GameState.copy()` | independent copy |
| `GameState.legal_moves()` | list of legal moves for `state.turn` |
| `GameState.is_legal(move)` | bool |
| `GameState.apply(move)` | returns a **new** state (never mutates); raises `IllegalMoveError` |
| `GameState.is_terminal()`, `winner()` | `winner()` is 0, 1 or None |
| `shortest_path_len(state, player)` | BFS length, ignores the opponent pawn, `None` if blocked |
| `Player.choose_move(state)` | AI/human-agnostic interface, always legal |

Coordinates: `(row, col)`, row 0 at the top. Player 0 starts at `(8, 4)` and
walks up to row 0; player 1 starts at `(0, 4)` and walks down to row 8.
Wall anchors are 0..7 on both axes. `"H"` at `(r, c)` blocks the edge between
rows r and r+1 over columns c and c+1; `"V"` at `(r, c)` blocks the edge between
columns c and c+1 over rows r and r+1.

**Stub status:** pawn jumps and diagonal jumps are not implemented yet (Amr's
engine issues). The interface will not change when they are added.

## Design patterns used

| Pattern | Where | Why |
|---|---|---|
| Strategy | `ai.base.Player` with Random, Greedy, Minimax, AlphaBeta | swap the algorithm without touching UI or arena |
| Factory + Registry | `ai.registry.create_player("hard")` | UI menu and experiments create players by name |
| Immutable value objects | moves are tuples; `GameState.apply` returns a new state | safe AI search, trivial undo/redo and save/load |
| Design tokens | `ui/theme.py` (`Theme` frozen dataclass) | one place for every colour, spacing and font size |
| Observer / callbacks (planned) | UI listens to "move applied" events | keeps game logic free of drawing |
| Command (planned) | undo/redo as a stack of moves/states | bonus feature |

## SOLID mapping

- **S** Single responsibility: `moves.py` encodes moves, `pathfinding.py` searches, `state.py` holds and applies state, `theme.py` styles.
- **O** Open/closed: new AIs are added with `@register("name")`; no existing file changes.
- **L** Liskov: any `Player` can replace another (Random, Greedy, Hard) in the UI and arena.
- **I** Interface segregation: `Player` has one method; the UI does not see search internals.
- **D** Dependency inversion: UI and experiments depend on the `Player` protocol and `GameState`, not on concrete AIs.

## Design system rules for the UI

1. No raw colours or pixel numbers in drawing code: read from `Theme`.
2. Semantic token names (`wall_preview_bad`), not visual ones (`red`).
3. Same spacing scale (`space_xs..space_lg`) everywhere.
4. Every screen shows state feedback: turn, walls left, message bar (uses `text_error` / `text_success`).
