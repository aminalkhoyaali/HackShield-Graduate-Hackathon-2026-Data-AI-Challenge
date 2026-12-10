"""Membre 2 - API FastAPI. Lancer : uvicorn app.api.main:app --reload  puis http://127.0.0.1:8000/docs"""
import json
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agents.consistency_auditor import audit_consistency
from app.agents.fraud_detector import detect_fraud
from app.agents.pipeline import analyze_claim, summarize_claim
from app.agents.report_generator import generate_report, merge_route

app = FastAPI(title="HackShield - Agent d'évaluation de sinistres auto", version="0.1.0")
# Autorise le frontend React (Vite : port 5173) à appeler l'API depuis le navigateur
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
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


@app.get("/claims")
def list_claims():
    """Liste les sinistres du jeu synthétique (data/synthetic-dataset/claims.json)."""
    path = SAMPLE_DIR.parent / "synthetic-dataset" / "claims.json"
    try:
        return [c["claim_id"] for c in json.loads(path.read_text(encoding="utf-8"))]
    except FileNotFoundError:
        raise HTTPException(404, "claims.json introuvable")


@app.get("/claims/{claim_id}/analysis")
def analyze_known_claim(claim_id: str):
    """Chaîne complète sur un sinistre du jeu synthétique : preuves, fraude, cohérence, clauses, décision, rapport."""
    try:
        return analyze_claim(claim_id)
    except ValueError as error:
        raise HTTPException(404, str(error))


@app.get("/claims/summary")
def claims_summary():
    """Une ligne par sinistre du jeu synthétique : alimente le tableau de bord du frontend."""
    path = SAMPLE_DIR.parent / "synthetic-dataset" / "claims.json"
    try:
        ids = [c["claim_id"] for c in json.loads(path.read_text(encoding="utf-8"))]
    except FileNotFoundError:
        raise HTTPException(404, "claims.json introuvable")
    try:
        return [summarize_claim(cid) for cid in ids]
    except ValueError as error:
        raise HTTPException(500, str(error))
