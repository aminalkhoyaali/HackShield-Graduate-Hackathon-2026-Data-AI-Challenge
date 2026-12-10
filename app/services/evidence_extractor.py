
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from app.services.claim_loader import load_claim
from app.evidence.evidence_store import validate_evidence_store


def extract_repair_estimate(path: Path):
    """Extrait les informations d'un devis de réparation."""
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
    """Extrait le titre et la description d'une image SVG."""
    root = ET.parse(path).getroot()
    namespace = {"svg": "http://www.w3.org/2000/svg"}

    title = root.findtext("svg:title", default="", namespaces=namespace)
    description = root.findtext("svg:desc", default="", namespaces=namespace)

    return {
        "title": title.strip(),
        "description": description.strip(),
    }


def build_evidence_store(claim_id: str):
    """Construit un EvidenceStore à partir d'un dossier de sinistre."""

    dossier = load_claim(claim_id)
    claim = dossier["claim"]
    incident = claim["incident"]

    evidences = []
    issues = []
    fraud_signals = []

    estimate = None
    images = []

    # 1. Preuve issue de la déclaration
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

    # 2. Parcours de toutes les pièces jointes
    for path in dossier["attachments"]:

        if not path.exists():
            issues.append(f"Pièce jointe introuvable : {path.name}")
            continue

        suffix = path.suffix.lower()

        # Extraction du devis texte
        if path.name == "repair-estimate.txt" or suffix == ".txt":
            try:
                estimate = extract_repair_estimate(path)

                evidences.append({
                    "evidence_id": "ev-repair-estimate",
                    # Le schéma fourni ne prévoit pas le type "text".
                    # On utilise "form" et on précise document_kind.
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
                issues.append(f"Extraction du devis impossible : {error}")

        # Extraction des images SVG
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
                    "claim": (
                        f"Image {path.name} : {image['description']}"
                    ),
                    "confidence": 0.95,
                    "attributes": {
                        "format": "SVG",
                        **image,
                    },
                })

            except (ET.ParseError, OSError) as error:
                issues.append(
                    f"Lecture de l'image {path.name} impossible : {error}"
                )

        else:
            issues.append(
                f"Format de pièce jointe non pris en charge : {path.name}"
            )

    # 3. Vérification de la présence des pièces
    if estimate is None:
        issues.append("Le devis de réparation est absent ou illisible.")

    if not images:
        issues.append("Aucune image du dommage n'est disponible.")

    # 4. Comparaison du montant déclaré et du devis
    amount_difference = None

    if estimate and estimate["amount"] is not None:
        declared_amount = float(claim["estimated_amount_eur"])
        estimate_amount = float(estimate["amount"])

        amount_difference = abs(declared_amount - estimate_amount)

        if amount_difference > 0:
            issues.append(
                f"Écart de montant : déclaration = {declared_amount:.2f} EUR, "
                f"devis = {estimate_amount:.2f} EUR."
            )
            fraud_signals.append("amount_mismatch")

    # 5. Vérification chronologique
    date_contradiction = False

    if estimate and estimate["date"]:
        if estimate["date"] < incident["date"]:
            date_contradiction = True
            issues.append(
                "La date du devis est antérieure à la date de l'incident."
            )
            fraud_signals.append("estimate_before_incident")

    # 6. Vérification descriptive simple des images
    image_text = " ".join(
        (img["title"] + " " + img["description"]).lower()
        for img in images
    )

    if (
        incident["type"] == "collision"
        and "intact" in image_text
    ):
        issues.append(
            "L'image décrit une zone intacte alors qu'une collision est déclarée."
        )

    # 7. Score de fraude explicable
    # Un écart de montant seul n'est pas une preuve de fraude.
    fraud_score = 0.0

    if amount_difference is not None and amount_difference > 0:
        fraud_score = 0.15

    if (
        estimate
        and estimate["amount"]
        and float(claim["estimated_amount_eur"]) >= 3 * estimate["amount"]
        and date_contradiction
    ):
        fraud_score = 0.85

    if date_contradiction and fraud_score < 0.85:
        fraud_score = 0.40

    # 8. Statut de cohérence
    if fraud_score >= 0.70:
        consistency_status = "inconsistent"
    elif issues:
        consistency_status = "ambiguous"
    else:
        consistency_status = "consistent"

    # 9. Construction du EvidenceStore
    evidence_store = {
        "claim_id": claim_id,
        "domain": "auto",
        "evidences": evidences,
        "fraud": {
            "score": fraud_score,
            "signals": fraud_signals,
        },
        "consistency": {
            "status": consistency_status,
            "issues": issues,
        },
    }

    # 10. Validation avec le schéma officiel
    validation = validate_evidence_store(evidence_store)

    if not validation["valid"]:
        raise ValueError(
            f"EvidenceStore invalide : {validation['errors']}"
        )

    return evidence_store
