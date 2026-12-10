import re
import xml.etree.ElementTree as ET
from pathlib import Path

from app.services.claim_loader import load_claim
from app.evidence.evidence_store import validate_evidence_store


def extract_repair_estimate(path: Path):
    """Extrait les informations présentes dans un devis de réparation."""
    text = path.read_text(encoding="utf-8")

    def extract(pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else None

    amount = extract(r"Montant total TTC:\s*([0-9]+(?:[.,][0-9]+)?)")

    return {
        "reference": extract(r"Reference:\s*(.+)"),
        "vehicle": extract(r"Vehicule:\s*(.+)"),
        "zone": extract(r"Zone:\s*(.+)"),
        "amount": float(amount.replace(",", ".")) if amount else None,
        "date": extract(r"Date du devis:\s*(\d{4}-\d{2}-\d{2})"),
    }


def extract_svg_description(path: Path):
    """Extrait le titre et la description textuelle d'une image SVG."""
    root = ET.parse(path).getroot()
    namespace = {"svg": "http://www.w3.org/2000/svg"}

    title = root.findtext("svg:title", default="", namespaces=namespace)
    description = root.findtext("svg:desc", default="", namespaces=namespace)

    return {
        "title": title.strip(),
        "description": description.strip(),
    }


def build_evidence_store(claim_id: str):
    """
    Construit un EvidenceStore à partir des pièces d'un sinistre.

    Cette fonction réalise uniquement l'extraction des preuves.
    La fraude et la cohérence seront évaluées séparément par pipeline.py.
    """
    dossier = load_claim(claim_id)
    claim = dossier["claim"]
    incident = claim["incident"]

    evidences = []
    extraction_warnings = []
    images = []
    estimate = None

    # 1. Extraction de la déclaration du sinistre
    evidences.append({
        "evidence_id": "ev-claim-declaration",
        "source_type": "form",
        "source_ref": "synthetic-dataset/claims.json",
        "claim": (
            f"Le sinistre {claim_id} concerne un incident de type "
            f"{incident['type']} déclaré le {incident['date']}. "
            f"Description : {incident['description']}"
        ),
        "confidence": 1.0,
        "attributes": {
            "incident_type": incident["type"],
            "incident_date": incident["date"],
            "incident_description": incident["description"],
            "estimated_amount_eur": claim["estimated_amount_eur"],
            "policy_id": claim["policy_id"],
        },
    })

    # 2. Extraction des pièces jointes
    for path in dossier["attachments"]:

        if not path.exists():
            extraction_warnings.append(
                f"Pièce jointe introuvable : {path.name}"
            )
            continue

        suffix = path.suffix.lower()

        # Extraction du devis
        if path.name == "repair-estimate.txt" or suffix == ".txt":
            try:
                estimate = extract_repair_estimate(path)

                evidences.append({
                    "evidence_id": "ev-repair-estimate",
                    "source_type": "form",
                    "source_ref": f"sample-claim/{path.name}",
                    "claim": (
                        f"Le devis {estimate['reference']} indique "
                        f"un montant de {estimate['amount']} EUR TTC "
                        f"pour : {estimate['zone']}."
                    ),
                    "confidence": 0.99,
                    "attributes": {
                        "document_kind": "repair_estimate",
                        **estimate,
                    },
                })

            except (OSError, UnicodeDecodeError, ValueError) as error:
                extraction_warnings.append(
                    f"Extraction du devis impossible : {error}"
                )

        # Extraction des informations textuelles des images SVG
        elif suffix == ".svg":
            try:
                image = extract_svg_description(path)

                images.append({
                    "file": path.name,
                    **image,
                })

                evidences.append({
                    "evidence_id": f"ev-image-{len(images)}",
                    "source_type": "image",
                    "source_ref": f"sample-claim/{path.name}",
                    "claim": f"Image {path.name} : {image['description']}",
                    "confidence": 0.95,
                    "attributes": {
                        "format": "SVG",
                        **image,
                    },
                })

            except (ET.ParseError, OSError) as error:
                extraction_warnings.append(
                    f"Lecture de l'image {path.name} impossible : {error}"
                )

        else:
            extraction_warnings.append(
                f"Format de pièce jointe non pris en charge : {path.name}"
            )

    # 3. Informations sur les pièces extraites
    # Ces informations décrivent la qualité de l'extraction.
    # Elles ne constituent pas une décision de fraude ou de cohérence.
    if estimate is None:
        extraction_warnings.append(
            "Le devis de réparation est absent ou illisible."
        )

    if not images:
        extraction_warnings.append(
            "Aucune image du dommage n'est disponible."
        )

    # 4. Construction de l'EvidenceStore
    evidence_store = {
        "claim_id": claim_id,
        "domain": "auto",
        "evidences": evidences,

        # Valeurs neutres temporaires obligatoires pour respecter le schéma.
        # Elles seront remplacées par pipeline.enrich_store().
        "fraud": {
            "score": 0.0,
            "signals": [],
        },
        "consistency": {
            "status": "ambiguous",
            "issues": [],
        },

        # Informations techniques sur l'extraction, distinctes de l'audit.
        "extraction_warnings": extraction_warnings,
    }

    # 5. Validation selon le schéma officiel
    validation = validate_evidence_store(evidence_store)

    if not validation["valid"]:
        raise ValueError(
            f"EvidenceStore invalide : {validation['errors']}"
        )

    return evidence_store