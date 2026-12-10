
import pytest

from app.services.evidence_extractor import build_evidence_store
from app.services.claim_loader import load_claim
from app.services.contract_analyzer import analyze_contract
from app.services.decision_engine import decide_claim
from app.agents.pipeline import enrich_store


@pytest.mark.parametrize(
    "claim_id, expected_decision, expected_route, expected_clauses",
    [
        ("CLM-SYN-001", "covered", "automatic", ["C-01", "C-05"]),
        ("CLM-SYN-002", "undetermined", "human_review", ["C-01", "C-03"]),
        ("CLM-SYN-003", "undetermined", "fraud_review", ["C-01", "C-04"]),
        ("CLM-SYN-004", "not_covered", "automatic", ["C-02"]),
    ],
)
def test_complete_pipeline(
    claim_id, expected_decision, expected_route, expected_clauses
):
    # 1. Extraction des preuves
    evidence_store = build_evidence_store(claim_id)

    # 2. Chargement des informations du sinistre
    dossier = load_claim(claim_id)

    # 3. Analyse de fraude et de cohérence (Membre 2)
    evidence_store, fraud, audit = enrich_store(
        evidence_store,
        dossier["claim"],
        dossier.get("policy"),
    )

    # 4. Analyse du contrat
    contract_analysis = analyze_contract(claim_id, evidence_store)

    # 5. Décision finale
    result = decide_claim(claim_id, evidence_store, contract_analysis)

    assert result["claim_id"] == claim_id
    assert result["coverage_decision"] == expected_decision
    assert result["route"] == expected_route

    assert set(contract_analysis["clause_ids"]) == set(expected_clauses)

    available_ids = {
        item["evidence_id"] for item in evidence_store["evidences"]
    }
    cited_ids = set(result["citations"]["evidence_ids"])

    assert cited_ids
    assert cited_ids.issubset(available_ids)

    cited_clauses = set(result["citations"]["clause_ids"])
    assert cited_clauses.issubset(set(contract_analysis["clause_ids"]))
