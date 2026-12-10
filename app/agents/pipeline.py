
"""Membre 2 - Liaison entre l'analyse et l'EvidenceStore."""

from typing import Optional, Tuple

from .consistency_auditor import audit_consistency
from .fraud_detector import detect_fraud


def enrich_store(
    evidence_store: dict,
    claim: dict,
    policy: Optional[dict] = None,
    history: Optional[list] = None,
) -> Tuple[dict, dict, dict]:
    """
    Retourne (store enrichi, détail fraude, détail cohérence).

    Le store d'origine n'est jamais modifié.
    """
    analysis_claim = dict(claim)

    if policy:
        analysis_claim["policy"] = {
            **policy,
            **(claim.get("policy") or {}),
        }

    evidences = evidence_store.get("evidences", [])

    fraud = detect_fraud(analysis_claim, evidences, history)
    audit = audit_consistency(analysis_claim, evidences)

    # Conversion du statut de l'auditeur vers le statut autorisé
    # par le schéma officiel EvidenceStore.
    status_mapping = {
        "consistent": "consistent",
        "inconsistent": "inconsistent",
        "incomplete": "ambiguous",
    }

    consistency_status = status_mapping.get(
        audit["status"],
        "ambiguous",
    )

    # Copie pour ne pas modifier le EvidenceStore d'origine.
    enriched = dict(evidence_store)

    enriched["fraud"] = {
        "score": fraud["score"],
        "signals": fraud["signals"],
    }

    enriched["consistency"] = {
        "status": consistency_status,
        "issues": audit["issues"],
    }

    return enriched, fraud, audit
