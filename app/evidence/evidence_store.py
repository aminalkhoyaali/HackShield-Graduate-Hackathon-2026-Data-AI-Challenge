
import json
from pathlib import Path
from jsonschema import Draft202012Validator


# Racine du projet
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Schéma officiel EvidenceStore
SCHEMA_PATH = PROJECT_ROOT / "contracts" / "evidence-store.schema.json"


def load_schema():
    """Charge le schéma officiel EvidenceStore."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def validate_evidence_store(data: dict):
    """
    Vérifie qu'un EvidenceStore respecte
    le schéma JSON officiel.
    """
    schema = load_schema()
    validator = Draft202012Validator(schema)

    errors = sorted(
        validator.iter_errors(data),
        key=lambda error: list(error.absolute_path)
    )

    if errors:
        messages = [
            f"{list(error.absolute_path)} : {error.message}"
            for error in errors
        ]
        return {
            "valid": False,
            "errors": messages
        }

    return {
        "valid": True,
        "errors": []
    }
