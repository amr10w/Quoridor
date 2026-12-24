# UML sequence diagram: one Human vs Computer turn (Easy AI)

> **Note:** these diagrams are a design draft. They can change if the person responsible for a component changes its design. Owners: GUI and controller flow: Omar. Game rules (`GameState`, path rule): Amr. AI algorithms (Easy, Medium, Hard): Hamza. Evaluation function: Ammar. If you change a flow, update the diagram in the same pull request.

Main owner of the AI part of this flow: Hamza (`EasyPlayer` — `greedy` / `random`).
The GUI side belongs to Omar.

Easy = either a random legal move, or a greedy move that follows the shortest path to the goal.
The diagram shows the greedy variant; the random variant skips the path calls and picks
`random.choice(state.legal_moves())`.

```mermaid
sequenceDiagram
autonumber
actor H as Human
participant V as BoardView
participant C as GameController
participant S as GameState
participant A as EasyPlayer
participant P as Pathfinding
H->>V: click square or wall slot
V->>C: on_click(pos)
C->>S: is_legal(move)
S-->>C: bool
alt move is illegal
  C->>V: show error message
else move is legal
  C->>S: apply(move)
  S-->>C: new GameState
  C->>V: draw(new state)
  C->>S: is_terminal()
  alt game over
    C->>V: show winner banner
  else computer to move
    C->>A: choose_move(state)
    A->>S: legal_moves()
    S-->>A: list of moves
    loop for each legal pawn move
      A->>S: apply(move)
      A->>P: shortest_path_len(new state, player)
      P-->>A: distance to goal
    end
    Note over A: pick the pawn move with the shortest distance
    A-->>C: chosen move
    C->>S: apply(chosen move)
    S-->>C: new GameState
    C->>V: draw(new state)
    C->>S: is_terminal()
    alt game over
      C->>V: show winner banner
    else game continues
      C->>V: update turn indicator and walls left
    end
  end
end
```
