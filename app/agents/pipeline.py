
"""Membre 2 - Liaison entre l'analyse et l'EvidenceStore."""

from typing import Optional, Tuple

from .consistency_auditor import audit_consistency
from .fraud_detector import detect_fraud
from .report_generator import generate_report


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

def analyze_claim(claim_id: str, history: Optional[list] = None) -> dict:
    """Exécute toute la chaîne d'analyse d'un sinistre."""

    from app.evidence.evidence_store import validate_evidence_store
    from app.services.claim_loader import load_claim
    from app.services.contract_analyzer import analyze_contract
    from app.services.decision_engine import decide_claim
    from app.services.evidence_extractor import build_evidence_store

    dossier = load_claim(claim_id)
    store = build_evidence_store(claim_id)

    store, fraud, audit = enrich_store(
        store,
        dossier["claim"],
        dossier["policy"],
        history
    )

    validation = validate_evidence_store(store)

    if not validation["valid"]:
        raise ValueError(
            f"EvidenceStore invalide après enrichissement : {validation['errors']}"
        )

    contract = analyze_contract(claim_id, store)
    decision = decide_claim(claim_id, store, contract)

    report = generate_report(
        dossier["claim"],
        store["evidences"],
        fraud,
        audit,
        contract.get("applicable_clauses"),
        decision
    )

    return {
        "claim_id": claim_id,
        "decision": decision,
        "contract": contract,
        "fraud": fraud,
        "consistency": audit,
        "evidence_store": store,
        "report_markdown": report,
    }


def summarize_claim(claim_id: str) -> dict:
    """Prépare le résumé d'un sinistre pour le dashboard."""

    from app.services.claim_loader import load_claim

    claim = load_claim(claim_id)["claim"]
    incident = claim.get("incident", {})
    result = analyze_claim(claim_id)
    decision = result["decision"]

    return {
        "claim_id": claim_id,
        "incident_type": incident.get("type"),
        "description": incident.get("description"),
        "incident_date": incident.get("date"),
        "amount_eur": claim.get("estimated_amount_eur"),
        "coverage_decision": decision["coverage_decision"],
        "route": decision["route"],
        "fraud_risk": decision["fraud_risk"],
        "payable_amount_eur": decision["payable_amount_eur"],
        "fraud_score": result["fraud"]["score"],
        "consistency_status": result["consistency"]["status"],
        "clause_ids": result["contract"]["clause_ids"],
    }

