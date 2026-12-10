"""Intégration : mes modules (fraude/cohérence) + decide_claim du membre 1."""
import copy
import json
from pathlib import Path

from app.agents.pipeline import enrich_store
from app.services.decision_engine import decide_claim

FIX = Path(__file__).parent / "fixtures"
CLAIM = json.loads((FIX / "claim.json").read_text(encoding="utf-8"))
STORE = json.loads((FIX / "expected-evidence-store.json").read_text(encoding="utf-8"))
STORE["evidences"].append({
    "evidence_id": "ev-form-amount", "source_type": "form", "source_ref": "claim.json#/incident/estimated_amount_eur",
    "claim": "Le montant declare est 1850 EUR.", "confidence": 1, "attributes": {"estimated_amount_eur": 1850}})
for k in ("fraud", "consistency"):
    STORE.pop(k, None)


def test_clean_claim_is_covered_automatically():
    store, fraud, audit = enrich_store(STORE, CLAIM)
    assert store["fraud"]["score"] < 0.3 and store["consistency"]["status"] == "consistent"
    d = decide_claim("CLM-DEMO-001", store, {"claim_id": "CLM-DEMO-001", "clause_ids": ["C-01", "C-05"], "deductible_eur": 300})
    assert d["coverage_decision"] == "covered" and d["route"] == "automatic" and d["payable_amount_eur"] == 1550


def test_suspicious_claim_goes_to_fraud_review():
    claim = copy.deepcopy(CLAIM)
    claim["declared_at"] = "2027-02-20T09:00:00Z"
    claim["incident"]["estimated_amount_eur"] = 9800
    claim["incident"]["description"] = "Choc avant sur le pare-chocs."
    claim["previous_claims_12m"] = 3
    store, fraud, audit = enrich_store(STORE, claim)
    assert store["fraud"]["score"] >= 0.70 and store["consistency"]["status"] == "inconsistent"
    d = decide_claim("CLM-DEMO-001", store, {"claim_id": "CLM-DEMO-001", "clause_ids": ["C-01", "C-04"], "deductible_eur": 300})
    assert d["route"] == "fraud_review" and d["citations"]["clause_ids"] == ["C-01", "C-04"]


def test_enrich_does_not_mutate_input():
    before = json.dumps(STORE, sort_keys=True)
    enrich_store(STORE, CLAIM)
    assert json.dumps(STORE, sort_keys=True) == before
