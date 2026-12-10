"""Membre 2 - Liaison avec le travail du membre 1.

enrich_store()  : remplit les blocs `fraud` et `consistency` de l'EvidenceStore.
analyze_claim() : exécute toute la chaîne pour un claim_id du jeu synthétique.

Ordre obligatoire : enrich_store AVANT analyze_contract, car contract_analyzer lit
fraud.score (C-04) et consistency.status / issues (C-03, C-05).
"""
from typing import Optional, Tuple

from .consistency_auditor import audit_consistency
from .fraud_detector import detect_fraud
from .report_generator import generate_report


def enrich_store(evidence_store: dict, claim: dict, policy: Optional[dict] = None,
                 history: Optional[list] = None) -> Tuple[dict, dict, dict]:
    """Retourne (store enrichi, détail fraude, détail cohérence). Le store d'origine n'est pas modifié."""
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


def analyze_claim(claim_id: str, history: Optional[list] = None) -> dict:
    """Chaîne complète : chargement, preuves, fraude/cohérence, clauses, décision, rapport."""
    # imports ici pour que les modules de fraude restent testables seuls
    from app.evidence.evidence_store import validate_evidence_store
    from app.services.claim_loader import load_claim
    from app.services.contract_analyzer import analyze_contract
    from app.services.decision_engine import decide_claim
    from app.services.evidence_extractor import build_evidence_store

    dossier = load_claim(claim_id)
    store = build_evidence_store(claim_id)
    store, fraud, audit = enrich_store(store, dossier["claim"], dossier["policy"], history)

    validation = validate_evidence_store(store)
    if not validation["valid"]:
        raise ValueError(f"EvidenceStore invalide après enrichissement : {validation['errors']}")

    contract = analyze_contract(claim_id, store)
    decision = decide_claim(claim_id, store, contract)
    report = generate_report(dossier["claim"], store["evidences"], fraud, audit,
                             contract.get("applicable_clauses"), decision)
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
    """Résumé d'un sinistre pour le tableau de bord (une ligne par dossier)."""
    from app.services.claim_loader import load_claim

    claim = load_claim(claim_id)["claim"]
    incident = claim.get("incident", {})
    result = analyze_claim(claim_id)
    d = result["decision"]
    return {
        "claim_id": claim_id,
        "incident_type": incident.get("type"),
        "description": incident.get("description"),
        "incident_date": incident.get("date"),
        "amount_eur": claim.get("estimated_amount_eur"),
        "coverage_decision": d["coverage_decision"],
        "route": d["route"],
        "fraud_risk": d["fraud_risk"],
        "payable_amount_eur": d["payable_amount_eur"],
        "fraud_score": result["fraud"]["score"],
        "consistency_status": result["consistency"]["status"],
        "clause_ids": result["contract"]["clause_ids"],
    }
