# State machine testing

Test cases derived from the state machines in `docs/diagrams/` using
all-transitions coverage. Ali turns them into the QA checklist; Omar automates
the ones that can be tested without a window.

## Wall placement machine

| ID | Path | Expected result |
|---|---|---|
| T1 | Idle → Hover → Idle | Mouse leaves the board and the preview disappears |
| T2 | Idle → Hover → PreviewValid → Placed → TurnEnds | Wall placed, walls left drops by 1, turn passes |
| T3 | Hover → PreviewValid → Hover (press R) | Rotation re-checks the wall and the preview updates |
| T4 | Hover → PreviewInvalid → Rejected → Idle | Click shows an error message, same player keeps the turn |
| T5 | PreviewInvalid because of overlap / crossing / path rule / 0 walls left | Four cases, each with its own error message |

## Game lifecycle machine

| ID | Path | Expected result |
|---|---|---|
| T6 | Playing → GameOver (pawn reaches goal row) | Winner banner shown, further input blocked |
| T7 | Human vs Computer: AwaitingHuman → AIThinking → AwaitingHuman | Window stays responsive, AI returns a legal move within 2 s |
| T8 | GameOver → Playing (new game) | Board and wall counts reset |
| T9 | AwaitingHuman, illegal pawn move | Error shown, state unchanged, turn kept |
| T10 | Playing → MainMenu → Playing | Starting again from the menu gives a fresh game |
