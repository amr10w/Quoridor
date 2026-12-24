"""Unit tests for the iterative deepening depth experiment (`experiments/iterative_deepening_experiment.py`)."""
import csv

from experiments.iterative_deepening_experiment import main


def test_iterative_deepening_experiment_cli_outputs_csv_chart_and_doc(tmp_path):
    csv_out = tmp_path / "id.csv"
    chart_out = tmp_path / "id.png"
    doc_out = tmp_path / "id.md"

    rc = main([
        "--positions", "3",
        "--time-limit", "0.15",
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
        assert int(r["ab_depth"]) >= 1
        assert int(r["tt_depth"]) >= 1
        assert float(r["ab_time_s"]) <= 0.30
        assert float(r["tt_time_s"]) <= 0.30
