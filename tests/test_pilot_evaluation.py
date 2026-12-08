"""Checks for a same-budget comparison on a fixed set of labeled passages."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_pilot.py"
HEADER = "id,document_id,climate_label,review_label,climate_probability,risk,specificity\n"


def test_pilot_compares_equal_budgets_and_counts_gate_misses(tmp_path):
    source = tmp_path / "pilot.csv"
    source.write_text(HEADER + (
        "p1,doc-a,yes,triage,0.9,92,0.8\n"
        "p2,doc-a,uncertain,clear,0.7,60,0.1\n"
        "p3,doc-b,yes,triage,0.4,,\n"
        "p4,doc-b,yes,uncertain,0.5,65,0.2\n"
        "p5,doc-c,no,clear,0.2,,\n"
        "p6,doc-c,yes,context,0.6,40,0.6\n"
    ), encoding="utf-8")
    run = subprocess.run(
        [sys.executable, str(SCRIPT), str(source), "--budget", "2"],
        capture_output=True, text=True, check=True,
    )
    result = json.loads(run.stdout)
    assert result["gate"]["climate_recall"] == 3 / 4
    assert result["gate"]["missed_climate_ids"] == ["p3"]
    assert result["gate"]["missed_triage_ids"] == ["p3"]
    assert result["greenrisk"]["queued_ids"] == ["p1", "p4"]
    assert result["greenrisk"]["triage_per_review_slot"] == 0.5
    assert result["greenrisk"]["triage_recall"] == 0.5
    assert result["greenrisk"]["uncertain_in_queue"] == 1
    assert result["greenrisk"]["uncertain_climate_in_queue"] == 0
    assert result["cheap_talk"]["queued_ids"] == ["p2", "p4"]
    assert result["cheap_talk"]["triage_per_review_slot"] == 0
    assert result["cheap_talk"]["uncertain_climate_in_queue"] == 1


def test_pilot_rejects_duplicate_passages(tmp_path):
    source = tmp_path / "pilot.csv"
    source.write_text(HEADER + "p1,doc-a,yes,triage,0.9,92,0.8\n" * 2, encoding="utf-8")
    run = subprocess.run(
        [sys.executable, str(SCRIPT), str(source), "--budget", "2"],
        capture_output=True, text=True,
    )
    assert run.returncode == 2
    assert "duplicate passage ID: p1" in run.stderr
