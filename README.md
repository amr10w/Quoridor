# Quoridor (CSE472s Fall 2026)

Two-player **Quoridor** implemented in Python and Pygame with classical adversarial search AIs (Random baseline, Easy Greedy, Medium depth-3 Minimax, and Hard iterative-deepening Negamax Alpha-Beta with a strict 2-second deadline, move ordering, wall pruning, and a 64-bit Zobrist transposition table).

## Demo Video

- **Watch the 3–5 minute demo video:** `[DEMO VIDEO LINK]` *(paste your public/unlisted YouTube or Google Drive link here)*

## Screenshots

### Main Menu
Choose **Human vs Human** or **Human vs Computer** (**Easy**, **Medium**, **Hard**) and toggle whether the computer moves first:

<img width="1070" height="772" alt="image" src="https://github.com/user-attachments/assets/d4eb62e8-db11-44ec-a453-ef5ab6400f2a" />


### Gameplay & Legal Wall Preview
Highlighted legal pawn moves, colored wall ownership, live green wall preview (rotatable with `R` or Right-click), scrollable/copyable move history, and sidebar controls (Undo, Resign, Restart, Leave, Save, Load):

<img width="1070" height="772" alt="image" src="https://github.com/user-attachments/assets/6fc1e7e2-0173-459a-99b5-2ea71a1e7f75" />


### Illegal Wall Prevention & Live Error Feedback
Invalid placements (overlap, crossing, out-of-walls, or violating the BFS path-existence rule) preview in red and display the exact rejection reason in **Match Status**:

<img width="1070" height="772" alt="image" src="https://github.com/user-attachments/assets/61a96fff-745d-449c-9367-b5ea2f0f280e" />


## Features
- **Pure Game Engine (`game/`)**: Immutable `GameState` with zero GUI/AI dependencies implementing the full Quoridor ruleset (9×9 board, 10 walls per player, orthogonal moves, straight jumps, diagonal side-jumps, wall placement geometry, fast flat-array BFS/DFS path-existence check, and win detection).
- **AI Levels (`ai/`)**:
  - **Easy (`greedy`)**: Multi-source BFS shortest-path heuristic player.
  - **Medium (`minimax`)**: Fixed-depth Minimax search (`depth = 3`, configurable) with the v1 four-feature evaluation function.
  - **Hard (`hard` / `alphabeta`)**: Iterative-deepening Negamax Alpha-Beta with a strict 2.0-second deadline, PV promotion, 4-tier move ordering, radius-1 wall pruning, and optional Zobrist transposition table.
  - **Baseline (`random`)**: Uniformly random legal-move baseline for reproducible benchmarking.
- **Pygame GUI (`ui/`)**: Main menu with difficulty selector and first-mover toggle, legal move highlights, live green/red wall preview & rotation, sidebar HUD (turn, walls left, error/success notices, scrollable & copyable move history), and a non-blocking `ThreadPoolExecutor` AI worker thread.
- **Bonus Features**:
  - **64-bit Zobrist Transposition Table (`ai/algorithms/transposition.py`)**: Incremental O(1) Zobrist hashing with depth-preferred replacement (`EXACT` / `LOWERBOUND` / `UPPERBOUND`).
  - **JSON Save & Load (`game/serialization.py` + GUI)**: Versioned (`version: 1`) deterministic JSON persistence with strict validation, accessible via **Save / Load** sidebar buttons or `Ctrl+S` / `Ctrl+L`.
  - **Move-Stack Undo & Redo (`game/history.py` + GUI)**: O(1) immutable-snapshot undo/redo via the **Undo** button or `Ctrl+Z` / `Ctrl+Y`, with smart 2-ply rollback in Human vs Computer mode.

## Benchmark Highlights

| Benchmark | Result | Details |
| :--- | :--- | :--- |
| **Hard vs Random** (50 alternating games) | **100.0% (50/50)** | Target ≥ 90% (**MET**) · [Tournament Results](docs/TOURNAMENT_RESULTS.md) |
| **Hard vs Greedy / Easy** (50 alternating games) | **100.0% (50/50)** | Target ≥ 70% (**MET**) · [Tournament Results](docs/TOURNAMENT_RESULTS.md) |
| **Alpha-Beta Pruning** (24 positions, depth 3) | **−96.5% nodes (25.09×)** | **−96.7% nodes (53.50×)** with Zobrist TT · [Pruning Experiment](docs/PRUNING_EXPERIMENT.md) |
| **Iterative Deepening** (30 positions, 2.0s budget) | **4.07 avg depth** | **4.10 avg depth** (up to depth 6) with Zobrist TT · [ID Experiment](docs/ITERATIVE_DEEPENING_EXPERIMENT.md) |
| **Automated Test Suite** | **247 passed** | Engine, rules, BFS, AI, evaluator, serialization, undo/redo, and headless UI |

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
# Run full unit & integration test suite (247 tests)
python -m pytest

