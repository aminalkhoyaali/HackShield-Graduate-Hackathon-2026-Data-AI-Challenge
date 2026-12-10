
import pytest

from app.services.evidence_extractor import build_evidence_store
from app.services.contract_analyzer import analyze_contract


@pytest.mark.parametrize(
    "claim_id",
    [
        "CLM-SYN-001",
        "CLM-SYN-002",
        "CLM-SYN-003",
        "CLM-SYN-004",
    ],
)
def test_contract_analysis(claim_id):
    evidence = build_evidence_store(claim_id)
    result = analyze_contract(claim_id, evidence)

    # Vérifier la présence des résultats
    assert "clause_ids" in result
    assert "applicable_clauses" in result

    # Vérifier que les clauses sont bien identifiées
    assert isinstance(result["clause_ids"], list)
    assert isinstance(result["applicable_clauses"], list)

    # Chaque clause doit avoir un identifiant et un motif
    for clause in result["applicable_clauses"]:
        assert "clause_id" in clause
        assert "reason" in clause

        # L'identifiant doit être présent dans clause_ids
        assert clause["clause_id"] in result["clause_ids"]
