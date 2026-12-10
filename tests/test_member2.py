import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient

import app.api.main as main
from app.agents.consistency_auditor import audit_consistency
from app.agents.fraud_detector import detect_fraud

FIX = Path(__file__).parent / "fixtures"
CLAIM = json.loads((FIX / "claim.json").read_text(encoding="utf-8"))
EVID = json.loads((FIX / "expected-evidence-store.json").read_text(encoding="utf-8"))["evidences"]


def test_demo_claim_is_clean():
    f = detect_fraud(CLAIM, EVID)
    a = audit_consistency(CLAIM, EVID)
    assert f["level"] == "low" and f["route_hint"] == "automatic"
    assert a["status"] == "consistent" and a["issues"] == []


def test_suspicious_variant_is_flagged():
    claim = copy.deepcopy(CLAIM)
    claim["declared_at"] = "2027-02-20T09:00:00Z"            # déclaration très tardive
    claim["incident"]["description"] = "Choc avant sur le pare-chocs."  # zone déclarée : avant (photo = saine)
    claim["incident"]["estimated_amount_eur"] = 5000          # écart avec le devis (1850)
    claim["previous_claims_12m"] = 3
    f = detect_fraud(claim, EVID)
    a = audit_consistency(claim, EVID)
    assert f["level"] == "high" and f["route_hint"] == "fraud_review"
    assert all(s["explanation"] for s in f["signal_details"])
    assert a["status"] == "inconsistent"
    assert any(c["code"] == "C-05" and c["severity"] == "high" for c in a["contradictions"])


def test_missing_photos_and_estimate():
    a = audit_consistency({"claim_id": "X", "incident": {"date": "2026-11-17", "description": "Choc."}}, [])
    assert a["status"] == "incomplete" and set(a["missing_documents"]) == {"estimate", "photos"}


def test_api_sample_and_analyze(monkeypatch):
    monkeypatch.setattr(main, "SAMPLE_DIR", FIX)
    c = TestClient(main.app)
    body = c.get("/analyze/sample").json()
    assert body["final_route"] == "automatic" and body["consistency"]["status"] == "consistent"
    res = c.post("/analyze", json={"claim": CLAIM, "evidence": EVID})
    assert res.status_code == 200 and "Rapport d'analyse" in res.json()["report_markdown"]
