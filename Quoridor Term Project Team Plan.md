# Quoridor Term Project: Team Plan

CSE472s Fall 2026 | Team leader: Amr Ahmed | Members: Amr Ahmed, Omar, Hamza, Ammar, Ali

**Timeline:** Wed 9 Dec to Thu 24 Dec 2026. **Internal submission target:** Wed 23 Dec, 6 PM. **Code freeze:** Sun 20 Dec. 24 Dec is a buffer only.

Progress is tracked in the repository's GitHub Milestones (M0 to M5) and Issues.

## 1. Tech decisions

- Python 3 with Pygame.
- Folders: `game/` (pure rules, no GUI imports), `ai/`, `ui/`, `experiments/`, `tests/`, `docs/`, `README.md`.
- API contract: `GameState` with `copy()`, `legal_moves()`, `apply(move)`, `is_terminal()`, `winner()`; `shortest_path_len(state, player)` via BFS (also used for the wall path rule); moves are tuples `("M", r, c)` or `("W", r, c, orientation)`.
- Git: `main` is protected; feature branches and pull requests; daily commits with meaningful messages.
- Review pairs: Amr reviews Omar, Omar reviews Hamza, Hamza reviews Ammar, Ammar reviews Ali, Ali reviews Amr.

## 2. Roles

| Member | Main role | Secondary role |
|---|---|---|
| Amr Ahmed | Team leader and Game Engine | Integration, repo owner |
| Omar | GUI | Menus, Human vs Human, threaded AI |
| Hamza | AI algorithms (Easy, Medium, Hard) | Bonus: transposition table, move ordering |
| Ammar | Evaluation function and tuning | Experiments |
| Ali | Documentation, report, demo video | Bonus: save/load, undo/redo; QA |

## 3. Tasks by member

### Amr Ahmed: Engine and leadership

1. Board model: 9x9 grid, pawns at base-line centers, 10 walls each.
2. Pawn moves, walls blocking, jump and diagonal side-jump.
3. Wall placement: two squares long, no overlap or crossing, never moved.
4. Path rule: BFS check for both players; expose `shortest_path_len`.
5. Legal move generator, win detection, fast `copy()`/`apply()`.
6. 25+ unit tests.
7. Own repo, `.gitignore`, merges, daily stand-up, progress tracker.
8. Report: Design and Architecture, Assumptions.

### Omar: GUI

1. Pygame board, pawns and walls.
2. Click to move; hover to preview a wall, rotate with R or right-click, click to place.
3. Highlight valid moves; block illegal moves and walls with a message.
4. HUD: turn indicator, walls left, message bar, winner banner.
5. Reset / New Game.
6. Main menu: Human vs Human, Human vs Computer, Easy/Medium/Hard; later save, load, undo, redo buttons.
7. AI in a background thread so the window never freezes.
8. Report: UI design and challenges; screenshots for the README.

### Hamza: AI algorithms

1. Random and Greedy (Easy).
2. Medium: minimax, fixed depth 3 (configurable).
3. Hard: alpha-beta, iterative deepening, 2-second deadline, keep best move from last completed depth.
4. Move ordering: shortest-path pawn moves first, then walls near the opponent's path.
5. Wall pruning: only walls near pawns and paths.
6. `nodes_searched` counter and an alpha-beta on/off switch.
7. Bonus: transposition table (Zobrist) compared with plain alpha-beta.
8. Report: explanation of each AI level, bonus.

### Ammar: Evaluation and experiments

1. Evaluation v1: `w1*(opp_path - my_path) + w2*(my_walls - opp_walls) + w3*mobility + w4*post_jump_distance`, plus terminal scores.
2. Document every feature and how weights were chosen (small self-play tuning).
3. A concrete position where changing a weight changes the AI's decision, with a diagram.
4. Headless arena `run_match.py`: alternating sides, seeded RNG, CSV output, parallel.
5. Experiments: Easy vs Medium, Easy vs Hard, Medium vs Hard (50+ games each); Hard vs Random (target 90%) and Hard vs Greedy (target 70%), 50+ games each; nodes per move with and without alpha-beta on 20+ positions; average depth reached by Hard in 2 s.
6. Charts (matplotlib) and tables.
7. Report: evaluation function, experiments, discussion.

### Ali: Documentation, QA, bonus

1. README skeleton on Day 2, completed later with screenshots and video link.
2. Bonus: save/load (JSON), undo/redo.
3. QA checklist covering every rule and GUI requirement; run on each integration day; bugs as GitHub issues.
4. Assemble the report (6-10 pages, names and IDs on the top page, references, links).
5. Script, record and edit the 3-5 minute demo video.
6. Report: implementation challenges, bonus, references.

