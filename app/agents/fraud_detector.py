
"""Membre 2 - Détecteur de fraude : score 0-100 explicable, signal par signal."""

from typing import Optional

from .utils import (
    SIGNALS_NONE,
    claim_dates,
    claim_plate,
    declared_amount,
    declared_zones,
    estimate_total,
    evidence_id,
    evidence_of,
    fields,
    image_zones,
    parse_date,
    pick,
    to_float,
)

# Paramètres du détecteur
LATE_REPORT_DAYS = 30
EARLY_CLAIM_DAYS = 30
AMOUNT_GAP_RATIO = 1.25
REPEAT_CLAIMS_THRESHOLD = 2
LEVEL_MEDIUM = 30
LEVEL_HIGH = 60


def _signal(code, label, weight, triggered, explanation, refs=None):
    return {
        "code": code,
        "label": label,
        "weight": weight,
        "triggered": bool(triggered),
        "explanation": explanation,
        "evidence_refs": refs or [],
    }


def detect_fraud(
    claim: dict,
    evidence: list,
    history: Optional[list] = None,
) -> dict:
    """
    claim : informations du sinistre.
    evidence : preuves extraites par evidence_extractor.
    history : autres sinistres connus.
    """

    history = history or []

    incident, report, start, end = claim_dates(claim)

    declared = declared_amount(claim, evidence)
    est_total = estimate_total(evidence)

    estimates = evidence_of(evidence, "estimate")
    images = evidence_of(evidence, "image")

    est_refs = [evidence_id(e) for e in estimates]
    img_refs = [evidence_id(e) for e in images]

    incident_type = str(
        pick(claim.get("incident", {}), "type", default="")
    ).lower()

    signals = []

    # F-01 : déclaration tardive
    gap = (report - incident).days if report and incident else None

    signals.append(
        _signal(
            "F-01",
            "Déclaration tardive",
            15,
            gap is not None and gap > LATE_REPORT_DAYS,
            (
                f"Sinistre déclaré {gap} jours après l'incident "
                f"(seuil {LATE_REPORT_DAYS})."
                if gap is not None
                else "Dates insuffisantes pour évaluer ce signal."
            ),
        )
    )

    # F-02 : sinistre peu après la souscription
    since = (incident - start).days if incident and start else None

    signals.append(
        _signal(
            "F-02",
            "Sinistre peu après la souscription",
            20,
            since is not None and 0 <= since <= EARLY_CLAIM_DAYS,
            (
                f"Incident {since} jours après le début du contrat "
                f"(seuil {EARLY_CLAIM_DAYS})."
                if since is not None
                else "Date de début de contrat absente."
            ),
        )
    )

    # F-03 : incident hors période de garantie
    outside = bool(
        incident
        and (
            (start and incident < start)
            or (end and incident > end)
        )
    )

    signals.append(
        _signal(
            "F-03",
            "Incident hors période de garantie",
            40,
            outside,
            (
                "La date de l'incident est en dehors des dates du contrat."
                if outside
                else "Incident dans la période du contrat (ou dates absentes)."
            ),
        )
    )

    # F-04 : écart entre montant déclaré et devis
    ratio = None

    if declared is not None and est_total is not None:
        if min(declared, est_total) > 0:
            ratio = max(declared, est_total) / min(declared, est_total)

    signals.append(
        _signal(
            "F-04",
            "Écart entre montant déclaré et devis",
            20,
            ratio is not None and ratio > AMOUNT_GAP_RATIO,
            (
                f"Déclaré {declared:.0f} vs devis {est_total:.0f} "
                f"(rapport {ratio:.2f}, seuil {AMOUNT_GAP_RATIO})."
                if ratio is not None
                else "Montant déclaré ou devis manquant."
            ),
            est_refs,
        )
    )

    # F-05 : sinistres répétés
    plate = claim_plate(claim)

    prev = (
        to_float(
            pick(
                claim,
                "previous_claims_12m",
                "previous_claims",
                default=0,
            )
        )
        or 0
    )

    prev = max(
        prev,
        sum(
            1
            for h in history
            if plate and h.get("plate") == plate
        ),
    )

    signals.append(
        _signal(
            "F-05",
            "Sinistres répétés",
            15,
            prev >= REPEAT_CLAIMS_THRESHOLD,
            (
                f"{int(prev)} sinistre(s) antérieur(s) "
                f"sur ce véhicule/assuré "
                f"(seuil {REPEAT_CLAIMS_THRESHOLD})."
            ),
        )
    )

    # F-06 : photo déjà utilisée dans un autre dossier
    mine = {
        pick(fields(e), "image_hash", "hash", "sha256")
        for e in images
    } - {None}

    known = {
        h
        for item in history
        for h in item.get("image_hashes", [])
    }

    dup = mine & known

    signals.append(
        _signal(
            "F-06",
            "Photo réutilisée d'un autre dossier",
            30,
            bool(dup),
            (
                f"{len(dup)} image(s) identique(s) à des photos "
                "d'un autre sinistre."
                if dup
                else "Aucune photo dupliquée détectée."
            ),
            img_refs,
        )
    )

    # F-07 : dommages déclarés différents des zones photographiées
    decl_zones = declared_zones(claim)
    damaged, clear = image_zones(images)

    mismatch = bool(
        decl_zones
        and (damaged or clear)
        and decl_zones.isdisjoint(damaged)
    )

    signals.append(
        _signal(
            "F-07",
            "Dommages photographiés différents des dommages déclarés",
            20,
            mismatch,
            (
                f"Zones déclarées {sorted(decl_zones)} "
                f"vs dommages visibles {sorted(damaged)} "
                f"(zones saines : {sorted(clear)})."
                if decl_zones and (damaged or clear)
                else "Zones non comparables."
            ),
            img_refs,
        )
    )

    # F-08 : aucune photo fournie
    signals.append(
        _signal(
            "F-08",
            "Aucune photo fournie",
            10,
            len(images) == 0,
            (
                "Aucune preuve visuelle n'a été extraite du dossier."
                if not images
                else f"{len(images)} photo(s) fournie(s)."
            ),
        )
    )

    # F-09 : montant rond élevé
    rounded = bool(
        declared is not None
        and declared >= 5000
        and declared % 1000 == 0
    )

    signals.append(
        _signal(
            "F-09",
            "Montant déclaré très rond",
            5,
            rounded,
            (
                f"Montant {declared:.0f} : arrondi au millier."
                if declared is not None
                else "Montant absent."
            ),
        )
    )

    # F-10 : devis antérieur au sinistre.
    # Ce signal est limité aux sinistres de type collision.
    early_estimates = []

    if incident_type == "collision":
        for e in estimates:
            estimate_date = parse_date(
                pick(
                    fields(e),
                    "date",
                    "estimate_date",
                    "document_date",
                )
            )

            if (
                incident is not None
                and estimate_date is not None
                and estimate_date < incident
            ):
                early_estimates.append((e, estimate_date))

    estimate_before_incident = bool(early_estimates)

    if estimate_before_incident:
        details = [
            (
                f"devis du {estimate_date.isoformat()} "
                f"antérieur au sinistre du {incident.isoformat()}"
            )
            for _, estimate_date in early_estimates
        ]

        explanation = "; ".join(details)

    elif incident_type != "collision":
        explanation = (
            "Signal non applicable aux sinistres autres qu'une collision."
        )

    else:
        explanation = (
            "Aucun devis daté avant le sinistre, "
            "ou dates insuffisantes pour vérifier."
        )

    signals.append(
        _signal(
            "F-10",
            "Devis antérieur à la date du sinistre",
            50,
            estimate_before_incident,
            explanation,
            [
                evidence_id(e)
                for e, _ in early_estimates
            ],
        )
    )

    # Calcul du score
    score = min(
        100,
        sum(
            s["weight"]
            for s in signals
            if s["triggered"]
        ),
    )

    level = (
        "high"
        if score >= LEVEL_HIGH
        else "medium"
        if score >= LEVEL_MEDIUM
        else "low"
    )

    route = {
        "high": "fraud_review",
        "medium": "human_review",
        "low": "automatic",
    }[level]

    fired = [
        s
        for s in signals
        if s["triggered"]
    ]

    summary = (
        f"Score de fraude {score}/100 ({level}). "
        + (
            "Signaux : "
            + ", ".join(
                f"{s['code']} {s['label']}"
                for s in fired
            )
            if fired
            else "Aucun signal déclenché."
        )
    )

    return {
        "claim_id": pick(claim, "claim_id", "id"),
        "score": round(score / 100, 2),
        "score_100": score,
        "level": level,
        "route_hint": route,
        "signals": [
            (
                f"{s['code']} {s['label']} : "
                f"{s['explanation']}"
            )
            for s in fired
        ] or [SIGNALS_NONE],
        "signal_details": signals,
        "summary": summary,
    }
