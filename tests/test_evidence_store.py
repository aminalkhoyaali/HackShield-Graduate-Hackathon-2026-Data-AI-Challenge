
from app.evidence.evidence_store import validate_evidence_store


def test_valid_evidence_store():
    data = {
        "claim_id": "CLM-SYN-001",
        "domain": "auto",
        "evidences": [
            {
                "evidence_id": "ev-damage-front",
                "source_type": "image",
                "source_ref": "damage-front-bumper.svg",
                "claim": "Dommage visible sur le pare-chocs avant",
                "confidence": 0.95,
                "attributes": {}
            }
        ],
        "fraud": {
            "score": 0.1,
            "signals": []
        },
        "consistency": {
            "status": "consistent",
            "issues": []
        }
    }

    result = validate_evidence_store(data)
    assert result["valid"] is True


def test_invalid_evidence_store():
    data = {
        "claim_id": "CLM-SYN-001",
        "domain": "auto",
        "evidences": [],
        "fraud": {
            "score": 1.5,
            "signals": []
        },
        "consistency": {
            "status": "consistent",
            "issues": []
        }
    }

    result = validate_evidence_store(data)
    assert result["valid"] is False
