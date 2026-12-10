"""Affiche, pour chaque sinistre du jeu synthétique, ce que calculent les modules du membre 2.
Usage (depuis la racine du projet) :  python scripts/show_member2.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.agents.pipeline import analyze_claim  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "synthetic-dataset"
expected = {e["claim_id"]: e for e in json.loads((DATA / "expected-results.json").read_text(encoding="utf-8"))}

for item in json.loads((DATA / "claims.json").read_text(encoding="utf-8")):
    cid = item["claim_id"]
    r = analyze_claim(cid)
    d, e = r["decision"], expected.get(cid, {})
    ok = (d["coverage_decision"] == e.get("coverage_decision") and d["route"] == e.get("route"))
    print(f"\n=== {cid}  {'OK' if ok else 'ECART'} ===")
    print(f"decision : {d['coverage_decision']} / {d['route']}   (attendu : {e.get('coverage_decision')} / {e.get('route')})")
    print(f"clauses  : {r['contract']['clause_ids']}")
    print(f"fraude   : {r['fraud']['score']}  ->  {r['fraud']['signals']}")
    print(f"coherence: {r['consistency']['status']}  ->  {r['consistency']['issues']}")
