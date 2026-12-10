
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "synthetic-dataset"


def load_json(filename):
    """Charge un fichier JSON du jeu de données."""
    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_claim(claim_id):
    """Charge un sinistre, sa police et son résultat attendu."""

    claims = load_json("claims.json")
    policies = load_json("policies.json")
    expected_results = load_json("expected-results.json")

    claim = next(
        (item for item in claims if item["claim_id"] == claim_id),
        None
    )

    if claim is None:
        raise ValueError(f"Sinistre introuvable : {claim_id}")

    policy = next(
        (
            item for item in policies
            if item["policy_id"] == claim["policy_id"]
        ),
        None
    )

    if policy is None:
        raise ValueError(
            f"Police introuvable : {claim['policy_id']}"
        )

    expected = next(
        (
            item for item in expected_results
            if item["claim_id"] == claim_id
        ),
        None
    )

    # Les pièces sont référencées relativement au dossier synthetic-dataset.
    attachments = [
        (DATA_DIR / attachment).resolve()
        for attachment in claim["attachments"]
    ]

    return {
        "claim": claim,
        "policy": policy,
        "expected": expected,
        "attachments": attachments
    }
