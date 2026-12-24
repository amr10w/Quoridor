# Save/Load Design Specification (JSON Persistence)

**Related issues:** `#14` (implementation), `#15` (design documentation)  
**Module:** `game/serialization.py` (exported via `game/__init__.py` and `GameState` helpers)

---

## 1. Goals & Architectural Placement
- **Pure engine layer (`game/`):** Serialization depends only on Python's standard library (`json`, `pathlib`) and never imports `pygame`, `ui/`, or `ai/`.
- **Immutable value-object fit:** Because `GameState` stores plain immutable data (`pawns`, `walls_left`, `walls`, `turn`) with no hidden mutable references, a snapshot is completely self-contained.
- **Deterministic output:** Walls are sorted before writing so identical board states always produce byte-identical JSON (simplifying diffing, caching, and testing).
- **Safe loading:** Corrupted, tampered, or incompatible files fail fast with `ValueError` rather than silently creating illegal board states.

---

## 2. File Format & JSON Schema (`version: 1`)

Recommended file extension: `*.quoridor.json` (UTF-8 encoded JSON).

```json
{
  "version": 1,
  "board_size": 9,
  "pawns": [[7, 4], [1, 4]],
  "walls_left": [9, 10],
  "walls": [
    ["H", 4, 3],
    ["V", 2, 5]
  ],
  "turn": 0
}
```

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `version` | `int` | Must equal `1` | Schema version for forward compatibility |
| `board_size` | `int` | Must equal `9` | Guards against mismatched board dimensions |
| `pawns` | `[[int, int], [int, int]]` | Each `0 <= r, c < 9`; distinct squares | Positions of Player 0 and Player 1 |
| `walls_left` | `[int, int]` | Each `0 <= w <= 10` | Remaining walls for Player 0 and Player 1 |
| `walls` | `[["H"\|"V", int, int], ...]` | `0 <= r, c < 8`; sorted; no duplicates, crossings, or overlaps | Placed wall anchors |
| `turn` | `int` | `0` or `1` | Active player to move next |

---

## 3. Public API

| Function / Method | Purpose |
| :--- | :--- |
| `state_to_dict(state)` / `GameState.to_dict()` | Convert `GameState` to a JSON-serializable `dict` |
| `state_from_dict(data)` / `GameState.from_dict(data)` | Validate `dict` and reconstruct `GameState` |
| `state_to_json(state, indent=2)` / `GameState.to_json()` | Serialize `GameState` to formatted JSON text |
| `state_from_json(raw)` / `GameState.from_json(raw)` | Parse JSON text and reconstruct `GameState` |
| `save_state(state, path)` | Create parent directories if needed and write UTF-8 JSON |
| `load_state(path)` | Read UTF-8 JSON file and return validated `GameState` |

---

## 4. Validation & Error Handling on Load
`state_from_dict()` enforces all structural and geometric invariants and raises `ValueError` on violation:
1. Top-level payload must be a JSON object containing `pawns`, `walls_left`, `walls`, and `turn`.
2. Strict integer checks (`isinstance(x, int) and not isinstance(x, bool)`) prevent booleans/floats from sneaking into coordinates or turns.
3. Pawn coordinates must lie within `0..8` and cannot occupy the same square.
4. `walls_left` entries must lie within `0..10`; `turn` must be `0` or `1`.
5. Every wall entry must have orientation `"H"` or `"V"`, coordinates within `0..7`, and no duplicates, crossings (`H`/`V` at the same anchor), or overlaps (`H` at `(r, c±1)` or `V` at `(r±1, c)`).

---

## 5. Verification Strategy
Covered by 23 automated unit tests in `tests/test_serialization.py`:
- Initial, mid-game, and terminal state round-trips (`state == load_state(save_state(state))`).
- 30-ply random playout verifying equality and identical `legal_moves()` after every ply.
- Deterministic JSON output regardless of `frozenset` insertion order.
- 18 parameterized invalid/corrupt payload rejection cases.
