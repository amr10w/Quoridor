# UML sequence diagram: one Human vs Computer turn (Medium AI)

> **Note:** these diagrams are a design draft. They can change if the person responsible for a component changes its design. Owners: GUI and controller flow: Omar. Game rules (`GameState`, path rule): Amr. AI algorithms (Easy, Medium, Hard): Hamza. Evaluation function: Ammar. If you change a flow, update the diagram in the same pull request.

Main owner of the AI part of this flow: Hamza (`MinimaxPlayer`). The evaluation
function belongs to Ammar. The GUI side belongs to Omar.

Medium = minimax with a fixed search depth (at least 3), no time limit and no alpha-beta pruning.

```mermaid
sequenceDiagram
autonumber
actor H as Human
participant V as BoardView
participant C as GameController
participant S as GameState
participant A as MinimaxPlayer (thread)
participant E as Evaluator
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
    C->>A: choose_move(state) in background thread
    activate A
    Note over A: fixed depth, e.g. 3 plies
    loop for each legal move down to the fixed depth
      A->>S: legal_moves() then apply(move)
      A->>E: evaluate(leaf state, player)
      E->>P: shortest_path_len(state, 0/1)
      P-->>E: path lengths
      E-->>A: score
    end
    Note over A: choose the move with the best minimax value
    A-->>C: best move
    deactivate A
    C->>S: apply(best move)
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
