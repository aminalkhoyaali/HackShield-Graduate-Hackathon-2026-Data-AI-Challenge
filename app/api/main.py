"""Membre 2 - API FastAPI. Lancer : uvicorn app.api.main:app --reload  puis http://127.0.0.1:8000/docs"""
import json
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.agents.consistency_auditor import audit_consistency
from app.agents.fraud_detector import detect_fraud
from app.agents.report_generator import generate_report, merge_route

app = FastAPI(title="HackShield - Agent d'évaluation de sinistres auto", version="0.1.0")
SAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample-claim"


class AnalyzeRequest(BaseModel):
    claim: dict[str, Any]
    evidence: list[dict[str, Any]] = Field(default_factory=list)   # sortie du membre 1 (evidence_extractor)
    clauses: list[dict[str, Any]] = Field(default_factory=list)    # sortie du membre 1 (contract_analyzer)
    decision: Optional[dict[str, Any]] = None                      # sortie du membre 1 (decision_engine)
    history: list[dict[str, Any]] = Field(default_factory=list)    # autres sinistres connus


def run_analysis(req: AnalyzeRequest) -> dict:
    fraud = detect_fraud(req.claim, req.evidence, req.history)
    audit = audit_consistency(req.claim, req.evidence)
    return {
        "claim_id": fraud["claim_id"],
        "final_route": merge_route(req.decision, fraud, audit),
        "fraud": fraud,
        "consistency": audit,
        "report_markdown": generate_report(req.claim, req.evidence, fraud, audit, req.clauses, req.decision),
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    return run_analysis(req)


@app.get("/analyze/sample")
def analyze_sample():
    """Analyse le sinistre de démonstration data/sample-claim/ (fonctionne sans VehiDE)."""
    try:
        claim = json.loads((SAMPLE_DIR / "claim.json").read_text(encoding="utf-8"))
        store_path = SAMPLE_DIR / "expected-evidence-store.json"
        store = json.loads(store_path.read_text(encoding="utf-8")) if store_path.exists() else []
    except FileNotFoundError:
        raise HTTPException(404, "data/sample-claim/claim.json introuvable")
    evidence = store if isinstance(store, list) else store.get("evidences", store.get("evidence", store.get("items", [])))
    return run_analysis(AnalyzeRequest(claim=claim, evidence=evidence))
