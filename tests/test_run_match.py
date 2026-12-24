"""Unit tests for the headless arena match runner (`experiments/run_match.py`)."""
import csv

import pytest

from experiments.run_match import main, run_match


def _read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def test_alternating_sides_and_seeded_reproducibility(tmp_path):
    csv1 = tmp_path / "run1.csv"
    csv2 = tmp_path / "run2.csv"

    r1 = run_match("random", "greedy", games=6, seed=7, workers=1, out_path=str(csv1), quiet=True)
    r2 = run_match("random", "greedy", games=6, seed=7, workers=1, out_path=str(csv2), quiet=True)

    rows1 = _read_rows(csv1)
    rows2 = _read_rows(csv2)
    assert len(rows1) == 6
    assert r1["played_now"] == 6 and r1["skipped"] == 0

    # Even games start with player A as P0; odd games start with player B as P0.
    for row in rows1:
        idx = int(row["game_idx"])
        if idx % 2 == 0:
            assert row["p0_key"] == "random" and row["p1_key"] == "greedy"
        else:
            assert row["p0_key"] == "greedy" and row["p1_key"] == "random"

    # Same seed yields identical outcomes and ply counts.
    sig1 = [(r["game_idx"], r["winner"], r["end_reason"], r["plies"]) for r in rows1]
    sig2 = [(r["game_idx"], r["winner"], r["end_reason"], r["plies"]) for r in rows2]
    assert sig1 == sig2
    assert r1["bw"] == r2["bw"]


def test_resumable_csv_appends_only_missing_games(tmp_path):
    out = tmp_path / "resume.csv"

    first = run_match("random", "greedy", games=4, seed=11, workers=1, out_path=str(out), quiet=True)
    assert first["played_now"] == 4 and first["skipped"] == 0

    second = run_match("random", "greedy", games=6, seed=11, workers=1, out_path=str(out), quiet=True)
    assert second["played_now"] == 2 and second["skipped"] == 4

    rows = _read_rows(out)
    assert len(rows) == 6
    assert sorted(int(r["game_idx"]) for r in rows) == list(range(6))


def test_parallel_workers_random_vs_greedy(tmp_path):
    out = tmp_path / "parallel.csv"
    res = run_match("random", "greedy", games=8, seed=42, workers=2, out_path=str(out), quiet=True)
    rows = _read_rows(out)
    assert res["n"] == 8
    assert len(rows) == 8
    assert sorted(int(r["game_idx"]) for r in rows) == list(range(8))
    # Greedy should beat Random consistently.
    assert res["bw"] >= res["aw"]


def test_cli_end_to_end_and_summary(tmp_path, capsys):
    out = tmp_path / "cli.csv"
    rc = main(["random", "greedy", "--games", "4", "--seed", "3", "--workers", "1", "--out", str(out)])
    assert rc == 0
    assert len(_read_rows(out)) == 4

    rc2 = main(["--summary", str(out)])
    assert rc2 == 0
    captured = capsys.readouterr().out
    assert "random_vs_greedy" in captured


def test_unknown_player_raises(tmp_path):
    with pytest.raises(ValueError):
        run_match("random", "does_not_exist", games=2, out_path=str(tmp_path / "bad.csv"), quiet=True)
