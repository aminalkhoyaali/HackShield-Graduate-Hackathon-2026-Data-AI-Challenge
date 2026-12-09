import pytest

from app.services.evidence_extractor import build_evidence_store
from app.services.contract_analyzer import analyze_contract
from app.services.decision_engine import decide_claim


@pytest.mark.parametrize(
    "claim_id, expected_decision, expected_route",
    [
        ("CLM-SYN-001", "covered", "automatic"),
        ("CLM-SYN-002", "undetermined", "human_review"),
        ("CLM-SYN-003", "undetermined", "fraud_review"),
        ("CLM-SYN-004", "not_covered", "automatic"),
    ],
)
def test_complete_pipeline(
    claim_id,
    expected_decision,
    expected_route,
):
    evidence_store = build_evidence_store(claim_id)

    contract_analysis = analyze_contract(
        claim_id,
        evidence_store,
    )

    result = decide_claim(
        claim_id,
        evidence_store,
        contract_analysis,
    )

    assert result["claim_id"] == claim_id
    assert result["coverage_decision"] == expected_decision
    assert result["route"] == expected_route

    available_ids = {
        item["evidence_id"]
        for item in evidence_store["evidences"]
    }

    cited_ids = set(result["citations"]["evidence_ids"])

    assert cited_ids
    assert cited_ids.issubset(available_ids)