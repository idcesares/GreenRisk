"""Measure climate-gate coverage and compare two queues at a fixed budget."""

import argparse
import csv
import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path

REQUIRED_COLUMNS = {
    "id", "document_id", "climate_label", "review_label", "climate_probability",
    "risk", "specificity",
}


@dataclass(frozen=True)
class Passage:
    id: str
    document_id: str
    climate_label: str
    review_label: str
    climate_probability: float
    risk: float | None
    specificity: float | None


def number(value: str, maximum: float, field: str) -> float:
    parsed = float(value)
    if not 0 <= parsed <= maximum:
        raise ValueError(f"{field} must be in [0, {maximum:g}]")
    return parsed


def load_passages(content: str, gate: float) -> list[Passage]:
    rows = csv.DictReader(io.StringIO(content, newline=""), strict=True)
    if rows.fieldnames is None or not REQUIRED_COLUMNS.issubset(rows.fieldnames):
        raise ValueError(f"required CSV columns: {', '.join(sorted(REQUIRED_COLUMNS))}")
    if len(rows.fieldnames) != len(set(rows.fieldnames)):
        raise ValueError("CSV column names must be unique")
    passages = []
    seen = set()
    for row in rows:
        if None in row or any(row[field] is None for field in REQUIRED_COLUMNS):
            raise ValueError(f"malformed CSV record ending at line {rows.line_num}")
        passage_id = row["id"].strip()
        document_id = row["document_id"].strip()
        climate_label = row["climate_label"].strip()
        review_label = row["review_label"].strip()
        if not passage_id or not document_id:
            raise ValueError(f"missing passage or document ID at line {rows.line_num}")
        if passage_id in seen:
            raise ValueError(f"duplicate passage ID: {passage_id}")
        if climate_label not in {"yes", "no", "uncertain"}:
            raise ValueError(f"{passage_id}: invalid climate_label")
        if review_label not in {"triage", "context", "clear", "uncertain"}:
            raise ValueError(f"{passage_id}: invalid review_label")
        if review_label == "triage" and climate_label != "yes":
            raise ValueError(f"{passage_id}: triage requires climate_label=yes")
        probability = number(row["climate_probability"], 1, "climate_probability")
        risk = number(row["risk"], 100, "risk") if row["risk"].strip() else None
        specificity = (
            number(row["specificity"], 1, "specificity") if row["specificity"].strip() else None
        )
        if probability >= gate and (risk is None or specificity is None):
            raise ValueError(f"{passage_id}: passing the gate requires risk and specificity")
        passages.append(Passage(
            passage_id, document_id, climate_label, review_label, probability, risk, specificity,
        ))
        seen.add(passage_id)
    if not passages:
        raise ValueError("CSV contains no passages")
    return passages


def queue_metrics(queue: list[Passage], total_triage: int) -> dict:
    confirmed = sum(p.review_label == "triage" for p in queue)
    return {
        "queued_ids": [p.id for p in queue],
        "triage_in_queue": confirmed,
        "context_in_queue": sum(p.review_label == "context" for p in queue),
        "uncertain_in_queue": sum(p.review_label == "uncertain" for p in queue),
        "uncertain_climate_in_queue": sum(p.climate_label == "uncertain" for p in queue),
        "triage_per_review_slot": confirmed / len(queue) if queue else None,
        "triage_recall": confirmed / total_triage if total_triage else None,
    }


def evaluate(passages: list[Passage], gate: float, budget: int) -> dict:
    eligible = [p for p in passages if p.climate_probability >= gate]
    climate = [p for p in passages if p.climate_label == "yes"]
    triage = [p for p in passages if p.review_label == "triage"]
    missed_climate = [p.id for p in climate if p.climate_probability < gate]
    climate_passed = len(climate) - len(missed_climate)
    by_risk = sorted(eligible, key=lambda p: (-p.risk, p.id))[:budget]
    by_cheap_talk = sorted(eligible, key=lambda p: (p.specificity, p.id))[:budget]
    return {
        "passages": len(passages),
        "documents": len({p.document_id for p in passages}),
        "triage_labeled": len(triage),
        "uncertain_review_labels": sum(p.review_label == "uncertain" for p in passages),
        "review_budget": budget,
        "gate": {
            "threshold": gate,
            "passed": len(eligible),
            "climate_labeled_yes": len(climate),
            "climate_label_uncertain": sum(p.climate_label == "uncertain" for p in passages),
            "climate_passed": climate_passed,
            "climate_recall": climate_passed / len(climate) if climate else None,
            "missed_climate_ids": sorted(missed_climate),
            "missed_triage_ids": sorted(p.id for p in triage if p.climate_probability < gate),
        },
        "greenrisk": queue_metrics(by_risk, len(triage)),
        "cheap_talk": queue_metrics(by_cheap_talk, len(triage)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--budget", type=int, required=True, help="maximum passages in each queue")
    parser.add_argument("--gate", type=float, default=0.5)
    args = parser.parse_args()
    if args.budget < 1:
        parser.error("--budget must be positive")
    try:
        gate = number(str(args.gate), 1, "gate")
        data = args.csv.read_bytes()
        passages = load_passages(data.decode("utf-8-sig"), gate)
        report = evaluate(passages, gate, args.budget)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    report["input_sha256"] = hashlib.sha256(data).hexdigest()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
