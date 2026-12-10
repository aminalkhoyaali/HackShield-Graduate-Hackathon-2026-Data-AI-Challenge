"""Membre 2 - Liaison avec le travail du membre 1.

enrich_store() remplit les blocs `fraud` et `consistency` de l'EvidenceStore.
decide_claim() (membre 1) lit ensuite fraud.score (seuil 0.70) et consistency.status == "consistent".
"""
from typing import Optional, Tuple

from .consistency_auditor import audit_consistency
from .fraud_detector import detect_fraud


def enrich_store(evidence_store: dict, claim: dict, policy: Optional[dict] = None,
                 history: Optional[list] = None) -> Tuple[dict, dict, dict]:
    """Retourne (store enrichi, détail fraude, détail cohérence). Le store d'origine n'est pas modifié.

    claim  : dict du sinistre (claim_loader['claim'])
    policy : dict de la police (claim_loader['policy']) - sert aux dates du contrat
    """
    analysis_claim = dict(claim)
    if policy:
        analysis_claim["policy"] = {**policy, **(claim.get("policy") or {})}
    evidences = evidence_store.get("evidences", [])
    fraud = detect_fraud(analysis_claim, evidences, history)
    audit = audit_consistency(analysis_claim, evidences)
    enriched = dict(evidence_store)
    enriched["fraud"] = {"score": fraud["score"], "signals": fraud["signals"]}
    enriched["consistency"] = {"status": audit["status"], "issues": audit["issues"]}
    return enriched, fraud, audit
