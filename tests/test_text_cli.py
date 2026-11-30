"""CLI audit coverage without downloading classifier weights."""

import json
import sys
from types import SimpleNamespace

import pytest
from rdflib import RDF, Graph, Namespace

from greenrisk.cli import main

GR = Namespace("https://github.com/idcesares/GreenRisk/prov/")
PROV = Namespace("http://www.w3.org/ns/prov#")


@pytest.fixture
def run_text_cli(monkeypatch, capsys):
    def is_climate(text, *, truncated_models=None):
        if len(text.split()) > 512 and truncated_models is not None:
            truncated_models.append("detector")
        return 0.4

    def all_signals(text, *, truncated_models=None):
        if len(text.split()) > 512 and truncated_models is not None:
            truncated_models.append("specificity")
        return {
            "specificity": 0.2,
            "commitment": 0.9,
            "sentiment_asymmetry": 0.4,
            "netzero": 0.7,
        }

    monkeypatch.setitem(
        sys.modules,
        "greenrisk.models",
        SimpleNamespace(is_climate=is_climate, all_signals=all_signals),
    )

    def run(*options, text="We aim to reach net zero by 2050.", as_json=True):
        args = ["greenrisk", "score-text", "--text", text, *options]
        if as_json:
            args.append("--json")
        monkeypatch.setattr(sys, "argv", args)
        main()
        output = capsys.readouterr()
        return json.loads(output.out) if as_json else output

    return run


def test_repeated_gate_decisions_have_distinct_provenance(run_text_cli, tmp_path):
    paths = [tmp_path / filename for filename in ("skipped.ttl", "forced.ttl", "passed.ttl")]
    options = ("--source-document", "report-2025", "--source-page", "iv")
    skipped = run_text_cli("--provenance", str(paths[0]), *options)
    forced = run_text_cli("--force", "--provenance", str(paths[1]), *options)
    passed = run_text_cli("--gate", "0.3", "--provenance", str(paths[2]), *options)

    assert (skipped["status"], skipped["risk"]) == ("not_scored", None)
    assert forced["risk"] == passed["risk"] == 88.33
    assert len({p["attempt_id"] for p in (skipped, forced, passed)}) == 3

    graph = Graph()
    for path in paths:
        graph.parse(path)
    activities = set(graph.subjects(RDF.type, PROV.Activity))
    assert len(activities) == 3
    scenarios = (
        (skipped, False, False),
        (forced, False, True),
        (passed, True, False),
    )
    for payload, gate_passed, gate_forced in scenarios:
        activity = GR[f"score_{payload['attempt_id']}"]
        assert activity in activities
        assert (activity, RDF.type, GR.GreenRiskScoring) in graph
        assert graph.value(activity, GR.status).toPython() == payload["status"]
        assert graph.value(activity, GR.gate_passed).toPython() is gate_passed
        assert graph.value(activity, GR.gate_forced).toPython() is gate_forced
        assert graph.value(activity, GR.source_document).toPython() == "report-2025"
        assert graph.value(activity, GR.source_page).toPython() == "iv"
        result = graph.value(predicate=PROV.wasGeneratedBy, object=activity)
        instrument = GR["instrument_rulebase-locked-v1"]
        assert graph.value(activity, GR.instrument) == instrument
        if payload["status"] == "scored":
            assert (result, RDF.type, GR.RiskScore) in graph
            assert (activity, PROV.used, instrument) in graph
            assert (result, PROV.wasDerivedFrom, instrument) in graph
            assert json.loads(graph.value(result, GR.trace).toPython()) == payload["trace"]
        else:
            assert (result, RDF.type, GR.GateDecision) in graph
            assert graph.value(result, GR.value) is None
            assert (activity, PROV.used, instrument) not in graph
            assert (result, PROV.wasDerivedFrom, instrument) not in graph


def test_truncation_is_reported_for_models_that_ran(run_text_cli, tmp_path):
    text = "climate " * 600
    skipped = run_text_cli(text=text)
    assert skipped["input"]["truncated_models"] == ["detector"]
    path = tmp_path / "long.ttl"
    forced = run_text_cli("--force", "--provenance", str(path), text=text)
    assert forced["input"]["truncated_models"] == ["detector", "specificity"]
    graph = Graph().parse(path)
    assert sorted(str(value) for value in graph.objects(None, GR.truncated_model)) == [
        "detector", "specificity",
    ]
    output = run_text_cli("--force", text=text, as_json=False)
    assert "truncat" in output.err.lower()
    assert run_text_cli("--force")["input"]["truncated_models"] == []


def test_source_page_requires_a_document(run_text_cli, capsys):
    with pytest.raises(SystemExit) as error:
        run_text_cli("--source-page", "2")
    assert error.value.code == 2
    assert "--source-document" in capsys.readouterr().err