## 4. Schedule

| Date | Phase | Goals |
|---|---|---|
| Wed 9 Dec | Kickoff | Roles, stack, repo, API contract, first commits |
| Thu 10 Dec | Foundations | Board and API stub; window and board drawing; Random/Greedy; evaluation draft; README skeleton |
| Fri 11 Dec | Core build | Walls, jumps, BFS; pawn click-to-move; Medium minimax; evaluation v1; report template |
| Sat 12 Dec | Core build | Move generator, win detection, tests; wall placement UI; alpha-beta skeleton; arena end to end; save/load |
| Sun 13 Dec | Milestone 1 | Engine complete; Human vs Human playable; AI headless; bug triage |
| Mon 14 Dec | Integration | HUD, messages, menus; Hard with deadline and ordering; profiling; first tuning; QA pass 1 |
| Tue 15 Dec | Integration | Human vs Computer, 3 levels, threaded AI; tuning and weight example; undo/redo |
| Wed 16 Dec | Milestone 2 | Feature-complete; Hard legal within 2 s on 200 positions; fewer than 10 open bugs |
| Thu 17 Dec | Experiments start | Launch tournaments on several machines; transposition table; UI polish; cleanup; QA pass 2 |
| Fri 18 Dec | Experiments | Pruning and depth experiments; bonus comparison; draft finished report sections |
| Sat 19 Dec | Experiments and write-up | Tournaments finish; one tuning round if a target is missed; everyone writes their sections |
| Sun 20 Dec | Code freeze | Bug fixes only; tag v1.0; screenshots; final charts |
| Mon 21 Dec | Docs | Ali assembles report; peer review; README complete; video script |
| Tue 22 Dec | Video and report | Record, edit and upload video; report draft 2 with links; full cross-read |
| Wed 23 Dec | Submit | Final checks; Amr submits PDF by 6 PM |
| Thu 24 Dec | Buffer | Emergency fixes only; deadline 11:59 PM |

## 5. Report outline (6-10 pages)

1. Title page: all names and IDs, repo link, video link.
2. Design and architecture (Amr).
3. Implementation challenges and solutions (Omar, Ali).
4. AI levels explained (Hamza).
5. Evaluation function, weights, decision-change example (Ammar).
6. Experiments, real strength numbers, pruning, depth, discussion (Ammar).
7. Bonus features (Ali, Hamza).
8. Assumptions (Amr).
9. References.

## 6. Requirements coverage

| Requirement | Owner |
|---|---|
| Full rules including jump and diagonal jump | Amr |
| Path rule using BFS | Amr |
| Human vs Human and Human vs Computer; level choice | Omar |
| GUI: highlights, illegal-move prevention, messages, turn, walls left, reset | Omar |
| Easy, Medium (depth 3+), Hard (alpha-beta, iterative deepening, 2 s) | Hamza |
| Hard always legal within the limit | Hamza |
| Evaluation explained with weight-change example | Ammar |
| Win-rate tables and charts, 50+ games, alternating sides | Ammar |
| Hard at least 90% vs Random, at least 70% vs Greedy (real numbers reported) | Ammar |
| Pruning node counts (20+ positions) and average depth | Ammar |
| README, report, demo video | Ali |
| GitHub, commits from all, `.gitignore`, logic/UI/AI separated | Everyone |
| Originality; everyone can explain the code | Everyone |
| Bonus: save/load, undo/redo, transposition table | Ali, Hamza |

## 7. Risks and mitigations

- **Long experiments:** parallel processes and several machines, start by 17 Dec, resumable CSV output.
- **Slow Python AI:** profile early, flat arrays, incremental BFS, restrict wall candidates.
- **Engine delays:** Day 1 API contract and stub.
- **Missed strength targets:** one tuning round on 19 Dec, then report the real numbers.
- **Merge conflicts:** separate folders per owner; only Amr merges to `main`.
- **Last-minute problems:** submit on 23 Dec; test that the video link works logged out.

## 8. Final submission checklist (23 Dec)

- Names and IDs on the top page; 6-10 pages.
- Repo and video links in the report; both work logged out.
- README: screenshots, install and run steps, controls, video link.
- Meaningful commits from every member.
- Tag `v1.0` runs from a clean clone.
- Real experiment numbers in tables and charts.
- Any outside code cited.
- Amr submits the single PDF on the LMS.
