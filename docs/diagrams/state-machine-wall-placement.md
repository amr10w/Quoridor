# UML state machine: wall placement interaction

```mermaid
stateDiagram-v2
direction TB
[*] --> Idle
Idle --> Hover : mouse over wall slot
Hover --> Idle : mouse leaves board
state check <<choice>>
Hover --> check : evaluate wall
check --> PreviewValid : legal wall
check --> PreviewInvalid : overlap, crossing, path rule, or no walls left
PreviewValid --> Hover : move mouse or press R to rotate
PreviewInvalid --> Hover : move mouse or press R to rotate
PreviewValid --> Placed : click
PreviewInvalid --> Rejected : click
Rejected --> Idle : error message shown, turn kept
Placed --> TurnEnds : walls left decremented
TurnEnds --> [*] : turn passes to opponent
```
