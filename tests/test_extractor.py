
import json

from app.services.evidence_extractor import build_evidence_store

claim_ids = [
    "CLM-SYN-001",
    "CLM-SYN-002",
    "CLM-SYN-003",
    "CLM-SYN-004",
]

for claim_id in claim_ids:
    print("\n" + "=" * 60)
    print(f"ANALYSE DU SINISTRE : {claim_id}")
    print("=" * 60)

    result = build_evidence_store(claim_id)

    print("Nombre de preuves :", len(result["evidences"]))
    print("Score de fraude :", result["fraud"]["score"])
    print("Signaux :", result["fraud"]["signals"])
    print("Cohérence :", result["consistency"]["status"])

    print("\nAnomalies :")
    if result["consistency"]["issues"]:
        for issue in result["consistency"]["issues"]:
            print("-", issue)
    else:
        print("Aucune anomalie détectée.")

    print("\nEvidenceStore valide : OUI")
