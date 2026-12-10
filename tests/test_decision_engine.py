
import json
from pathlib import Path

import pytest

from app.services.evidence_extractor import build_evidence_store
from app.services.contract_analyzer import analyze_contract
from app.services.decision_engine import decide_claim


PROJECT_ROOT = Path(__file__).resolve().parents[1]

with open(
    PROJECT_ROOT / "data" / "synthetic-dataset" / "expected-results.json",
    encoding="utf-8",
) as file:
    EXPECTED_RESULTS = json.load(file)


@pytest.mark.parametrize(
    "expected",
    EXPECTED_RESULTS,
    ids=[item["claim_id"] for item in EXPECTED_RESULTS],
)
def test_decision_engine(expected):
    claim_id = expected["claim_id"]

    evidence = build_evidence_store(claim_id)
    contract = analyze_contract(claim_id, evidence)

    result = decide_claim(claim_id, evidence, contract)

    assert result["coverage_decision"] == expected["coverage_decision"]
    assert result["route"] == expected["route"]
    assert result["fraud_risk"] == expected["fraud_risk"]

    # Vérifier les clauses obligatoires
    for clause_id in expected["required_citations"]:
        assert clause_id in result["citations"]["clause_ids"]

    # Vérifier que les preuves citées existent
    available_ids = {
        item["evidence_id"] for item in evidence["evidences"]
    }

    assert result["citations"]["evidence_ids"]
    assert set(result["citations"]["evidence_ids"]).issubset(available_ids)

