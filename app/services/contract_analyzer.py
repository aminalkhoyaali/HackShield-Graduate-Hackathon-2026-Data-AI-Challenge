
import re
from pathlib import Path

from app.services.claim_loader import load_claim


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONTRACT_PATH = (
    PROJECT_ROOT
    / "data"
    / "synthetic-dataset"
    / "contracts"
    / "auto-policy-synthetic.md"
)


def load_contract_clauses():
    """Charge les clauses C-01 a C-05 depuis le contrat Markdown."""
    text = CONTRACT_PATH.read_text(encoding="utf-8")

    pattern = (
        r"## Clause (C-\d{2}) - (.+?)\n\n"
        r"(.*?)(?=\n## Clause|\Z)"
    )

    matches = re.findall(pattern, text, flags=re.DOTALL)

    clauses = {}

    for clause_id, title, description in matches:
        clauses[clause_id] = {
            "clause_id": clause_id,
            "title": title.strip(),
            "description": description.strip(),
        }

    return clauses


def analyze_contract(claim_id: str, evidence_store: dict):
    """
    Identifie les clauses applicables.
    La decision finale sera prise par decision_engine.py.
    """

    dossier = load_claim(claim_id)
    claim = dossier["claim"]
    policy = dossier["policy"]

    incident = claim["incident"]
    clauses = load_contract_clauses()

    applicable = []

    def add_clause(clause_id, reason):
        if clause_id in clauses:
            if clause_id not in [c["clause_id"] for c in applicable]:
                applicable.append({
                    **clauses[clause_id],
                    "reason": reason,
                })

    incident_type = incident["type"]
    incident_date = incident["date"]

    policy_is_valid = (
        policy["effective_from"]
        <= incident_date
        <= policy["effective_to"]
    )

    has_collision_coverage = (
        "collision_damage" in policy["coverage"]
    )

    # C-01 : collision couverte pendant la validite du contrat
    if (
        incident_type == "collision"
        and policy_is_valid
        and has_collision_coverage
    ):
        add_clause(
            "C-01",
            "Collision declaree pendant la periode de validite "
            "avec garantie collision_damage."
        )

    # C-02 : panne mecanique sans collision assuree
    if (
        incident_type == "mechanical_failure"
        and not has_collision_coverage
    ):
        add_clause(
            "C-02",
            "Panne mecanique sans collision et sans garantie "
            "collision_damage dans la police."
        )

    issues = evidence_store["consistency"]["issues"]

    # C-03 : uniquement une preuve reellement manquante ou illisible.
    # Une contradiction de date ou de montant ne signifie pas
    # qu'un document est absent.
    missing_evidence = any(
        any(
            term in issue.lower()
            for term in [
                "absent",
                "introuvable",
                "illisible",
                "aucune image",
                "aucun document",
                "piece manquante",
            ]
        )
        for issue in issues
    )

    # Une exclusion deja identifiee par C-02 ne declenche pas
    # une revue humaine pour une image manquante.
    if (
        incident_type == "collision"
        and missing_evidence
    ):
        add_clause(
            "C-03",
            "Une preuve necessaire du dommage est absente "
            "ou illisible : une revue humaine est requise."
        )

    # C-04 : contradictions importantes
    fraud_score = evidence_store["fraud"]["score"]

    if fraud_score >= 0.70:
        add_clause(
            "C-04",
            "Des contradictions importantes necessitent "
            "une revue fraude."
        )

    # C-05 : application de la franchise
    if (
        incident_type == "collision"
        and "C-01" in [c["clause_id"] for c in applicable]
        and evidence_store["consistency"]["status"] == "consistent"
    ):
        add_clause(
            "C-05",
            f"Franchise contractuelle de "
            f"{policy['deductible_eur']} EUR."
        )

    return {
        "claim_id": claim_id,
        "policy_id": policy["policy_id"],
        "policy_valid": policy_is_valid,
        "deductible_eur": policy["deductible_eur"],
        "applicable_clauses": applicable,
        "clause_ids": [c["clause_id"] for c in applicable],
    }
