"""Per-attempt W3C PROV-O construction for GreenRisk text screening."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from prov.model import PROV, Namespace, ProvDocument

from . import __version__
from .metadata import (
    INSTRUMENT_COMMIT,
    INSTRUMENT_METHOD,
    INSTRUMENT_RULE_COUNT,
    INSTRUMENT_TAG,
    MODEL_REGISTRY,
    SIGNAL_MAP,
)


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_score_provenance(payload: dict[str, Any]) -> ProvDocument:
    """Build a PROV-O graph from a scored or skipped text attempt."""
    if payload.get("mode") != "text" or payload.get("status") not in {"scored", "not_scored"}:
        raise ValueError("PROV-O output requires a text screening result")

    attempt_id = payload.get("attempt_id") or uuid4().hex
    scored = payload["status"] == "scored"
    digest = payload["input"]["sha256"]
    gate = payload["gate"]
    now = datetime.now(UTC)
    doc = ProvDocument()
    gr = Namespace("gr", "https://github.com/idcesares/GreenRisk/prov/")
    hf = Namespace("hf", "https://huggingface.co/")
    doc.set_default_namespace("https://github.com/idcesares/GreenRisk/prov/")
    doc.add_namespace(gr)
    doc.add_namespace(hf)

    pipeline = doc.agent(
        f"gr:GreenRiskPipeline_v{__version__}",
        {"prov:type": PROV["SoftwareAgent"], "gr:version": __version__},
    )
    paragraph = doc.entity(
        f"gr:paragraph_{digest}",
        {
            "prov:type": gr["InputParagraph"],
            "gr:text_sha256": digest,
            "gr:char_count": payload["input"]["char_count"],
        },
    )
    instrument = doc.entity(
        f"gr:instrument_{INSTRUMENT_TAG}",
        {
            "prov:type": gr["FuzzyInstrument"],
            "gr:tag": INSTRUMENT_TAG,
            "gr:commit": INSTRUMENT_COMMIT,
            "gr:n_rules": INSTRUMENT_RULE_COUNT,
            "gr:method": INSTRUMENT_METHOD,
        },
    )
    activity_attributes = [
        ("prov:type", gr["GreenRiskScoring"]),
        ("gr:status", payload["status"]),
        ("gr:gate", gate["threshold"]),
        ("gr:climate_probability", gate["probability"]),
        ("gr:instrument", instrument.identifier),
    ]
    for flag in ("passed", "forced"):
        if flag in gate:
            activity_attributes.append((f"gr:gate_{flag}", gate[flag]))
    for field, value in payload["input"].get("source", {}).items():
        activity_attributes.append((f"gr:source_{field}", value))
    activity_attributes.extend(
        ("gr:truncated_model", name) for name in payload["input"].get("truncated_models", [])
    )
    activity = doc.activity(f"gr:score_{attempt_id}", now, now, activity_attributes)
    if scored:
        result = doc.entity(
            f"gr:risk_{attempt_id}",
            {
                "prov:type": gr["RiskScore"],
                "gr:value": payload["risk"],
                "gr:signals": json.dumps(payload.get("signals")),
                "gr:trace": json.dumps(payload.get("trace")),
            },
        )
    else:
        result = doc.entity(
            f"gr:gate_decision_{attempt_id}", {"prov:type": gr["GateDecision"]}
        )
    doc.wasAssociatedWith(activity, pipeline)
    doc.used(activity, paragraph)

    model_names = ["detector"]
    if scored:
        model_names.extend(name for name, _ in SIGNAL_MAP.values())
    for short_name in model_names:
        model = MODEL_REGISTRY[short_name]
        entity = doc.entity(
            f"hf:{model['repo']}",
            {
                "prov:type": gr["PretrainedModel"],
                "gr:short_name": short_name,
                "gr:commit_hash": model["revision"],
            },
        )
        doc.used(activity, entity)

    doc.wasGeneratedBy(result, activity)
    doc.wasDerivedFrom(result, paragraph)
    if scored:
        doc.used(activity, instrument)
        doc.wasDerivedFrom(result, instrument)
    return doc


def write_score_provenance(payload: dict[str, Any], path: Path) -> None:
    """Serialize a score graph as Turtle or PROV-JSON based on the suffix."""
    document = build_score_provenance(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".ttl":
        document.serialize(str(path), format="rdf", rdf_format="ttl")
    elif path.suffix.lower() == ".json":
        document.serialize(str(path), format="json")
    else:
        raise ValueError("provenance path must end in .ttl or .json")
