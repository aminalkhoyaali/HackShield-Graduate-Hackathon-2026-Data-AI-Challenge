
import pytest

from app.services.evidence_extractor import build_evidence_store


@pytest.mark.parametrize(
    "claim_id, has_estimate, has_image",
    [
        ("CLM-SYN-001", True, True),
        ("CLM-SYN-002", False, True),
        ("CLM-SYN-003", True, True),
        ("CLM-SYN-004", True, False),
    ],
)
def test_extraction_quality(claim_id, has_estimate, has_image):

    store = build_evidence_store(claim_id)
    evidences = store["evidences"]

    # Vérifier la déclaration
    declaration = [
        e for e in evidences
        if e["evidence_id"] == "ev-claim-declaration"
    ]
    assert len(declaration) == 1

    # Vérifier l'unicité des identifiants
    ids = [e["evidence_id"] for e in evidences]
    assert len(ids) == len(set(ids))

    # Vérifier le devis
    estimates = [
        e for e in evidences
        if e.get("attributes", {}).get("document_kind")
        == "repair_estimate"
    ]
    assert bool(estimates) == has_estimate

    # Vérifier les images
    images = [
        e for e in evidences
        if e["source_type"] == "image"
    ]
    assert bool(images) == has_image

    # Vérifier la structure générale
    assert store["claim_id"] == claim_id
    assert store["domain"] == "auto"
