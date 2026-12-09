
from app.services.claim_loader import load_claim


def test_load_claim_001():
    result = load_claim("CLM-SYN-001")

    assert result["claim"]["claim_id"] == "CLM-SYN-001"
    assert result["policy"]["policy_id"] == "POL-SYN-AUTO-001"

    assert result["expected"]["coverage_decision"] == "covered"
    assert result["expected"]["route"] == "automatic"
    assert result["expected"]["fraud_risk"] == "low"

    assert len(result["attachments"]) == 2

    for attachment in result["attachments"]:
        assert attachment.exists(), f"Fichier manquant : {attachment}"


def test_unknown_claim():
    try:
        load_claim("CLM-UNKNOWN")
        assert False, "Une erreur aurait dû être déclenchée"
    except ValueError:
        assert True
