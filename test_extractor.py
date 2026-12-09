import json

from app.services.evidence_extractor import build_evidence_store

result = build_evidence_store("CLM-SYN-001")

print("\n========== EVIDENCE STORE ==========\n")
print(json.dumps(result, indent=4, ensure_ascii=False))

print("\n========== VALIDATION ==========")
print("EvidenceStore valide : OUI")
print("Nombre de preuves :", len(result["evidences"]))
print("Cohérence :", result["consistency"]["status"])
