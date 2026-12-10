# UML sequence diagram: Human vs Human turn

> **Note:** these diagrams are a design draft. They can change if the person responsible for a component changes its design. Owners: GUI and controller flow: Omar. Game rules (`GameState`, path rule): Amr. AI algorithms (Easy, Medium, Hard): Hamza. Evaluation function: Ammar. If you change a flow, update the diagram in the same pull request.

Main owner of this flow: Omar (GUI), with the rules supplied by Amr's `GameState`.

```mermaid
sequenceDiagram
autonumber
actor P1 as Player (current turn)
participant V as BoardView
participant C as GameController
participant S as GameState
actor P2 as Player (next turn)
P1->>V: click square or wall slot
V->>C: on_click(pos)
C->>S: is_legal(move)
S-->>C: bool
alt move is illegal
  C->>V: show error message
  Note over C: same player keeps the turn
else move is legal
  C->>S: apply(move)
  S-->>C: new GameState
  C->>V: draw(new state)
  C->>S: is_terminal()
  alt game over
    C->>V: show winner banner
  else game continues
    C->>V: update turn indicator and walls left
    V-->>P2: it is your turn
  end
end
```
