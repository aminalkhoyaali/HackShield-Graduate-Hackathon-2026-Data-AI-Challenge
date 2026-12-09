
from app.services.claim_loader import load_claim

result = load_claim("CLM-SYN-001")

print("\n===== SINISTRE =====")
print(result["claim"])

print("\n===== POLICE =====")
print(result["policy"])

print("\n===== PIECES JOINTES =====")
for file in result["attachments"]:
    print(file.name, "->", file.exists())

print("\n===== RESULTAT ATTENDU =====")
print(result["expected"])
