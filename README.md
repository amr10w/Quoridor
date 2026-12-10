# Quoridor (CSE472s Fall 2026)

Two-player Quoridor in Python/Pygame with classical AI (minimax, alpha-beta, iterative deepening).
Team plan: [Quoridor Term Project Team Plan.md](Quoridor%20Term%20Project%20Team%20Plan.md). Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

> Full README (screenshots, controls, demo video) is tracked in the README issue.

## Diagrams
- [Class diagram](docs/diagrams/class-diagram.md)
- [Sequence: Human vs Computer turn](docs/diagrams/sequence-human-vs-computer.md)
- [State machine: game lifecycle](docs/diagrams/state-machine-game-lifecycle.md)
- [State machine: wall placement](docs/diagrams/state-machine-wall-placement.md)
- [State machine test cases](docs/STATE_TESTING.md)

## Setup
```bash
pip install -r requirements.txt
python -m pytest
```
