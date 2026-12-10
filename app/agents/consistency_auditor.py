"""Membre 2 - Auditeur de cohérence : contradictions + pièces manquantes."""
import re

from .utils import (claim_dates, claim_plate, claim_text, declared_amount, declared_zones, documents_given,
                    estimate_total, evidence_id, evidence_of, fields, image_zones, parse_date, pick)

AMOUNT_GAP_RATIO = 1.25
POLICE_WORDS = re.compile(r"\b(vol|vole|vandalisme|vandal|theft|stolen|tiers|third)\b")


def _c(code, severity, message, refs=None):
    return {"code": code, "severity": severity, "message": message, "evidence_refs": refs or []}


def audit_consistency(claim: dict, evidence: list) -> dict:
    incident, report, _, _ = claim_dates(claim)
    estimates = evidence_of(evidence, "estimate")
    images = evidence_of(evidence, "image")
    est_refs = [evidence_id(e) for e in estimates]
    img_refs = [evidence_id(e) for e in images]
    out = []

    # C-01 ordre des dates
    if incident and report and report < incident:
        out.append(_c("C-01", "high", "La date de déclaration précède la date de l'incident."))

    # C-01b date du formulaire (preuve) différente de la date du claim
    for e in evidence_of(evidence, "form"):
        d = parse_date(pick(fields(e), "incident_date"))
        if d and incident and d != incident:
            out.append(_c("C-01", "high", f"Date d'incident du formulaire ({d}) ≠ date du dossier ({incident}).", [evidence_id(e)]))

    # C-02 devis antérieur à l'incident
    for e in estimates:
        d = parse_date(pick(fields(e), "date", "estimate_date", "issued_at"))
        if d and incident and d < incident:
            out.append(_c("C-02", "high", f"Le devis ({d}) est antérieur à l'incident ({incident}).", [evidence_id(e)]))

    # C-03 plaque différente
    plate = claim_plate(claim)
    if plate:
        for e in estimates + images:
            p = pick(fields(e), "vehicle_plate", "plate", "license_plate")
            if p and str(p).replace(" ", "").upper() != str(plate).replace(" ", "").upper():
                out.append(_c("C-03", "high", f"Plaque {p} sur la pièce ≠ plaque déclarée {plate}.", [evidence_id(e)]))

    # C-04 écart de montant
    declared, total = declared_amount(claim, evidence), estimate_total(evidence)
    if declared and total and max(declared, total) / min(declared, total) > AMOUNT_GAP_RATIO:
        out.append(_c("C-04", "medium", f"Montant déclaré {declared:.0f} ≠ devis {total:.0f}.", est_refs))

    # C-05 / C-06 zones déclarées vs photos
    decl = declared_zones(claim)
    damaged, clear = image_zones(images)
    if images and decl:
        for z in sorted(decl - damaged):
            if z in clear:
                out.append(_c("C-05", "high", f"Zone déclarée '{z}' mais la photo ne montre aucun dommage.", img_refs))
            else:
                out.append(_c("C-05", "medium", f"Zone déclarée '{z}' sans photo correspondante.", img_refs))
        for z in sorted(damaged - decl):
            out.append(_c("C-06", "low", f"Dommage visible zone '{z}' non mentionné dans la déclaration.", img_refs))

    # C-07 photo prise avant l'incident
    for e in images:
        d = parse_date(pick(fields(e), "taken_at", "capture_date", "date"))
        if d and incident and d < incident:
            out.append(_c("C-07", "high", f"Photo datée du {d}, avant l'incident ({incident}).", [evidence_id(e)]))

    # Pièces manquantes
    docs = " ".join(documents_given(claim))
    present = set()
    if estimates or "estimate" in docs or "devis" in docs:
        present.add("estimate")
    if images or "image" in docs or "photo" in docs:
        present.add("photos")
    if "police" in docs or "constat" in docs:
        present.add("police_report")
    required = {"estimate", "photos"}
    if POLICE_WORDS.search(claim_text(claim)):
        required.add("police_report")
    missing = sorted(required - present)

    status = "inconsistent" if out else "incomplete" if missing else "consistent"
    issues = [f"{c['code']} [{c['severity']}] {c['message']}" for c in out] + \
             [f"Piece manquante : {m}" for m in missing]
    return {"claim_id": pick(claim, "claim_id", "id"), "status": status, "issues": issues,
            "consistent": status == "consistent", "contradictions": out, "missing_documents": missing}
