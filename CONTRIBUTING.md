# Contributing

1. Branch from `main`: `feature/<area>-<short-name>` (e.g. `feature/gui-wall-preview`).
2. Commit small and often with meaningful messages (`gui: highlight valid pawn moves`).
3. Run `python -m pytest` before opening a pull request.
4. Open a PR linking its issue (`Closes #7`). Your review partner approves it
   (Amr→Omar→Hamza→Ammar→Ali→Amr). Only the team leader merges to `main`.
5. Respect the layers in `docs/ARCHITECTURE.md`: `game/` imports nothing from `ui/` or `ai/`.
6. Cite any outside code in the PR and in the code comment. Everyone must be able to explain what they commit.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest
```