# Run headless tournament (resumable CSV output, 50 games per pairing)
python -m experiments.run_tornament --games 50

# Regenerate tournament win-rate chart and summary
python -m experiments.tournament_charts

# Run Alpha-Beta pruning ablation (24 positions, fixed depth 3)
python -m experiments.pruning_experiment

# Run iterative-deepening 2.0s depth benchmark (30 positions)
python -m experiments.iterative_deepening_experiment

# Run evaluator self-play weight tuning & decision-change example
python -m experiments.tune_weights
python -m experiments.tune_weights --decision-example
```

## Controls

| Input | Action |
| :--- | :--- |
| **Left-click on a highlighted square** | Move active pawn to that square |
| **Hover over a groove between squares** | Preview wall placement (green = legal, red = illegal with reason) |
| **Left-click on a groove** | Place the previewed wall |
| **`R` key or Right-click** | Rotate wall preview between Horizontal (`H`) and Vertical (`V`) |
| **Mouse wheel (over Move History)** | Scroll through the move log |
| **`Ctrl+Z` / `Ctrl+Y` (or `Ctrl+Shift+Z`)** | Undo / Redo move (steps back 2 plies in Human vs Computer) |
| **`Ctrl+S` / `Ctrl+L` or Save / Load buttons** | Save / Load game state (`quoridor_save.quoridor.json`) |
| **`Ctrl+C` or Copy button** | Copy formatted move history to clipboard |
| **Undo / Resign / Restart / Leave** | Match controls in the right sidebar |

## Project Structure

```text
game/          Pure game rules, flat-array BFS/DFS pathfinding, JSON save/load, undo/redo history
ai/            Player protocol, registry, v1 evaluator, search players, Zobrist transposition table
ui/            Pygame board rendering, menus, theme tokens, non-blocking background AI worker
experiments/   Headless arena, resumable tournament runner, pruning/depth/weight-tuning scripts
tests/         247 unit, contract, engine, AI, serialization, undo/redo, and headless UI tests
docs/          Architecture, evaluation, tuning, experiment reports, QA checklists, diagrams, screenshots
```

## Team (CSE472s Fall 2026)

| Member | Student ID | Role |
| :--- | :---: | :--- |
| **Amr Ahmed Whaidi** | `2200429` | Team Leader, Game Engine, Integration |
| **Omar Mohamed Hassan** | `2200294` | Pygame GUI, Menus, Threaded AI |
| **Hamza Basem Eldafrawy** | `2200496` | AI Algorithms (Easy/Medium/Hard), Move Ordering, Zobrist TT |
| **Ammar Mohamed Abdelghany** | `2200707` | Evaluation Function, Weight Tuning, Experiments |
| **Ali Ahmed Mohamed Abdelmaboud** | `2200927` | Documentation, Report, Demo Video, QA, Save/Load & Undo/Redo |

## Documentation & Diagrams
- [Team Plan](Quoridor%20Term%20Project%20Team%20Plan.md)
- [Architecture & SOLID Design](docs/ARCHITECTURE.md)
- [Evaluation Function](docs/EVALUATION.md)
- [Weight Tuning & Decision Example](docs/WEIGHT_TUNING.md)
- [Tournament Results](docs/TOURNAMENT_RESULTS.md)
- [Alpha-Beta Pruning Experiment](docs/PRUNING_EXPERIMENT.md)
- [Iterative Deepening Experiment](docs/ITERATIVE_DEEPENING_EXPERIMENT.md)
- [Save/Load JSON Design](docs/SAVE_LOAD_DESIGN.md)
- [QA Test Checklist](docs/QA_CHECKLIST.md) · [QA Pass 1](docs/QA_PASS_1.md) · [Milestone 2 Review](docs/MILESTONE_2_REVIEW.md)
- [State Machine Test Cases](docs/STATE_TESTING.md)
- Diagrams:
  - [Class diagram](docs/diagrams/class-diagram.md)
  - [Sequence: Human vs Human](docs/diagrams/sequence-human-vs-human.md)
  - [Sequence: Human vs Computer (Easy)](docs/diagrams/sequence-human-vs-computer-easy.md)
  - [Sequence: Human vs Computer (Medium)](docs/diagrams/sequence-human-vs-computer-medium.md)
  - [Sequence: Human vs Computer (Hard)](docs/diagrams/sequence-human-vs-computer-hard.md)
  - [State machine: game lifecycle](docs/diagrams/state-machine-game-lifecycle.md)
  - [State machine: wall placement](docs/diagrams/state-machine-wall-placement.md)
