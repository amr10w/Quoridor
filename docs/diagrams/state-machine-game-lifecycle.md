# UML state machine: game lifecycle

```mermaid
stateDiagram-v2
direction LR
[*] --> MainMenu
MainMenu --> Playing : start game with mode and level
state Playing {
  [*] --> AwaitingHuman
  AwaitingHuman --> AwaitingHuman : illegal move, error shown
  AwaitingHuman --> AwaitingHuman : legal move in Human vs Human
  AwaitingHuman --> AIThinking : legal move in Human vs Computer
  AIThinking --> AwaitingHuman : AI move applied
}
Playing --> GameOver : pawn reaches goal row
Playing --> Playing : reset or undo
Playing --> MainMenu : back to menu
GameOver --> Playing : new game
GameOver --> MainMenu : back to menu
GameOver --> [*] : quit
```

> **Concurrency note:** If the player triggers `reset`, `undo`, or `back to menu` while `AIThinking` is active, `GameController` should discard the background AI thread's result when it finishes (e.g., by checking a game/turn generation ID).
