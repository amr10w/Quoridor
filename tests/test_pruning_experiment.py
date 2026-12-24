"""Unit tests for the Alpha-Beta pruning experiment script (`experiments/pruning_experiment.py`)."""
import csv

from experiments.pruning_experiment import generate_positions, main


def test_generate_positions_produces_distinct_non_terminal_states():
    positions = generate_positions(count=21, seed=123)
    assert len(positions) == 21
    states = [st for _, _, _, st in positions]
    assert len(set(states)) == 21
    assert all(not st.is_terminal() for st in states)
    phases = {phase for _, phase, _, _ in positions}
    assert phases == {"opening", "midgame", "lategame"}


def test_pruning_experiment_cli_outputs_csv_chart_and_doc(tmp_path):
    csv_out = tmp_path / "pruning.csv"
    chart_out = tmp_path / "pruning.png"
    doc_out = tmp_path / "pruning.md"

    rc = main([
        "--depth", "2",
        "--positions", "3",
        "--workers", "1",
        "--csv", str(csv_out),
        "--chart", str(chart_out),
        "--doc", str(doc_out),
    ])
    assert rc == 0
    assert csv_out.is_file()
    assert chart_out.is_file() and chart_out.stat().st_size > 0
    assert doc_out.is_file()

    with open(csv_out, newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3
    for r in rows:
        assert int(r["ab_nodes"]) <= int(r["no_ab_nodes"])
        assert int(r["ab_tt_nodes"]) <= int(r["no_ab_nodes"])
