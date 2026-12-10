"""Chaîne complète avec fraude/cohérence du membre 2 : les 4 sinistres du jeu synthétique."""
import pytest

from app.agents.pipeline import analyze_claim


@pytest.mark.parametrize("claim_id, decision, route, clauses, status", [
    ("CLM-SYN-001", "covered", "automatic", {"C-01", "C-05"}, "consistent"),
    ("CLM-SYN-002", "undetermined", "human_review", {"C-01", "C-03"}, None),
    ("CLM-SYN-003", "undetermined", "fraud_review", {"C-01", "C-04"}, None),
    ("CLM-SYN-004", "not_covered", "automatic", {"C-02"}, None),
])
def test_member2_full_chain(claim_id, decision, route, clauses, status):
    r = analyze_claim(claim_id)
    assert r["decision"]["coverage_decision"] == decision
    assert r["decision"]["route"] == route
    assert set(r["contract"]["clause_ids"]) == clauses
    if status:
        assert r["consistency"]["status"] == status
    ids = {e["evidence_id"] for e in r["evidence_store"]["evidences"]}
    assert set(r["decision"]["citations"]["evidence_ids"]) <= ids
    assert "Rapport d'analyse" in r["report_markdown"]
