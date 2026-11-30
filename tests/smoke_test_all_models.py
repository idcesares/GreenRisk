"""Optional smoke tests for all pinned model adapters."""

import json
import sys

import pytest

TEST_PARAGRAPH = (
    "We are committed to achieving net-zero greenhouse gas emissions across "
    "our entire value chain by 2050. Our sustainability strategy places "
    "climate action at the core of our business, creating long-term value "
    "for shareholders while contributing to a more sustainable future."
)


@pytest.mark.model
def test_all_pinned_models_produce_probabilities() -> None:
    from greenrisk.models import MODEL_REGISTRY, score

    for name in MODEL_REGISTRY:
        result = score(name, TEST_PARAGRAPH)
        assert result
        assert all(0.0 <= probability <= 1.0 for probability in result.values())
        assert sum(result.values()) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.model
def test_pinned_text_cli_reports_truncation(monkeypatch, capsys, tmp_path) -> None:
    from greenrisk.cli import main

    provenance = tmp_path / "score.ttl"
    monkeypatch.setattr(
        sys, "argv",
        [
            "greenrisk", "score-text", "--text", TEST_PARAGRAPH * 20, "--gate", "0",
            "--json", "--provenance", str(provenance),
        ],
    )
    main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "scored"
    assert set(payload["input"]["truncated_models"]) == {
        "detector", "specificity", "commitment", "sentiment", "netzero",
    }
    assert provenance.is_file()


if __name__ == "__main__":
    test_all_pinned_models_produce_probabilities()
    print("All pinned model smoke tests passed.")
