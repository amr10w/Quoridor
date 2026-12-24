# Quoridor (CSE472s Fall 2026)

Two-player Quoridor implemented in Python and Pygame with classical adversarial search AIs (Random, Greedy, Minimax, and Alpha-Beta with iterative deepening, move ordering, wall pruning, and Zobrist transposition tables).

## Features
- **Game Engine (`game/`)**: Pure, immutable `GameState` with full Quoridor rules (orthogonal moves, straight jumps, diagonal side-jumps, wall placement, BFS path-existence rule, win detection, and JSON save/load).
- **AI Levels (`ai/`)**:
  - **Easy (`greedy`)**: Shortest-path heuristic player.
  - **Medium (`minimax`)**: Fixed-depth Minimax search.
  - **Hard (`hard` / `alphabeta`)**: Iterative-deepening Negamax Alpha-Beta with 2-second deadline, move ordering, wall pruning, and optional Zobrist transposition table.
  - **Baseline (`random`)**: Uniformly random legal-move baseline for benchmarking.
- **Pygame GUI (`ui/`)**: Main menu (Human vs Human and Human vs Computer with first-mover toggle), interactive board with legal move highlights, live wall preview & rotation, sidebar HUD with scrollable move history, Undo/Resign/Restart controls, and a non-blocking background AI worker thread.
- **Experiments (`experiments/`)**: Headless arena, resumable tournament runner, and evaluator weight-tuning scripts.

## Installation

Requires **Python 3.10+**.

```bash
git clone https://github.com/amr10w/Quoridor.git
cd Quoridor
pip install -r requirements.txt
```

## Running the Game

```bash
python -m ui.app
```

## Running Tests & Experiments

```bash
# Run full unit & integration test suite
python -m pytest

# Run headless tournament (resumable CSV output)
python -m experiments.run_tornament --games 50

# Run evaluator weight-tuning suite
python -m experiments.tune_weights
```

## Controls

| Input | Action |
| :--- | :--- |
| **Left-click on a highlighted square** | Move active pawn to that square |
| **Hover over a groove between squares** | Preview wall placement (green = legal, red = illegal with reason) |
| **Left-click on a groove** | Place the previewed wall |
| **`R` key or Right-click** | Rotate wall preview between Horizontal (`H`) and Vertical (`V`) |
| **Mouse wheel (over Move History)** | Scroll through the move log |
| **`Ctrl+C` or Copy button** | Copy formatted move history to clipboard |
| **Undo / Resign / Restart / Leave** | Match controls in the right sidebar |

## Screenshots & Demo Video

> **Placeholders** (to be populated during final release `#35`–`#37`):
> - _[Main menu screenshot placeholder]_
> - _[Human vs Computer gameplay & wall preview screenshot placeholder]_
> - _[Demo video link placeholder (3–5 min)]_

## Project Structure

```text
game/          Pure game rules, flat-array BFS pathfinding, JSON save/load
ai/            Player protocol, registry, evaluator, search players, Zobrist TT
ui/            Pygame board rendering, menus, theme tokens, background AI worker
experiments/   Headless arena, tournament runner, weight tuning
tests/         Unit, contract, engine, AI, serialization, and UI tests
docs/          Architecture, evaluation, weight tuning, QA checklist, diagrams
```

## Documentation & Diagrams
- [Team Plan](Quoridor%20Term%20Project%20Team%20Plan.md)
- [Architecture & SOLID Design](docs/ARCHITECTURE.md)
- [QA Test Checklist](docs/QA_CHECKLIST.md)
- [Evaluation Function](docs/EVALUATION.md)
- [Weight Tuning](docs/WEIGHT_TUNING.md)
- [State Machine Test Cases](docs/STATE_TESTING.md)
- Diagrams:
  - [Class diagram](docs/diagrams/class-diagram.md)
  - [Sequence: Human vs Human](docs/diagrams/sequence-human-vs-human.md)
  - [Sequence: Human vs Computer (Easy)](docs/diagrams/sequence-human-vs-computer-easy.md)
  - [Sequence: Human vs Computer (Medium)](docs/diagrams/sequence-human-vs-computer-medium.md)
  - [Sequence: Human vs Computer (Hard)](docs/diagrams/sequence-human-vs-computer-hard.md)
  - [State machine: game lifecycle](docs/diagrams/state-machine-game-lifecycle.md)
  - [State machine: wall placement](docs/diagrams/state-machine-wall-placement.md)
