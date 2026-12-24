"""Unit tests for tournament chart & table generation (`experiments/tournament_charts.py`)."""
import csv

from experiments.tournament_charts import evaluate_targets, load_tournament_stats, main


def _write_sample_csv(path, rows):
    fields = [
        "pairing", "game_idx", "a_key", "b_key", "p0_key", "p1_key",
        "winner", "winner_key", "end_reason", "plies",
        "p0_max_s", "p0_avg_s", "p1_max_s", "p1_avg_s", "timestamp",
    ]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def test_tournament_charts_generates_png_and_markdown_and_reports_missed_targets(tmp_path):
    csv_path = tmp_path / "sample.csv"
    chart_path = tmp_path / "win_rates.png"
    doc_path = tmp_path / "report.md"

    rows = [
        # Hard wins 1/2 vs Random -> 50% (misses 90% target)
        {"pairing": "random_vs_hard", "game_idx": 0, "a_key": "random", "b_key": "hard", "p0_key": "random", "p1_key": "hard", "winner": "b", "winner_key": "hard", "end_reason": "goal", "plies": 16, "p0_max_s": "0.001", "p0_avg_s": "0.001", "p1_max_s": "1.95", "p1_avg_s": "1.5", "timestamp": "2026-12-24T12:00:00"},
        {"pairing": "random_vs_hard", "game_idx": 1, "a_key": "random", "b_key": "hard", "p0_key": "hard", "p1_key": "random", "winner": "a", "winner_key": "random", "end_reason": "goal", "plies": 22, "p0_max_s": "1.98", "p0_avg_s": "1.6", "p1_max_s": "0.001", "p1_avg_s": "0.001", "timestamp": "2026-12-24T12:00:01"},
        # Hard wins 2/2 vs Greedy -> 100% (meets 70% target)
        {"pairing": "greedy_vs_hard", "game_idx": 0, "a_key": "greedy", "b_key": "hard", "p0_key": "greedy", "p1_key": "hard", "winner": "b", "winner_key": "hard", "end_reason": "goal", "plies": 18, "p0_max_s": "0.001", "p0_avg_s": "0.001", "p1_max_s": "1.99", "p1_avg_s": "1.7", "timestamp": "2026-12-24T12:00:02"},
        {"pairing": "greedy_vs_hard", "game_idx": 1, "a_key": "greedy", "b_key": "hard", "p0_key": "hard", "p1_key": "greedy", "winner": "b", "winner_key": "hard", "end_reason": "goal", "plies": 20, "p0_max_s": "1.97", "p0_avg_s": "1.6", "p1_max_s": "0.001", "p1_avg_s": "0.001", "timestamp": "2026-12-24T12:00:03"},
    ]
    _write_sample_csv(csv_path, rows)

    rc = main(["--csv", str(csv_path), "--chart", str(chart_path), "--doc", str(doc_path)])
    assert rc == 0
    assert chart_path.is_file() and chart_path.stat().st_size > 0
    assert doc_path.is_file()

    stats = load_tournament_stats(str(csv_path))
    checks = {c["pairing"]: c for c in evaluate_targets(stats)}
    assert checks["random_vs_hard"]["met"] is False
    assert checks["greedy_vs_hard"]["met"] is True
    assert "MISSED" in doc_path.read_text(encoding="utf-8")
