# QA Pass 1 Report (Issue #23)

**Scope:** First full verification pass against [docs/QA_CHECKLIST.md](QA_CHECKLIST.md) across `game/`, `ai/`, `ui/`, and `experiments/`.

## Summary

| Area | Status | Evidence / Automated Coverage |
| :--- | :--- | :--- |
| 1. Board Setup & Core State | PASS | `tests/test_contract.py`, `tests/test_engine_core.py` |
| 2. Pawn Movement & Jumps (Straight + Diagonal) | PASS | `tests/test_pawn_moves.py` |
| 3. Wall Placement & BFS Path Rule | PASS | `tests/test_walls_and_bfs.py`, `tests/test_engine_core.py` |
| 4. Win Detection & Terminal Lockout | PASS | `tests/test_contract.py`, `tests/test_engine_core.py` |
| 5. AI Levels (Random / Easy / Medium / Hard ≤ 2s) | PASS | `tests/test_ai_players.py`, `tests/test_ai_evaluator.py` |
| 6. GUI, HUD, Menus, Background AI Worker | PASS | `tests/test_ui_board.py`, `tests/test_ui_menu.py`, `tests/test_ui_app.py`, `tests/test_ui_ai_worker.py` |
| 7. Bonus: JSON Save/Load | PASS | `tests/test_serialization.py` |
| 8. Bonus: Move-Stack Undo/Redo | PASS | `tests/test_undo_redo.py` (`GameHistory` + `Match` + `Ctrl+Z` / `Ctrl+Y`) |

## Bugs Found & Resolved Ahead of QA Pass 2
All 5 defects identified during Milestone 1 triage (`#16`, PR `#50`) were resolved directly on `main`:
1. HvC Undo stepping back 1 ply into AI turn (fixed: steps back past AI reply).
2. Wall hover preview drawn during AI turn or after resignation (fixed).
3. Window caption not updating for Menu / HvH / HvC (fixed).
4. `EasyPlayer(strategy="random").choose_move()` raising `IndexError` instead of `ValueError` on terminal states (fixed).
5. `multiprocessing.Pool` cleanup on `KeyboardInterrupt` in `experiments/run_tornament.py` (fixed).

## Open Items for QA Pass 2 (`#32`)
- Full manual visual walkthrough on Windows/Linux display (hover polish, screenshots for `#35`, and demo video recording `#37`).
