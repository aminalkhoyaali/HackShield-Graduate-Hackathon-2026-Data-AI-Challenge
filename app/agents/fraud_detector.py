"""Membre 2 - Détecteur de fraude : score 0-100 explicable, signal par signal."""
from typing import Optional

from .utils import (SIGNALS_NONE, claim_dates, claim_plate, declared_amount, declared_zones,
                    estimate_total, evidence_id, evidence_of, fields, image_zones, needs_photos,
                    parse_date, pick, to_float)

# --- Paramètres (faciles à expliquer au jury) ---
LATE_REPORT_DAYS = 30
EARLY_CLAIM_DAYS = 30
AMOUNT_GAP_RATIO = 1.25
EXTREME_GAP_RATIO = 3.0
REPEAT_CLAIMS_THRESHOLD = 2
LEVEL_MEDIUM = 30
LEVEL_HIGH = 60


def _signal(code, label, weight, triggered, explanation, refs=None):
    return {"code": code, "label": label, "weight": weight, "triggered": bool(triggered),
            "explanation": explanation, "evidence_refs": refs or []}


def detect_fraud(claim: dict, evidence: list, history: Optional[list] = None) -> dict:
    """
    claim    : dict du sinistre
    evidence : liste de preuves (evidences de l'EvidenceStore)
    history  : autres sinistres connus [{"claim_id","plate","incident_date","image_hashes":[...]}]
    """
    history = history or []
    incident, report, start, end = claim_dates(claim)
    declared = declared_amount(claim, evidence)
    est_total = estimate_total(evidence)
    estimates = evidence_of(evidence, "estimate")
    images = evidence_of(evidence, "image")
    est_refs = [evidence_id(e) for e in estimates]
    img_refs = [evidence_id(e) for e in images]
    signals = []

    # F-01 déclaration tardive
    gap = (report - incident).days if report and incident else None
    signals.append(_signal(
        "F-01", "Déclaration tardive", 15, gap is not None and gap > LATE_REPORT_DAYS,
        f"Sinistre déclaré {gap} jours après l'incident (seuil {LATE_REPORT_DAYS})." if gap is not None
        else "Date de déclaration absente : signal non évaluable."))

    # F-02 sinistre peu après la souscription (signal faible)
    since = (incident - start).days if incident and start else None
    signals.append(_signal(
        "F-02", "Sinistre peu après la souscription", 10,
        since is not None and 0 <= since <= EARLY_CLAIM_DAYS,
        f"Incident {since} jours après le début du contrat (seuil {EARLY_CLAIM_DAYS})." if since is not None
        else "Date de début de contrat absente."))

    # F-03 incident hors période de garantie
    outside = bool(incident and ((start and incident < start) or (end and incident > end)))
    signals.append(_signal(
        "F-03", "Incident hors période de garantie", 40, outside,
        "La date de l'incident est en dehors des dates du contrat." if outside
        else "Incident dans la période du contrat (ou dates absentes)."))

    # F-04 écart montant déclaré / devis ; F-10 écart extrême
    ratio = max(declared, est_total) / min(declared, est_total) if declared and est_total else None
    txt = (f"Déclaré {declared:.0f} vs devis {est_total:.0f} (rapport {ratio:.2f})."
           if ratio is not None else "Montant déclaré ou devis manquant.")
    signals.append(_signal("F-04", "Écart entre montant déclaré et devis", 15,
                           ratio is not None and ratio > AMOUNT_GAP_RATIO, txt, est_refs))
    signals.append(_signal("F-10", "Écart de montant extrême (x3 ou plus)", 25,
                           ratio is not None and ratio >= EXTREME_GAP_RATIO, txt, est_refs))

    # F-11 devis daté avant l'incident
    early = []
    for e in estimates:
        d = parse_date(pick(fields(e), "date", "estimate_date", "issued_at"))
        if d and incident and d < incident:
            early.append((evidence_id(e), d))
    signals.append(_signal(
        "F-11", "Devis antérieur à l'incident", 35, bool(early),
        f"Devis daté du {early[0][1]}, avant l'incident ({incident})." if early
        else "Chronologie devis / incident cohérente (ou dates absentes).", [x[0] for x in early] or est_refs))

    # F-05 sinistres répétés
    plate = claim_plate(claim)
    prev = to_float(pick(claim, "previous_claims_12m", "previous_claims", default=0)) or 0
    prev = max(prev, sum(1 for h in history if plate and h.get("plate") == plate))
    signals.append(_signal(
        "F-05", "Sinistres répétés", 15, prev >= REPEAT_CLAIMS_THRESHOLD,
        f"{int(prev)} sinistre(s) antérieur(s) sur ce véhicule/assuré (seuil {REPEAT_CLAIMS_THRESHOLD})."))

    # F-06 photo déjà utilisée dans un autre dossier
    mine = {pick(fields(e), "image_hash", "hash", "sha256") for e in images} - {None}
    known = {h for item in history for h in item.get("image_hashes", [])}
    dup = mine & known
    signals.append(_signal(
        "F-06", "Photo réutilisée d'un autre dossier", 30, bool(dup),
        f"{len(dup)} image(s) identique(s) à des photos d'un autre sinistre." if dup
        else "Aucune photo dupliquée détectée.", img_refs))

    # F-07 zones déclarées sans lien avec les photos (si les zones sont identifiables)
    decl_zones = declared_zones(claim)
    damaged, clear = image_zones(images)
    mismatch = bool(decl_zones and (damaged or clear) and decl_zones.isdisjoint(damaged))
    signals.append(_signal(
        "F-07", "Dommages photographiés ≠ dommages déclarés", 20, mismatch,
        f"Zones déclarées {sorted(decl_zones)} vs dommages visibles {sorted(damaged)} (zones saines : {sorted(clear)})."
        if decl_zones and (damaged or clear) else "Zones non identifiables : signal non évalué.", img_refs))

    # F-08 aucune photo (seulement quand des photos sont attendues)
    signals.append(_signal(
        "F-08", "Aucune photo fournie", 10, needs_photos(claim) and len(images) == 0,
        "Aucune preuve visuelle n'a été extraite du dossier." if not images else f"{len(images)} photo(s) fournie(s)."))

    # F-09 montant rond élevé (signal faible)
    rounded = bool(declared and declared >= 5000 and declared % 1000 == 0)
    signals.append(_signal("F-09", "Montant déclaré très rond", 5, rounded,
                           f"Montant {declared:.0f} : arrondi au millier." if declared else "Montant absent."))

    score = min(100, sum(s["weight"] for s in signals if s["triggered"]))
    level = "high" if score >= LEVEL_HIGH else "medium" if score >= LEVEL_MEDIUM else "low"
    route = {"high": "fraud_review", "medium": "human_review", "low": "automatic"}[level]
    fired = [s for s in signals if s["triggered"]]
    summary = (f"Score de fraude {score}/100 ({level}). "
               + ("Signaux : " + ", ".join(f"{s['code']} {s['label']}" for s in fired) if fired
                  else "Aucun signal declenche."))
    return {
        "claim_id": pick(claim, "claim_id", "id"),
        "score": round(score / 100, 2),          # 0-1, comme exigé par le schéma EvidenceStore
        "score_100": score,
        "level": level,
        "route_hint": route,
        "signals": [f"{s['code']} {s['label']} : {s['explanation']}" for s in fired] or [SIGNALS_NONE],
        "signal_details": signals,
        "summary": summary,
    }
