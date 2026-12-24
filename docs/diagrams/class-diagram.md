# UML class diagram

Layers: `game/` (rules), `ai/` (players), `ui/` (Pygame), `experiments/` (tournaments).
Dependencies point downwards: `game/` imports nothing from the other layers.

```mermaid
classDiagram
direction TB
class Player {
  <<interface>>
  +name str
  +choose_move(state) Move
}
class EasyPlayer {
  +strategy str
}
class MediumPlayer {
  +depth int
}
class HardPlayer {
  +time_limit float
  +nodes_searched int
  +use_pruning bool
  +use_tt bool
}
class Evaluator {
  +weights dict
  +evaluate(state, player) float
}
class PlayerRegistry {
  +register(key)
  +create_player(key) Player
  +available_players() list
}
class GameState {
  +pawns tuple
  +walls frozenset
  +walls_left tuple
  +turn int
  +copy() GameState
  +legal_moves() list
  +is_legal(move) bool
  +apply(move) GameState
  +is_terminal() bool
  +winner() int
}
class Pathfinding {
  <<module>>
  +bfs_distance(walls, start, goal_row)
  +shortest_path_len(state, player)
}
class GameController {
  +state GameState
  +history list
  +on_click(pos)
  +request_ai_move()
  +undo()
  +reset()
}
class BoardView {
  +draw(state)
  +hit_test(pos)
}
class HudView {
  +draw(state, message)
}
class Theme {
  <<dataclass>>
  +colors
  +spacing
  +fonts
}
class Arena {
  +play_match(a, b) Result
  +run_tournament(n) CSV
}
Player <|.. EasyPlayer
Player <|.. MediumPlayer
Player <|.. HardPlayer
MediumPlayer --> Evaluator : scores with
HardPlayer --> Evaluator : scores with
Evaluator ..> Pathfinding : uses
EasyPlayer ..> Pathfinding : uses
GameState ..> Pathfinding : path rule
PlayerRegistry ..> Player : creates
GameController --> GameState : owns
GameController --> Player : asks for AI move
GameController --> BoardView : renders
GameController --> HudView : renders
BoardView --> Theme : reads tokens
HudView --> Theme : reads tokens
Arena --> Player : plays
Arena --> GameState : simulates
```

Implemented now: `Player`, `EasyPlayer` (`greedy`/`random`), `MediumPlayer`, `HardPlayer`, `PlayerRegistry`, `GameState`, `Pathfinding`, `Theme`.
The rest are planned and tracked in the GitHub issues.
